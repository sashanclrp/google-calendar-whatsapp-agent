"""Interface contracts for Google Calendar service components."""

from app.services.google_calendar.interfaces.api_client import CalendarApiClientInterface
from app.services.google_calendar.interfaces.authenticator import CalendarAuthenticatorInterface
from app.services.google_calendar.interfaces.freebusy_solver import FreeBusySolverInterface

__all__ = [
    "CalendarAuthenticatorInterface",
    "CalendarApiClientInterface",
    "FreeBusySolverInterface",
]
