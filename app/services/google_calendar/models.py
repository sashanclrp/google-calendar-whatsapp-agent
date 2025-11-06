"""Pydantic models for Google Calendar service.

This module defines request/response models for OAuth, calendars, events,
and availability operations following Pydantic V2 patterns.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, field_validator


# =============================================================================
# OAuth Models
# =============================================================================


class OAuthStartRequest(BaseModel):
    """Request to initiate OAuth 2.0 flow."""

    user_wa_id: str = Field(..., description="WhatsApp user ID")
    redirect_uri: str = Field(..., description="OAuth redirect URI")


class OAuthStartResponse(BaseModel):
    """Response containing OAuth authorization URL."""

    authorization_url: str = Field(..., description="Google OAuth authorization URL")
    state: str = Field(..., description="CSRF protection state parameter")


class OAuthCallbackRequest(BaseModel):
    """OAuth callback request with authorization code."""

    user_wa_id: str = Field(..., description="WhatsApp user ID")
    code: str = Field(..., description="Authorization code from Google")
    state: str = Field(..., description="State parameter for CSRF validation")
    redirect_uri: str = Field(..., description="OAuth redirect URI")


class AuthStatusResponse(BaseModel):
    """Authentication status for a user."""

    user_wa_id: str = Field(..., description="WhatsApp user ID")
    is_authenticated: bool = Field(..., description="Whether user has valid credentials")
    credentials_path: Optional[str] = Field(None, description="Path to stored credentials")


# =============================================================================
# Calendar Models
# =============================================================================


class CalendarListEntry(BaseModel):
    """Google Calendar list entry."""

    id: str = Field(..., description="Calendar identifier")
    summary: str = Field(..., description="Calendar title/name")
    description: Optional[str] = Field(None, description="Calendar description")
    primary: bool = Field(False, description="Whether this is the user's primary calendar")
    access_role: str = Field(..., description="User's access role (owner, reader, writer, etc.)")
    time_zone: Optional[str] = Field(None, description="Calendar timezone")
    background_color: Optional[str] = Field(None, description="Background color hex code")
    foreground_color: Optional[str] = Field(None, description="Foreground color hex code")

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "CalendarListEntry":
        """Create model from Google Calendar API response.

        Args:
            data: Raw API response dictionary

        Returns:
            CalendarListEntry instance
        """
        return cls(
            id=data["id"],
            summary=data.get("summary", "Untitled Calendar"),
            description=data.get("description"),
            primary=data.get("primary", False),
            access_role=data.get("accessRole", "reader"),
            time_zone=data.get("timeZone"),
            background_color=data.get("backgroundColor"),
            foreground_color=data.get("foregroundColor"),
        )


# =============================================================================
# Event Models
# =============================================================================


class EventDateTime(BaseModel):
    """Event date/time representation."""

    date_time: Optional[datetime] = Field(None, description="Datetime for timed events (ISO 8601)")
    date: Optional[date] = Field(None, description="Date for all-day events (YYYY-MM-DD)")
    time_zone: Optional[str] = Field(None, description="Timezone (e.g., 'America/Los_Angeles')")

    @field_validator("date_time", "date")
    @classmethod
    def validate_one_set(cls, v, info):
        """Ensure either date_time or date is set, but not both."""
        values = info.data
        if "date_time" in values and "date" in values:
            if values.get("date_time") and values.get("date"):
                raise ValueError("Only one of date_time or date can be set")
        return v

    def to_api_format(self) -> Dict[str, Any]:
        """Convert to Google Calendar API format.

        Returns:
            Dictionary with 'dateTime' or 'date' key
        """
        if self.date_time:
            result = {"dateTime": self.date_time.isoformat()}
            if self.time_zone:
                result["timeZone"] = self.time_zone
            return result
        elif self.date:
            return {"date": self.date.isoformat()}
        else:
            raise ValueError("Either date_time or date must be set")

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "EventDateTime":
        """Create model from API response.

        Args:
            data: API response with 'dateTime' or 'date' key

        Returns:
            EventDateTime instance
        """
        if "dateTime" in data:
            return cls(
                date_time=datetime.fromisoformat(data["dateTime"].replace("Z", "+00:00")),
                time_zone=data.get("timeZone"),
            )
        elif "date" in data:
            return cls(date=date.fromisoformat(data["date"]))
        else:
            raise ValueError("API response must contain 'dateTime' or 'date'")


class ConferenceSolution(BaseModel):
    """Conference solution details (e.g., Google Meet)."""

    name: str = Field(..., description="Conference solution name (e.g., 'Google Meet')")
    icon_uri: Optional[str] = Field(None, description="Icon URI")


class ConferenceData(BaseModel):
    """Conference data for virtual meetings."""

    conference_solution: ConferenceSolution = Field(..., description="Conference solution details")
    conference_id: Optional[str] = Field(None, description="Conference ID")
    entry_points: List[Dict[str, Any]] = Field(
        default_factory=list, description="Entry points (meeting links)"
    )

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "ConferenceData":
        """Create model from API response."""
        solution_data = data.get("conferenceSolution", {})
        return cls(
            conference_solution=ConferenceSolution(
                name=solution_data.get("name", "Unknown"),
                icon_uri=solution_data.get("iconUri"),
            ),
            conference_id=data.get("conferenceId"),
            entry_points=data.get("entryPoints", []),
        )


class CalendarEvent(BaseModel):
    """Google Calendar event."""

    id: Optional[str] = Field(None, description="Event identifier")
    summary: str = Field(..., description="Event title")
    description: Optional[str] = Field(None, description="Event description")
    location: Optional[str] = Field(None, description="Event location")
    start: EventDateTime = Field(..., description="Event start time")
    end: EventDateTime = Field(..., description="Event end time")
    attendees: List[Dict[str, Any]] = Field(
        default_factory=list, description="Event attendees (email, responseStatus, etc.)"
    )
    conference_data: Optional[ConferenceData] = Field(None, description="Conference/Meet data")
    html_link: Optional[str] = Field(None, description="Event URL in Google Calendar")
    status: Optional[str] = Field(None, description="Event status (confirmed, tentative, cancelled)")
    creator: Optional[Dict[str, Any]] = Field(None, description="Event creator info")
    organizer: Optional[Dict[str, Any]] = Field(None, description="Event organizer info")

    def to_api_format(self, with_meet: bool = False) -> Dict[str, Any]:
        """Convert to Google Calendar API format.

        Args:
            with_meet: Whether to request Google Meet conference creation

        Returns:
            Dictionary ready for Calendar API
        """
        event_data = {
            "summary": self.summary,
            "start": self.start.to_api_format(),
            "end": self.end.to_api_format(),
        }

        if self.description:
            event_data["description"] = self.description
        if self.location:
            event_data["location"] = self.location
        if self.attendees:
            event_data["attendees"] = self.attendees
        if with_meet:
            event_data["conferenceData"] = {
                "createRequest": {"requestId": f"meet-{datetime.now().timestamp()}"}
            }

        return event_data

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "CalendarEvent":
        """Create model from API response.

        Args:
            data: Raw API response dictionary

        Returns:
            CalendarEvent instance
        """
        return cls(
            id=data.get("id"),
            summary=data.get("summary", "Untitled Event"),
            description=data.get("description"),
            location=data.get("location"),
            start=EventDateTime.from_api_response(data["start"]),
            end=EventDateTime.from_api_response(data["end"]),
            attendees=data.get("attendees", []),
            conference_data=(
                ConferenceData.from_api_response(data["conferenceData"])
                if "conferenceData" in data
                else None
            ),
            html_link=data.get("htmlLink"),
            status=data.get("status"),
            creator=data.get("creator"),
            organizer=data.get("organizer"),
        )


# =============================================================================
# Availability Models
# =============================================================================


class TimePeriod(BaseModel):
    """Time period with start and end."""

    start: datetime = Field(..., description="Period start time (ISO 8601)")
    end: datetime = Field(..., description="Period end time (ISO 8601)")

    def to_api_format(self) -> Dict[str, str]:
        """Convert to API format with ISO strings."""
        return {"start": self.start.isoformat(), "end": self.end.isoformat()}

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "TimePeriod":
        """Create from API response."""
        return cls(
            start=datetime.fromisoformat(data["start"].replace("Z", "+00:00")),
            end=datetime.fromisoformat(data["end"].replace("Z", "+00:00")),
        )


class FreeBusyCalendar(BaseModel):
    """Free/busy information for a single calendar."""

    busy: List[TimePeriod] = Field(default_factory=list, description="List of busy time periods")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="Any errors encountered")


class FreeBusyResponse(BaseModel):
    """Response from freebusy query."""

    time_min: datetime = Field(..., description="Query start time")
    time_max: datetime = Field(..., description="Query end time")
    calendars: Dict[str, FreeBusyCalendar] = Field(
        default_factory=dict, description="Free/busy data by calendar ID"
    )

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "FreeBusyResponse":
        """Create from API response."""
        calendars = {}
        for calendar_id, calendar_data in data.get("calendars", {}).items():
            busy_periods = [TimePeriod.from_api_response(period) for period in calendar_data.get("busy", [])]
            calendars[calendar_id] = FreeBusyCalendar(
                busy=busy_periods, errors=calendar_data.get("errors", [])
            )

        return cls(
            time_min=datetime.fromisoformat(data["timeMin"].replace("Z", "+00:00")),
            time_max=datetime.fromisoformat(data["timeMax"].replace("Z", "+00:00")),
            calendars=calendars,
        )


class FreeSlot(BaseModel):
    """Available time slot."""

    start: datetime = Field(..., description="Slot start time")
    end: datetime = Field(..., description="Slot end time")
    duration_minutes: int = Field(..., description="Slot duration in minutes")

    @classmethod
    def from_times(cls, start: datetime, end: datetime) -> "FreeSlot":
        """Create from start and end times."""
        duration_min = int((end - start).total_seconds() / 60)
        return cls(start=start, end=end, duration_minutes=duration_min)


class AvailabilityRequest(BaseModel):
    """Request to find available time slots."""

    user_wa_id: str = Field(..., description="WhatsApp user ID")
    date: date = Field(..., description="Date to check availability")
    duration_minutes: int = Field(..., ge=1, le=1440, description="Required slot duration (1-1440 min)")
    work_hours: Tuple[int, int] = Field((9, 18), description="Working hours range (start, end)")
    calendar_ids: List[str] = Field(
        default_factory=lambda: ["primary"], description="Calendar IDs to check"
    )

    @field_validator("work_hours")
    @classmethod
    def validate_work_hours(cls, v):
        """Validate work hours range."""
        start, end = v
        if not (0 <= start < 24 and 0 < end <= 24):
            raise ValueError("Work hours must be between 0-24")
        if start >= end:
            raise ValueError("Start hour must be before end hour")
        return v


class AvailabilityResponse(BaseModel):
    """Response with available time slots."""

    date: date = Field(..., description="Date queried")
    free_slots: List[FreeSlot] = Field(default_factory=list, description="Available time slots")
    work_hours: Tuple[int, int] = Field(..., description="Working hours used")
    calendars_checked: List[str] = Field(..., description="Calendar IDs checked")
