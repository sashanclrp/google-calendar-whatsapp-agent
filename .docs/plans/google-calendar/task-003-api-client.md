---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-003"
title: "Google Calendar API Client Implementation"
status: "planned"
priority: "P0"
labels: ["feature", "google-calendar", "api-client", "calendar-operations"]
dependencies: ["task-001-project-setup.md", "task-002-oauth-implementation.md"]
created: "2025-11-05"

# 1) High-Level Objective

Implement the Google Calendar API client following the Gmail service patterns, providing methods for calendar listing, event management, and availability queries.

# 2) Background / Context

The API client will handle all direct Google Calendar API operations including listing calendars, creating/updating events, searching events, and querying availability. It must integrate with the authenticator to get valid credentials and follow the same error handling patterns as the Gmail service.

# 3) Assumptions & Constraints

- ASSUMPTION: Use authenticated service from CalendarAuthenticator
- Constraint: Follow same error handling patterns as Gmail API client
- Constraint: Handle Google API rate limits and errors gracefully
- Constraint: Support conferenceDataVersion=1 for Google Meet creation
- Constraint: Implement pagination for large result sets
- Constraint: Use proper timezone handling for all datetime operations

# 4) Dependencies (Other Tasks or Artifacts)

- task-002-oauth-implementation.md (CalendarAuthenticator)
- `/app/services/gmail/api/gmail_api_client.py` _(read-only)_
- Google Calendar API v3 documentation

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/google_calendar/auth/calendar_authenticator.py` _(read-only)_
- `/app/services/google_calendar/models.py` _(read-only)_
- `/app/services/gmail/api/gmail_api_client.py` _(read-only)_
- `/app/utils/exceptions.py` _(read-only)_

**End state (must exist after completion):**

- `/app/services/google_calendar/api/calendar_api_client.py`
- `/app/services/google_calendar/interfaces/api_client.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create Calendar API Client Interface**
   
   - File: `app/services/google_calendar/interfaces/api_client.py`
   - Define `CalendarApiClientInterface` with methods:
     ```python
     def list_calendars(user_wa_id: str) -> List[Dict[str, Any]]
     def list_events(user_wa_id: str, calendar_id: str, time_min: str, time_max: str, 
                     q: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]
     def create_event(user_wa_id: str, calendar_id: str, event: Dict[str, Any], 
                     with_meet: bool = True) -> Dict[str, Any]
     def update_event(user_wa_id: str, calendar_id: str, event_id: str, 
                     event: Dict[str, Any], send_updates: str = "none") -> Dict[str, Any]
     def get_freebusy(user_wa_id: str, calendar_ids: List[str], time_min: str, 
                     time_max: str, time_zone: str) -> Dict[str, Any]
     ```

2. **Implement Calendar API Client**
   
   - File: `app/services/google_calendar/api/calendar_api_client.py`
   - Class: `CalendarApiClient(CalendarApiClientInterface)`
   - Initialize with authenticated calendar service from authenticator
   - Use `build('calendar', 'v3', credentials=creds)` for service creation

3. **Implement calendar operations**
   
   - `list_calendars()`: Call `calendarList.list()` endpoint
   - `list_events()`: Call `events.list()` with search, pagination, and ordering
   - `create_event()`: Call `events.insert()` with conferenceDataVersion=1 when needed
   - `update_event()`: Call `events.update()` for full resource replacement
   - Handle all Google Calendar API-specific parameters

4. **Implement availability operations**
   
   - `get_freebusy()`: Call `freebusy.query()` across multiple calendars
   - Support timezone-aware datetime processing
   - Handle large time ranges efficiently

5. **Add error handling and logging**
   
   - Follow Gmail API client error handling patterns
   - Handle HttpError with appropriate status code checking
   - Log API operations for debugging and monitoring
   - Implement retry logic for transient failures

6. **Add utility methods**
   
   - Date/time parsing and formatting utilities
   - Event data validation before API calls
   - Response data transformation for consistent output

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/interfaces/api_client.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class CalendarApiClientInterface(ABC):
    @abstractmethod
    def list_calendars(self, user_wa_id: str) -> List[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def list_events(self, user_wa_id: str, calendar_id: str, time_min: str, 
                   time_max: str, q: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def create_event(self, user_wa_id: str, calendar_id: str, event: Dict[str, Any], 
                    with_meet: bool = True) -> Dict[str, Any]:
        pass
```

# 8) Acceptance Criteria

- `CalendarApiClientInterface` defines all calendar API methods
- `CalendarApiClient` implements Google Calendar API v3 operations
- All methods handle authentication through CalendarAuthenticator
- Error handling follows Gmail service patterns with proper HttpError processing
- Google Meet integration works with conferenceDataVersion=1
- Freebusy queries support multiple calendars and timezone handling
- API operations are properly logged and monitored

# 9) Testing Strategy

- Test all API methods with mocked Google Calendar service
- Verify error handling for various HTTP status codes
- Test Google Meet creation with conferenceDataVersion=1
- Validate freebusy query results across multiple calendars
- Test timezone handling and datetime formatting

# 10) Notes / Links

- Use `googleapiclient.discovery.build('calendar', 'v3')` for service creation
- Conference creation requires `conferenceDataVersion=1` parameter
- Freebusy API has specific rate limits - implement backoff if needed
- Timezone handling is critical - use ISO 8601 format consistently