"""Abstract interface for Google Calendar API client.

This interface defines the contract for interacting with Google Calendar API v3,
including calendar listing, event CRUD, and freebusy queries.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class CalendarApiClientInterface(ABC):
    """Interface for Google Calendar API v3 operations."""

    @abstractmethod
    def list_calendars(self, user_wa_id: str) -> List[Dict[str, Any]]:
        """List all calendars for the user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            List of calendar dictionaries from API

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
        """
        pass

    @abstractmethod
    def list_events(
        self,
        user_wa_id: str,
        calendar_id: str,
        time_min: str,
        time_max: str,
        q: Optional[str] = None,
        max_results: int = 250,
    ) -> List[Dict[str, Any]]:
        """List events in a calendar within time range.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier ('primary' for user's primary calendar)
            time_min: Start time (ISO 8601 format, e.g., '2025-01-01T00:00:00Z')
            time_max: End time (ISO 8601 format)
            q: Optional search query string
            max_results: Maximum events to return (1-2500, default 250)

        Returns:
            List of event dictionaries from API

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
        """
        pass

    @abstractmethod
    def get_event(self, user_wa_id: str, calendar_id: str, event_id: str) -> Dict[str, Any]:
        """Get a specific event by ID.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier
            event_id: Event identifier

        Returns:
            Event dictionary from API

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails (404 if not found)
        """
        pass

    @abstractmethod
    def create_event(
        self,
        user_wa_id: str,
        calendar_id: str,
        event: Dict[str, Any],
        with_meet: bool = True,
        send_updates: str = "none",
    ) -> Dict[str, Any]:
        """Create a new calendar event.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier
            event: Event data dictionary (must include 'summary', 'start', 'end')
            with_meet: Whether to create Google Meet conference (default True)
            send_updates: Send notifications ('all', 'externalOnly', 'none')

        Returns:
            Created event dictionary from API

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
            ValueError: If event data is invalid
        """
        pass

    @abstractmethod
    def update_event(
        self,
        user_wa_id: str,
        calendar_id: str,
        event_id: str,
        event: Dict[str, Any],
        send_updates: str = "none",
    ) -> Dict[str, Any]:
        """Update an existing calendar event.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier
            event_id: Event identifier to update
            event: Updated event data dictionary
            send_updates: Send notifications ('all', 'externalOnly', 'none')

        Returns:
            Updated event dictionary from API

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails (404 if not found)
        """
        pass

    @abstractmethod
    def delete_event(
        self,
        user_wa_id: str,
        calendar_id: str,
        event_id: str,
        send_updates: str = "none",
    ) -> None:
        """Delete a calendar event.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier
            event_id: Event identifier to delete
            send_updates: Send notifications ('all', 'externalOnly', 'none')

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails (404 if not found)
        """
        pass

    @abstractmethod
    def get_freebusy(
        self,
        user_wa_id: str,
        calendar_ids: List[str],
        time_min: str,
        time_max: str,
        time_zone: str = "UTC",
    ) -> Dict[str, Any]:
        """Query free/busy information for calendars.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_ids: List of calendar identifiers to check
            time_min: Start time (ISO 8601 format)
            time_max: End time (ISO 8601 format)
            time_zone: Timezone for the query (default 'UTC')

        Returns:
            Freebusy response dictionary with busy periods per calendar

        Raises:
            FileNotFoundError: If user not authenticated
            HttpError: If API request fails
        """
        pass
