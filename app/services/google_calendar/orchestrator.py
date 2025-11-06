"""Service orchestrator for Google Calendar integration.

This module coordinates all calendar service components (authenticator, API client, solver)
and provides a unified API facade for routes and other services.
"""

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from app.services.google_calendar.api.calendar_api_client import ApiError, CalendarApiClient
from app.services.google_calendar.auth.calendar_authenticator import (
    AuthenticationError,
    CalendarAuthenticator,
)
from app.services.google_calendar.availability.freebusy_solver import FreeBusySolver
from app.services.google_calendar.interfaces.api_client import CalendarApiClientInterface
from app.services.google_calendar.interfaces.authenticator import CalendarAuthenticatorInterface
from app.services.google_calendar.interfaces.freebusy_solver import FreeBusySolverInterface


class GoogleCalendarService:
    """Service orchestrator coordinating all Google Calendar operations.

    This class provides a unified API for OAuth authentication, calendar operations,
    and availability management, with per-user credential isolation.
    """

    def __init__(
        self,
        authenticator: Optional[CalendarAuthenticatorInterface] = None,
        api_client: Optional[CalendarApiClientInterface] = None,
        freebusy_solver: Optional[FreeBusySolverInterface] = None,
    ):
        """Initialize the Google Calendar service.

        Args:
            authenticator: Calendar authenticator instance (default: CalendarAuthenticator())
            api_client: Calendar API client instance (default: CalendarApiClient())
            freebusy_solver: Freebusy solver instance (default: FreeBusySolver())
        """
        # Use dependency injection with defaults
        self.authenticator = authenticator or CalendarAuthenticator()
        self.api_client = api_client or CalendarApiClient(self.authenticator)
        self.freebusy_solver = freebusy_solver or FreeBusySolver(self.api_client)

    # =========================================================================
    # OAuth Management
    # =========================================================================

    def issue_state(self, user_wa_id: str) -> str:
        """Issue a secure state parameter for OAuth flow.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Secure random state string for CSRF protection
        """
        return CalendarAuthenticator.generate_state()

    def get_authorization_url(self, user_wa_id: str, redirect_uri: str, state: str) -> str:
        """Get OAuth authorization URL for user.

        Args:
            user_wa_id: WhatsApp user ID
            redirect_uri: OAuth redirect URI
            state: CSRF protection state parameter

        Returns:
            Authorization URL for user to visit

        Raises:
            ValueError: If parameters are invalid
        """
        return self.authenticator.get_authorization_url(user_wa_id, redirect_uri, state)

    def handle_oauth_callback(
        self, user_wa_id: str, code: str, state: str, redirect_uri: str
    ) -> None:
        """Handle OAuth callback and store credentials.

        Args:
            user_wa_id: WhatsApp user ID
            code: Authorization code from Google
            state: State parameter for CSRF validation
            redirect_uri: OAuth redirect URI

        Raises:
            ValueError: If state validation fails
            AuthenticationError: If token exchange fails
        """
        self.authenticator.handle_oauth_callback(user_wa_id, code, state, redirect_uri)

    def is_authenticated(self, user_wa_id: str) -> bool:
        """Check if user has valid credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            True if user has valid credentials, False otherwise
        """
        return self.authenticator.is_authenticated(user_wa_id)

    def get_auth_status(self, user_wa_id: str) -> Dict[str, Any]:
        """Get authentication status for user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Dictionary with authentication status and credentials path
        """
        is_auth = self.is_authenticated(user_wa_id)
        creds_path = self.authenticator.get_credentials_path(user_wa_id) if is_auth else None

        return {
            "user_wa_id": user_wa_id,
            "is_authenticated": is_auth,
            "credentials_path": creds_path,
        }

    def revoke_credentials(self, user_wa_id: str) -> None:
        """Revoke and delete user credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            FileNotFoundError: If credentials don't exist
        """
        self.authenticator.revoke_credentials(user_wa_id)

    # =========================================================================
    # Authentication Middleware
    # =========================================================================

    def require_authentication(self, user_wa_id: str) -> None:
        """Require user to be authenticated before proceeding.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            AuthenticationError: If user not authenticated
        """
        if not self.is_authenticated(user_wa_id):
            raise AuthenticationError(
                f"User {user_wa_id} not authenticated. Please complete OAuth flow first."
            )

    # =========================================================================
    # Calendar Operations
    # =========================================================================

    def list_calendars(self, user_wa_id: str) -> List[Dict[str, Any]]:
        """List all calendars for the user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            List of calendar dictionaries

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
        """
        self.require_authentication(user_wa_id)
        return self.api_client.list_calendars(user_wa_id)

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
            time_min: Start time (ISO 8601 format)
            time_max: End time (ISO 8601 format)
            q: Optional search query string
            max_results: Maximum events to return (default 250)

        Returns:
            List of event dictionaries

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
        """
        self.require_authentication(user_wa_id)
        return self.api_client.list_events(
            user_wa_id, calendar_id, time_min, time_max, q, max_results
        )

    def get_event(self, user_wa_id: str, calendar_id: str, event_id: str) -> Dict[str, Any]:
        """Get a specific event by ID.

        Args:
            user_wa_id: WhatsApp user ID
            calendar_id: Calendar identifier
            event_id: Event identifier

        Returns:
            Event dictionary

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails or event not found
        """
        self.require_authentication(user_wa_id)
        return self.api_client.get_event(user_wa_id, calendar_id, event_id)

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
            Created event dictionary

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
            ValueError: If event data is invalid
        """
        self.require_authentication(user_wa_id)
        return self.api_client.create_event(
            user_wa_id, calendar_id, event, with_meet, send_updates
        )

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
            Updated event dictionary

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails or event not found
        """
        self.require_authentication(user_wa_id)
        return self.api_client.update_event(user_wa_id, calendar_id, event_id, event, send_updates)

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
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
        """
        self.require_authentication(user_wa_id)
        self.api_client.delete_event(user_wa_id, calendar_id, event_id, send_updates)

    # =========================================================================
    # Availability Operations
    # =========================================================================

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
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
        """
        self.require_authentication(user_wa_id)
        return self.api_client.get_freebusy(user_wa_id, calendar_ids, time_min, time_max, time_zone)

    def find_free_slots(
        self,
        user_wa_id: str,
        target_date: date,
        duration_minutes: int,
        work_hours: Tuple[int, int] = (9, 18),
        calendar_ids: Optional[List[str]] = None,
        time_zone: str = "UTC",
        exclude_weekends: bool = True,
    ) -> List[Dict[str, Any]]:
        """Find available time slots on a given date.

        Args:
            user_wa_id: WhatsApp user ID
            target_date: Date to find availability
            duration_minutes: Minimum slot duration required (in minutes)
            work_hours: Working hours range (start_hour, end_hour), default (9, 18)
                       Example: (8, 17) for 8 AM to 5 PM (Monday-Friday)
            calendar_ids: List of calendar IDs to check (default: ['primary'])
            time_zone: Timezone for the query (default 'UTC')
            exclude_weekends: If True, returns empty list for weekends (default True)

        Returns:
            List of free slot dictionaries with 'start', 'end', 'duration_minutes'
            Returns empty list if target_date is a weekend and exclude_weekends=True

        Raises:
            AuthenticationError: If user not authenticated
            ApiError: If API request fails
            ValueError: If parameters are invalid
        """
        self.require_authentication(user_wa_id)

        if calendar_ids is None:
            calendar_ids = ["primary"]

        return self.freebusy_solver.find_free_slots(
            user_wa_id, target_date, duration_minutes, work_hours, calendar_ids, time_zone, exclude_weekends
        )
