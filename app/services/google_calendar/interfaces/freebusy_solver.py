"""Abstract interface for free/busy availability solver.

This interface defines the contract for finding available time slots
based on calendar free/busy data.
"""

from abc import ABC, abstractmethod
from datetime import date
from typing import Any, Dict, List, Tuple


class FreeBusySolverInterface(ABC):
    """Interface for finding available time slots from free/busy data."""

    @abstractmethod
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
            exclude_weekends: If True, returns empty list for weekends (default True)

        Returns:
            List of free slot dictionaries with 'start', 'end', 'duration_minutes'

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
            ValueError: If parameters are invalid
        """
        pass

    @abstractmethod
    def merge_busy_periods(
        self, busy_periods: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge overlapping busy periods.

        Args:
            busy_periods: List of busy period dictionaries with 'start' and 'end'

        Returns:
            List of merged non-overlapping busy periods

        Note:
            Assumes periods are in datetime format and handles timezone-aware datetimes
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass
