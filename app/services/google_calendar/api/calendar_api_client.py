"""Google Calendar API v3 client implementation.

This module provides methods for interacting with Google Calendar API v3,
including calendar listing, event CRUD operations, and freebusy queries.
"""

from typing import Any, Dict, List, Optional

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.services.google_calendar.interfaces.api_client import CalendarApiClientInterface
from app.services.google_calendar.interfaces.authenticator import CalendarAuthenticatorInterface


class ApiError(Exception):
    """Raised when Calendar API operations fail."""

    pass


class CalendarApiClient(CalendarApiClientInterface):
    """Google Calendar API v3 client for calendar and event operations."""

    def __init__(self, authenticator: CalendarAuthenticatorInterface):
        """Initialize the Calendar API client.

        Args:
            authenticator: Calendar authenticator instance for credential management
        """
        self.authenticator = authenticator

    def _get_service(self, user_wa_id: str):
        """Get authenticated Calendar API service for user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Authenticated Calendar API service

        Raises:
            FileNotFoundError: If user not authenticated
            ApiError: If service creation fails
        """
        try:
            credentials = self.authenticator.get_credentials(user_wa_id)
            if not credentials:
                raise FileNotFoundError(f"User {user_wa_id} not authenticated")

            service = build("calendar", "v3", credentials=credentials)
            return service

        except FileNotFoundError:
            raise
        except Exception as e:
            raise ApiError(f"Failed to create Calendar API service: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            # Get calendar list with pagination support
            calendars = []
            page_token = None

            while True:
                calendar_list = (
                    service.calendarList()
                    .list(pageToken=page_token, showHidden=False, showDeleted=False)
                    .execute()
                )

                calendars.extend(calendar_list.get("items", []))

                page_token = calendar_list.get("nextPageToken")
                if not page_token:
                    break

            return calendars

        except HttpError as e:
            if e.resp.status == 403:
                raise ApiError("Calendar API access forbidden - check scopes and permissions")
            elif e.resp.status == 404:
                return []  # No calendars found
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error listing calendars: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            # Validate max_results
            if not 1 <= max_results <= 2500:
                raise ValueError("max_results must be between 1 and 2500")

            # Get events with pagination support
            events = []
            page_token = None

            while True:
                request_params = {
                    "calendarId": calendar_id,
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "maxResults": min(max_results - len(events), 250),  # API limit per page
                    "singleEvents": True,  # Expand recurring events
                    "orderBy": "startTime",
                }

                if q:
                    request_params["q"] = q
                if page_token:
                    request_params["pageToken"] = page_token

                events_result = service.events().list(**request_params).execute()

                events.extend(events_result.get("items", []))

                # Check if we've reached max_results
                if len(events) >= max_results:
                    break

                page_token = events_result.get("nextPageToken")
                if not page_token:
                    break

            return events[:max_results]  # Trim to exact max_results

        except HttpError as e:
            if e.resp.status == 404:
                raise ApiError(f"Calendar not found: {calendar_id}")
            elif e.resp.status == 403:
                raise ApiError("Calendar access forbidden - check permissions")
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error listing events: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()

            return event

        except HttpError as e:
            if e.resp.status == 404:
                raise ApiError(f"Event not found: {event_id}")
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error getting event: {e}")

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
        try:
            # Validate required fields
            if "summary" not in event or "start" not in event or "end" not in event:
                raise ValueError("Event must include 'summary', 'start', and 'end' fields")

            service = self._get_service(user_wa_id)

            # Add Google Meet conference if requested
            if with_meet:
                event["conferenceData"] = {
                    "createRequest": {
                        "requestId": f"meet-{user_wa_id}-{hash(str(event))}"[:64],
                        "conferenceSolutionKey": {"type": "hangoutsMeet"},
                    }
                }

            # Create event with conferenceDataVersion=1 for Meet support
            created_event = (
                service.events()
                .insert(
                    calendarId=calendar_id,
                    body=event,
                    conferenceDataVersion=1 if with_meet else 0,
                    sendUpdates=send_updates,
                )
                .execute()
            )

            return created_event

        except HttpError as e:
            if e.resp.status == 404:
                raise ApiError(f"Calendar not found: {calendar_id}")
            elif e.resp.status == 403:
                raise ApiError("Calendar write access forbidden - check permissions")
            else:
                raise ApiError(f"Calendar API error: {e}")
        except ValueError:
            raise
        except Exception as e:
            raise ApiError(f"Unexpected error creating event: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            # Update event
            updated_event = (
                service.events()
                .update(
                    calendarId=calendar_id,
                    eventId=event_id,
                    body=event,
                    sendUpdates=send_updates,
                )
                .execute()
            )

            return updated_event

        except HttpError as e:
            if e.resp.status == 404:
                raise ApiError(f"Event not found: {event_id}")
            elif e.resp.status == 403:
                raise ApiError("Calendar write access forbidden - check permissions")
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error updating event: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            # Delete event
            service.events().delete(
                calendarId=calendar_id, eventId=event_id, sendUpdates=send_updates
            ).execute()

        except HttpError as e:
            if e.resp.status == 404:
                raise ApiError(f"Event not found: {event_id}")
            elif e.resp.status == 403:
                raise ApiError("Calendar write access forbidden - check permissions")
            elif e.resp.status == 410:
                # Event already deleted
                pass
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error deleting event: {e}")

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
        try:
            service = self._get_service(user_wa_id)

            # Build freebusy query
            body = {
                "timeMin": time_min,
                "timeMax": time_max,
                "timeZone": time_zone,
                "items": [{"id": cal_id} for cal_id in calendar_ids],
            }

            # Query freebusy data
            freebusy_result = service.freebusy().query(body=body).execute()

            return freebusy_result

        except HttpError as e:
            if e.resp.status == 403:
                raise ApiError("Freebusy access forbidden - check permissions")
            else:
                raise ApiError(f"Calendar API error: {e}")
        except Exception as e:
            raise ApiError(f"Unexpected error querying freebusy: {e}")
