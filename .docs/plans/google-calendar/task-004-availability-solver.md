---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-004"
title: "Google Calendar Availability Solver Implementation"
status: "planned"
priority: "P1"
labels: ["feature", "google-calendar", "availability", "freebusy", "scheduling"]
dependencies: ["task-001-project-setup.md", "task-003-api-client.md"]
created: "2025-11-05"

# 1) High-Level Objective

Implement the availability solver that finds free time slots in a user's calendar using freebusy data, supporting working hours, duration preferences, and multiple calendars.

# 2) Background / Context

The availability solver is crucial for scheduling functionality. It must take freebusy data from Google Calendar API and compute available time slots that meet user preferences like working hours, meeting duration, and calendar selection. This enables smart scheduling suggestions through WhatsApp.

# 3) Assumptions & Constraints

- ASSUMPTION: Use freebusy query data from CalendarApiClient
- Constraint: Support configurable working hours (default 9-18)
- Constraint: Handle multiple calendars simultaneously
- Constraint: Return contiguous time slots only
- Constraint: Consider timezone properly
- Constraint: Handle edge cases like holidays, weekends, all-day events
- Constraint: Optimize for performance with large calendar datasets

# 4) Dependencies (Other Tasks or Artifacts)

- task-003-api-client.md (CalendarApiClient with get_freebusy method)
- `/app/services/google_calendar/models.py` _(read-only)_
- Standard datetime and timedelta operations

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/google_calendar/api/calendar_api_client.py` _(read-only)_
- `/app/services/google_calendar/models.py` _(read-only)_
- Python `datetime`, `timedelta` modules _(reference)_

**End state (must exist after completion):**

- `/app/services/google_calendar/availability/freebusy_solver.py`
- `/app/services/google_calendar/interfaces/freebusy_solver.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create FreeBusy Solver Interface**
   
   - File: `app/services/google_calendar/interfaces/freebusy_solver.py`
   - Define `FreeBusySolverInterface` with method:
     ```python
     def find_free_slots(user_wa_id: str, date: date, duration_min: int, 
                        work_hours: Tuple[int, int] = (9, 18), 
                        calendars: List[str] = ["primary"]) -> List[Dict[str, Any]]
     ```

2. **Implement FreeBusy Solver**
   
   - File: `app/services/google_calendar/availability/freebusy_solver.py`
   - Class: `FreeBusySolver(FreeBusySolverInterface)`
   - Initialize with CalendarApiClient dependency injection

3. **Implement core algorithm**
   
   - `find_free_slots()`: Main algorithm that:
     1. Queries freebusy data for all specified calendars
     2. Merges busy intervals across calendars
     3. Applies working hours constraints
     4. Finds contiguous free slots >= duration_min
     5. Returns formatted time slot results

4. **Add time interval processing**
   
   - Merge overlapping busy intervals efficiently
   - Handle all-day events (marked with `date` instead of `dateTime`)
   - Account for timezone differences
   - Process intervals in UTC then convert to local timezone

5. **Add working hours logic**
   
   - Apply work_hours parameter (e.g., 9, 18 = 9 AM to 6 PM)
   - Skip weekends unless explicitly configured
   - Handle partial days (start/end times)
   - Support custom business days configuration

6. **Add slot optimization**
   
   - Ensure minimum duration requirements
   - Prefer slots that align with common meeting times
   - Avoid splitting long free periods unnecessarily
   - Return slots sorted by start time

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/interfaces/freebusy_solver.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple
from datetime import date, datetime

class FreeBusySolverInterface(ABC):
    @abstractmethod
    def find_free_slots(self, user_wa_id: str, date: date, duration_min: int,
                       work_hours: Tuple[int, int] = (9, 18),
                       calendars: List[str] = ["primary"]) -> List[Dict[str, Any]]:
        pass

# Return format for free slots:
# [
#     {
#         "start": "2025-11-06T09:00:00-05:00",
#         "end": "2025-11-06T09:30:00-05:00",
#         "duration_min": 30
#     }
# ]
```

# 8) Acceptance Criteria

- `FreeBusySolverInterface` defines find_free_slots method with proper signature
- `FreeBusySolver` implements algorithm using CalendarApiClient freebusy queries
- Algorithm correctly merges busy intervals across multiple calendars
- Working hours logic filters slots appropriately (9-18 by default)
- All-day events and timezone handling work correctly
- Returned slots are contiguous and meet duration requirements
- Performance optimized for large calendar datasets

# 9) Testing Strategy

- Test with mocked freebusy data showing various busy patterns
- Verify working hours filtering (only return slots within configured hours)
- Test multiple calendar merging (busy in any calendar = unavailable)
- Test edge cases: no free slots, all-day busy, partial day availability
- Validate timezone handling with different time zones
- Test performance with large numbers of busy intervals

# 10) Notes / Links

- Freebusy API returns busy intervals as objects with `start` and `end`
- All-day events use `date` field instead of `dateTime`
- Algorithm should handle overlapping intervals gracefully
- Consider timezone conversion carefully - store everything in UTC internally
- Return times in ISO 8601 format with timezone offset