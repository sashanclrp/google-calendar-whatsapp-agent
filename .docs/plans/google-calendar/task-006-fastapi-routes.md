---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-006"
title: "Google Calendar FastAPI Routes Implementation"
status: "planned"
priority: "P0"
labels: ["feature", "google-calendar", "fastapi", "routes", "wappa"]
dependencies: ["task-005-service-orchestrator.md"]
created: "2025-11-05"

# 1) High-Level Objective

Implement FastAPI routes for the Google Calendar service that can be mounted on the Wappa application, providing RESTful endpoints for all calendar operations.

# 2) Background / Context

The FastAPI routes will expose the Google Calendar service functionality through HTTP endpoints that Wappa can consume. These routes must handle request/response validation using Pydantic models, provide proper error handling, and integrate seamlessly with the existing Wappa application structure.

# 3) Assumptions & Constraints

- ASSUMPTION: Routes will be mounted using `app.add_router()` in Wappa
- Constraint: Use APIRouter with prefix `/google-calendar`
- Constraint: All endpoints require `user_wa_id` parameter for user identification
- Constraint: Use Pydantic models for request/response validation
- Constraint: Support ngrok for local OAuth callback testing
- Constraint: Handle authentication errors gracefully
- Constraint: Provide meaningful error messages for API consumers

# 4) Dependencies (Other Tasks or Artifacts)

- task-005-service-orchestrator.md (GoogleCalendarService)
- `/app/services/google_calendar/models.py` _(read-only)_
- Wappa FastAPI application router integration

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/google_calendar/orchestrator.py` _(read-only)_
- `/app/services/google_calendar/models.py` _(read-only)_
- Wappa FastAPI application structure _(reference)_

**End state (must exist after completion):**

- `/app/routes/google_calendar.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create FastAPI router structure**
   
   - File: `app/routes/google_calendar.py`
   - Create APIRouter with prefix `/google-calendar` and tags `["google-calendar"]`
   - Initialize GoogleCalendarService instance
   - Set up proper logging and error handling

2. **Implement OAuth endpoints**
   
   - `GET /oauth/start` → `OAuthStartResponse`
     - Parameters: `user_wa_id: str`, `redirect_uri: str`
     - Returns: `{"authorization_url": str, "state": str}`
   - `GET /oauth/callback` → `dict`
     - Parameters: `code: str`, `state: str`, `user_wa_id: str`, `redirect_uri: str`
     - Returns: `{"ok": True}` or error response

3. **Implement calendar endpoints**
   
   - `GET /calendars` → `CalendarListResponse`
     - Parameters: `user_wa_id: str`
     - Returns: `{"items": List[CalendarListEntry]}`
   - `GET /events` → `ListEventsResponse`
     - Parameters: `user_wa_id: str`, `calendar_id: str = "primary"`, `time_min: str`, `time_max: str`, `q: Optional[str]`, etc.
     - Returns: `{"items": List[EventResponse]}`

4. **Implement event management endpoints**
   
   - `POST /events` → `EventResponse`
     - Request body: `CreateEventRequest`
     - Creates event with optional Google Meet integration
   - `PUT /events/{event_id}` → `EventResponse`
     - Request body: `UpdateEventRequest`
     - Updates existing event

5. **Implement availability endpoints**
   
   - `POST /availability/day` → `DaySlotsResponse`
     - Request body: `DaySlotsRequest`
     - Returns available time slots for specified day
   - `POST /freebusy` → `FreeBusyResponse`
     - Request body: `FreeBusyRequest`
     - Returns busy intervals across calendars

6. **Add error handling and validation**
   
   - Implement proper HTTP status codes for different error types
   - Add authentication error handling (401 Unauthorized)
   - Add validation error handling (422 Unprocessable Entity)
   - Add Google API error handling (400 Bad Request, 403 Forbidden)
   - Add generic error handling (500 Internal Server Error)

7. **Add request validation**
   
   - Use Pydantic models for all request/response validation
   - Add proper type hints and field descriptions
   - Implement query parameter validation for date ranges
   - Add length limits and pattern validation for text fields

# 7) Types & Interfaces (if applicable)

```python
# app/routes/google_calendar.py
from fastapi import APIRouter, Depends, Query, Request, HTTPException
from typing import Optional
from ..services.google_calendar.orchestrator import GoogleCalendarService
from ..services.google_calendar.models import (
    OAuthStartRequest, OAuthStartResponse, OAuthCallbackRequest,
    CalendarListResponse, ListEventsQuery, ListEventsResponse,
    CreateEventRequest, EventResponse, UpdateEventRequest,
    DaySlotsRequest, DaySlotsResponse, FreeBusyRequest, FreeBusyResponse,
)

router = APIRouter(prefix="/google-calendar", tags=["google-calendar"])
svc = GoogleCalendarService()

@router.get("/oauth/start", response_model=OAuthStartResponse)
def oauth_start(user_wa_id: str, redirect_uri: str):
    # Implementation here
    pass

@router.get("/calendars", response_model=CalendarListResponse)
def list_calendars(user_wa_id: str):
    # Implementation here
    pass
```

# 8) Acceptance Criteria

- FastAPI router created with `/google-calendar` prefix
- All endpoints from PRD implemented with proper request/response models
- OAuth endpoints handle start and callback flows correctly
- Calendar and event endpoints provide full CRUD functionality
- Availability endpoints return properly formatted free slots
- Error handling covers all expected failure scenarios
- Request validation ensures data integrity
- Integration with Wappa router system works seamlessly

# 9) Testing Strategy

- Test all endpoints with mocked service responses
- Validate request/response models with sample data
- Test authentication error scenarios
- Test validation error scenarios (invalid dates, missing fields)
- Test OAuth flow endpoints with sample state/code values
- Verify proper HTTP status codes for different scenarios
- Test integration with Wappa router mounting

# 10) Notes / Links

- Reference existing Wappa FastAPI patterns for consistency
- Use proper HTTP status codes: 200 (success), 400 (bad request), 401 (unauthorized), 422 (validation error)
- Ensure all datetime parameters use ISO 8601 format
- Consider adding rate limiting headers for API consumers
- Support both JSON and form data where appropriate
- Include proper OpenAPI documentation for all endpoints