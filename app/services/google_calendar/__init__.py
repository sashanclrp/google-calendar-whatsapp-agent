"""Google Calendar service for WhatsApp bot integration.

This service provides OAuth 2.0 authentication, Calendar API operations,
and availability management for Google Calendar integration.
"""

from app.services.google_calendar.api.calendar_api_client import ApiError, CalendarApiClient
from app.services.google_calendar.auth.calendar_authenticator import (
    AuthenticationError,
    CalendarAuthenticator,
)
from app.services.google_calendar.availability.freebusy_solver import FreeBusySolver
from app.services.google_calendar.orchestrator import GoogleCalendarService

__all__ = [
    "CalendarAuthenticator",
    "CalendarApiClient",
    "FreeBusySolver",
    "GoogleCalendarService",
    "AuthenticationError",
    "ApiError",
]
