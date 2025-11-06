"""API routes for Wappa application.

This package contains all custom FastAPI routes for the Wappa bot.
"""

from app.routes.google_calendar import create_calendar_router

__all__ = ["create_calendar_router"]
