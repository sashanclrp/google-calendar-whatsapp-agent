"""Free/busy availability solver for finding available time slots.

This module implements algorithms for finding free time slots based on
calendar free/busy data, with support for working hours constraints,
multiple calendar merging, and timezone-aware processing.
"""

from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Dict, List, Tuple

from app.services.google_calendar.interfaces.api_client import CalendarApiClientInterface
from app.services.google_calendar.interfaces.freebusy_solver import FreeBusySolverInterface


class FreeBusySolver(FreeBusySolverInterface):
    """Solver for finding available time slots from free/busy data."""

    def __init__(self, api_client: CalendarApiClientInterface):
        """Initialize the freebusy solver.

        Args:
            api_client: Calendar API client for querying freebusy data
        """
        self.api_client = api_client

    def find_free_slots(
        self,
        user_wa_id: str,
        target_date: date,
        duration_minutes: int,
        work_hours: Tuple[int, int] = (9, 18),
        calendar_ids: List[str] = None,
        time_zone: str = "UTC",
        exclude_weekends: bool = True,
    ) -> List[Dict[str, Any]]:
        """Find available time slots on a given date.

        Args:
            user_wa_id: WhatsApp user ID
            target_date: Date to find availability
            duration_minutes: Minimum slot duration required (in minutes)
            work_hours: Working hours range (start_hour, end_hour), default (9, 18)
                       Example: (8, 17) for 8 AM to 5 PM
            calendar_ids: List of calendar IDs to check (default: ['primary'])
            time_zone: Timezone for the query (default 'UTC')
            exclude_weekends: If True, returns empty list for Saturdays and Sundays (default True)

        Returns:
            List of free slot dictionaries with 'start', 'end', 'duration_minutes'
            Returns empty list if target_date is a weekend and exclude_weekends=True

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
            ValueError: If parameters are invalid
        """
        # Check if date is a weekend (Monday=0, Sunday=6)
        if exclude_weekends and target_date.weekday() >= 5:  # 5=Saturday, 6=Sunday
            # Return empty list for weekends
            return []

        # Validate parameters
        if duration_minutes < 1:
            raise ValueError("duration_minutes must be at least 1")

        start_hour, end_hour = work_hours
        if not (0 <= start_hour < 24 and 0 < end_hour <= 24):
            raise ValueError("Work hours must be between 0-24")
        if start_hour >= end_hour:
            raise ValueError("Start hour must be before end hour")

        # Default to primary calendar if none specified
        if calendar_ids is None:
            calendar_ids = ["primary"]

        # Build time range for the target date (timezone-aware UTC)
        from datetime import timezone

        time_min_dt = datetime.combine(target_date, time(0, 0, 0), tzinfo=timezone.utc)
        time_max_dt = datetime.combine(target_date, time(23, 59, 59), tzinfo=timezone.utc)
        time_min = time_min_dt.isoformat().replace("+00:00", "Z")
        time_max = time_max_dt.isoformat().replace("+00:00", "Z")

        # Query freebusy data
        freebusy_result = self.api_client.get_freebusy(
            user_wa_id=user_wa_id,
            calendar_ids=calendar_ids,
            time_min=time_min,
            time_max=time_max,
            time_zone=time_zone,
        )

        # Extract and merge busy periods from all calendars
        all_busy_periods = []
        calendars_data = freebusy_result.get("calendars", {})

        for calendar_id in calendar_ids:
            calendar_data = calendars_data.get(calendar_id, {})
            busy_periods = calendar_data.get("busy", [])

            # Convert to datetime objects (timezone-aware)
            for period in busy_periods:
                start = datetime.fromisoformat(period["start"].replace("Z", "+00:00"))
                end = datetime.fromisoformat(period["end"].replace("Z", "+00:00"))
                all_busy_periods.append({"start": start, "end": end})

        # Merge overlapping busy periods
        merged_busy = self.merge_busy_periods(all_busy_periods)

        # Find free slots between busy periods (timezone-aware UTC)
        work_start = datetime.combine(target_date, time(start_hour, 0, 0), tzinfo=timezone.utc)
        work_end = datetime.combine(target_date, time(end_hour, 0, 0), tzinfo=timezone.utc)

        free_slots = self._find_gaps_between_busy(work_start, work_end, merged_busy)

        # Apply working hours constraints (trim slots to work hours)
        free_slots = self.apply_work_hours(free_slots, work_hours)

        # Filter by minimum duration
        free_slots = self.filter_by_duration(free_slots, duration_minutes)

        return free_slots

    def merge_busy_periods(
        self, busy_periods: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge overlapping busy periods.

        Args:
            busy_periods: List of busy period dictionaries with 'start' and 'end'

        Returns:
            List of merged non-overlapping busy periods

        Note:
            Assumes periods are datetime objects and handles timezone-aware datetimes
        """
        if not busy_periods:
            return []

        # Sort periods by start time
        sorted_periods = sorted(busy_periods, key=lambda p: p["start"])

        # Merge overlapping periods
        merged = [sorted_periods[0]]

        for current in sorted_periods[1:]:
            last_merged = merged[-1]

            # Check if current overlaps with last merged period
            if current["start"] <= last_merged["end"]:
                # Extend the last merged period if current ends later
                if current["end"] > last_merged["end"]:
                    last_merged["end"] = current["end"]
            else:
                # No overlap, add as new period
                merged.append(current)

        return merged

    def apply_work_hours(
        self,
        free_slots: List[Dict[str, Any]],
        work_hours: Tuple[int, int],
    ) -> List[Dict[str, Any]]:
        """Filter slots to only include working hours.

        Args:
            free_slots: List of free slot dictionaries
            work_hours: Working hours range (start_hour, end_hour)

        Returns:
            List of slots trimmed to working hours

        Note:
            Splits slots that span across work hour boundaries
        """
        start_hour, end_hour = work_hours
        trimmed_slots = []

        for slot in free_slots:
            start = slot["start"]
            end = slot["end"]

            # Build work hours boundaries for the slot's date (timezone-aware)
            # Use the same timezone as the slot
            tz = start.tzinfo or timezone.utc
            work_start = datetime.combine(start.date(), time(start_hour, 0, 0), tzinfo=tz)
            work_end = datetime.combine(start.date(), time(end_hour, 0, 0), tzinfo=tz)

            # Trim slot to work hours
            trimmed_start = max(start, work_start)
            trimmed_end = min(end, work_end)

            # Only include if there's time remaining after trimming
            if trimmed_start < trimmed_end:
                trimmed_slots.append({"start": trimmed_start, "end": trimmed_end})

        return trimmed_slots

    def filter_by_duration(
        self, free_slots: List[Dict[str, Any]], min_duration_minutes: int
    ) -> List[Dict[str, Any]]:
        """Filter slots by minimum duration.

        Args:
            free_slots: List of free slot dictionaries
            min_duration_minutes: Minimum duration in minutes

        Returns:
            List of slots that meet the minimum duration requirement
        """
        min_duration = timedelta(minutes=min_duration_minutes)
        filtered_slots = []

        for slot in free_slots:
            duration = slot["end"] - slot["start"]
            if duration >= min_duration:
                # Add duration_minutes field
                slot["duration_minutes"] = int(duration.total_seconds() / 60)
                filtered_slots.append(slot)

        return filtered_slots

    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    def _find_gaps_between_busy(
        self,
        work_start: datetime,
        work_end: datetime,
        busy_periods: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Find free time gaps between busy periods.

        Args:
            work_start: Start of working day
            work_end: End of working day
            busy_periods: Sorted list of busy periods (already merged)

        Returns:
            List of free slot dictionaries
        """
        free_slots = []
        current_time = work_start

        for busy in busy_periods:
            busy_start = busy["start"]
            busy_end = busy["end"]

            # Skip busy periods that are completely outside work hours
            if busy_end <= work_start or busy_start >= work_end:
                continue

            # Clip busy period to work hours
            busy_start = max(busy_start, work_start)
            busy_end = min(busy_end, work_end)

            # If there's a gap before this busy period, add it as free
            if current_time < busy_start:
                free_slots.append({"start": current_time, "end": busy_start})

            # Move current time to end of busy period
            current_time = max(current_time, busy_end)

        # Add final gap if there's time remaining
        if current_time < work_end:
            free_slots.append({"start": current_time, "end": work_end})

        return free_slots
