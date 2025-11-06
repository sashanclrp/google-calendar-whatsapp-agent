---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-005"
title: "Google Calendar Service Orchestrator Implementation"
status: "planned"
priority: "P0"
labels: ["feature", "google-calendar", "orchestrator", "service-layer"]
dependencies: ["task-002-oauth-implementation.md", "task-003-api-client.md", "task-004-availability-solver.md"]
created: "2025-11-05"

# 1) High-Level Objective

Implement the service orchestrator that coordinates all Google Calendar operations, providing a unified API facade for the FastAPI routes and other services.

# 2) Background / Context

The orchestrator serves as the main entry point for Google Calendar operations, coordinating between the authenticator, API client, and availability solver. It handles the business logic and provides a clean interface for the API routes to consume, following the service layer pattern established in the Gmail service.

# 3) Assumptions & Constraints

- ASSUMPTION: Use dependency injection for all component dependencies
- Constraint: Handle authentication checks before all operations
- Constraint: Provide consistent error handling and logging
- Constraint: Support both individual and batch operations
- Constraint: Follow same patterns as Gmail service orchestrator
- Constraint: Include state management for OAuth flow

# 4) Dependencies (Other Tasks or Artifacts)

- task-002-oauth-implementation.md (CalendarAuthenticator)
- task-003-api-client.md (CalendarApiClient)
- task-004-availability-solver.md (FreeBusySolver)
- `/app/services/gmail/gmail.py` _(read-only)_ - for service pattern reference

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/google_calendar/auth/calendar_authenticator.py` _(read-only)_
- `/app/services/google_calendar/api/calendar_api_client.py` _(read-only)_
- `/app/services/google_calendar/availability/freebusy_solver.py` _(read-only)_
- `/app/services/google_calendar/models.py` _(read-only)_

**End state (must exist after completion):**

- `/app/services/google_calendar/orchestrator.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create GoogleCalendarService class**
   
   - File: `app/services/google_calendar/orchestrator.py`
   - Class: `GoogleCalendarService`
   - Initialize with dependency injection:
     ```python
     def __init__(self, 
                  authenticator: CalendarAuthenticatorInterface = None,
                  api_client: CalendarApiClientInterface = None,
                  freebusy_solver: FreeBusySolverInterface = None):
     ```

2. **Implement OAuth management methods**
   
   - `issue_state(user_wa_id: str) -> str`: Generate and store OAuth state with PKCE
   - `get_authorization_url(user_wa_id: str, redirect_uri: str, state: str) -> str`
   - `handle_oauth_callback(user_wa_id: str, code: str, state: str, redirect_uri: str) -> None`

3. **Implement calendar operations methods**
   
   - `list_calendars(user_wa_id: str) -> List[Dict[str, Any]]`
   - `list_events(user_wa_id: str, calendar_id: str, time_min: str, time_max: str, 
                 q: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]`
   - `create_event(user_wa_id: str, calendar_id: str, event: Dict[str, Any], 
                  with_meet: bool = True) -> Dict[str, Any]`
   - `update_event(user_wa_id: str, calendar_id: str, event_id: str, 
                  event: Dict[str, Any], send_updates: str = "none") -> Dict[str, Any]`

4. **Implement availability methods**
   
   - `get_freebusy(user_wa_id: str, calendar_ids: List[str], time_min: str, 
                  time_max: str, time_zone: str) -> Dict[str, Any]`
   - `find_free_slots(user_wa_id: str, date: date, duration_min: int,
                     work_hours: Tuple[int, int] = (9, 18),
                     calendars: List[str] = ["primary"]) -> List[Dict[str, Any]]`

5. **Add authentication middleware**
   
   - `require_authentication(user_wa_id: str) -> None`: Verify user is authenticated
   - Check credential validity and handle refresh automatically
   - Raise appropriate exceptions for unauthenticated users

6. **Add utility methods**
   
   - `is_authenticated(user_wa_id: str) -> bool`: Check authentication status
   - `get_auth_status(user_wa_id: str) -> Dict[str, Any]`: Return auth details
   - Handle timezone parsing and validation
   - Event data validation before API calls

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/orchestrator.py
from typing import List, Dict, Any, Optional, Tuple
from datetime import date
from .auth.calendar_authenticator import CalendarAuthenticator
from .api.calendar_api_client import CalendarApiClient
from .availability.freebusy_solver import FreeBusySolver

class GoogleCalendarService:
    def __init__(self, 
                 authenticator: CalendarAuthenticatorInterface = None,
                 api_client: CalendarApiClientInterface = None,
                 freebusy_solver: FreeBusySolverInterface = None):
        self.authenticator = authenticator or CalendarAuthenticator()
        self.api_client = api_client or CalendarApiClient(self.authenticator)
        self.freebusy_solver = freebusy_solver or FreeBusySolver(self.api_client)
        self.logger = get_logger("google_calendar_service")
```

# 8) Acceptance Criteria

- `GoogleCalendarService` coordinates all calendar operations seamlessly
- OAuth state management works with PKCE verification
- All API operations check authentication before proceeding
- Error handling is consistent across all methods
- Dependency injection allows for easy testing and mocking
- Service methods provide clean, business-logic-level APIs
- Integration with authenticator, API client, and solver is transparent

# 9) Testing Strategy

- Test service orchestration with mocked dependencies
- Verify authentication checks happen before all operations
- Test OAuth state generation and validation
- Validate error handling for various failure scenarios
- Test dependency injection and default component creation
- Verify logging and monitoring of service operations

# 10) Notes / Links

- Follow patterns established in Gmail service orchestrator
- Ensure all methods have proper docstrings and type hints
- Include comprehensive error handling and logging
- Consider adding method-level caching for frequently accessed data
- Support both synchronous and asynchronous operation patterns if needed