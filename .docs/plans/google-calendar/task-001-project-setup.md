---
description:
  globs:
  alwaysApply: false
---

# INSTRUCTIONS — READ THIS FIRST WHEN CREATING NEW TASKS

This file is a single, self-contained TASK for an AI agent. **One task = one file.**
Follow the steps below when creating new tasks.

1. **Name your file**: place under `./tasks/` and use kebab-case, e.g., `add-bar-chart.md`.
2. **Fill the frontmatter** (above) completely. Keep `title`, `status`, and `owner` accurate.
3. **Use information-dense keywords** throughout (exact file paths, function signatures, type names, constants, CLI flags).
4. **Define types first** if adding new data structures. Reference those types by exact name in later steps.
5. **Order your steps** so later steps explicitly reference earlier artifacts by name (files, types, functions).
6. **Keep scope tight**: this task should be completable independently. If it's large, split into multiple task files and add them to `dependencies`.
7. **Acceptance criteria** must be testable and unambiguous. Include file paths for tests and example CLI/API usage.
8. **Context plan** must list the files to add to the model's context at the start (mark dep files read-only) and which files must exist at the end.
9. **Testing strategy** use primarily integration tests, calling real APIs. No useless unit tests that just test the properties of the class. No tests for front end.

---

id: "TASK-GCAL-001"
title: "Google Calendar Service Project Setup"
status: "planned"
priority: "P0"
labels: ["feature", "google-calendar", "setup", "project"]
dependencies: []
created: "2025-11-05"

# 1) High-Level Objective

Create the foundational project structure and configuration for the Google Calendar service within the `/service` folder, following the established Gmail service patterns.

# 2) Background / Context

We are implementing a Google Calendar service for Wappa integration. The service should allow WhatsApp users to connect their Google Calendar via OAuth, store credentials per user, and provide API endpoints for calendar operations including event management and availability search. This follows the same patterns used in the existing Gmail service.

# 3) Assumptions & Constraints

- ASSUMPTION: Use the same directory structure and patterns as the existing Gmail service
- Constraint: Must integrate with Wappa FastAPI application
- Constraint: Support OAuth flow with ngrok for local development
- Constraint: Store user credentials in `users/google_calendar/{user_wa_id}/` structure
- Constraint: Use Pydantic models for request/response validation

# 4) Dependencies (Other Tasks or Artifacts)

- Existing Gmail service structure at `/app/services/gmail/`
- Wappa FastAPI application with router support
- Google Cloud Console OAuth2 credentials setup

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/gmail/__init__.py` _(read-only)_
- `/app/services/gmail/auth/gmail_authenticator.py` _(read-only)_
- `/app/services/gmail/api/gmail_api_client.py` _(read-only)_
- `/app/services/gmail/interfaces/` _(read-only)_

**End state (must exist after completion):**

- `/app/services/google_calendar/__init__.py`
- `/app/services/google_calendar/auth/`
- `/app/services/google_calendar/api/`
- `/app/services/google_calendar/availability/`
- `/app/services/google_calendar/interfaces/`
- `/app/services/google_calendar/models.py`
- `/app/services/google_calendar/orchestrator.py`
- `/app/routes/google_calendar.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create service directory structure**
   
   - Create `/app/services/google_calendar/` main directory
   - Create subdirectories: `auth/`, `api/`, `availability/`, `interfaces/`
   - Add `__init__.py` files to all directories

2. **Create base module initialization**
   
   - File: `app/services/google_calendar/__init__.py`
   - Export main service classes and constants
   - Define Google Calendar API scopes: `['https://www.googleapis.com/auth/calendar']`

3. **Create Pydantic models base**
   
   - File: `app/services/google_calendar/models.py`
   - Define base request/response models following PRD specifications
   - Include OAuth models, calendar models, event models, availability models

4. **Create interface definitions**
   
   - File: `app/services/google_calendar/interfaces/__init__.py`
   - Create interface contracts for:
     - `CalendarAuthenticatorInterface`
     - `CalendarApiClientInterface` 
     - `FreeBusySolverInterface`

5. **Create empty module files**
   
   - `app/services/google_calendar/auth/__init__.py`
   - `app/services/google_calendar/api/__init__.py`
   - `app/services/google_calendar/availability/__init__.py`
   - `app/services/google_calendar/orchestrator.py` (empty class)
   - `app/routes/google_calendar.py` (empty router)

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/models.py
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, HttpUrl, EmailStr
from datetime import datetime, date

# OAuth Models
class OAuthStartRequest(BaseModel):
    user_wa_id: str
    redirect_uri: HttpUrl

class OAuthStartResponse(BaseModel):
    authorization_url: HttpUrl
    state: str

# Calendar Models
class CalendarListEntry(BaseModel):
    id: str
    summary: Optional[str] = None
    timeZone: Optional[str] = None
    accessRole: Optional[str] = None
```

# 8) Acceptance Criteria

- All directory structure created matching Gmail service pattern
- Base `__init__.py` files exist with proper exports
- `models.py` contains all Pydantic models from PRD
- Interface contracts defined in `interfaces/` directory
- Empty orchestrator and routes files created for next tasks

# 9) Testing Strategy

- Verify directory structure matches expected pattern
- Import all modules to ensure no syntax errors
- Validate Pydantic models with sample data
- Check interface implementations are properly typed

# 10) Notes / Links

- Reference Gmail service structure for patterns
- Follow PRD specifications for all model definitions
- Prepare for OAuth flow implementation in next task