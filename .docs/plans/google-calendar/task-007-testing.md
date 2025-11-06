---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-007"
title: "Google Calendar Service Testing Implementation"
status: "planned"
priority: "P1"
labels: ["feature", "google-calendar", "testing", "integration"]
dependencies: ["task-001-project-setup.md", "task-002-oauth-implementation.md", "task-003-api-client.md", "task-004-availability-solver.md", "task-005-service-orchestrator.md", "task-006-fastapi-routes.md"]
created: "2025-11-05"

# 1) High-Level Objective

Create comprehensive testing suite for the Google Calendar service including unit tests, integration tests, and end-to-end testing with mocked Google APIs.

# 2) Background / Context

Testing is crucial for ensuring the Google Calendar service works reliably. The test suite must cover all components: authenticator, API client, availability solver, orchestrator, and FastAPI routes. Integration tests should use mocked Google APIs to avoid requiring real Google credentials during development.

# 3) Assumptions & Constraints

- ASSUMPTION: Use pytest for testing framework
- Constraint: Focus on integration tests over unit tests
- Constraint: Mock Google Calendar API responses for testing
- Constraint: Test OAuth flow without real Google authentication
- Constraint: Include end-to-end tests for complete user workflows
- Constraint: Test error handling and edge cases
- Constraint: Ensure tests can run in CI/CD pipeline

# 4) Dependencies (Other Tasks or Artifacts)

- All previous implementation tasks completed
- pytest testing framework
- Google API mocking libraries (unittest.mock or responses library)

# 5) Context Plan

**Beginning (add to model context):**

- All implemented service modules _(read-only)_
- Existing test patterns from Gmail service _(reference)_
- pytest documentation _(reference)_

**End state (must exist after completion):**

- `/tests/services/google_calendar/` test directory structure
- Individual test files for each service component
- Integration tests for complete workflows
- Mock responses for Google Calendar API

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create test directory structure**
   
   - Create `/tests/services/google_calendar/` directory
   - Create subdirectories: `auth/`, `api/`, `availability/`
   - Add `__init__.py` files and conftest.py for pytest configuration

2. **Create mocked Google API responses**
   
   - File: `tests/conftest.py`
   - Define mock responses for all Google Calendar API endpoints:
     - `calendarList.list()` response
     - `events.list()` response with various event types
     - `events.insert()` response for event creation
     - `events.update()` response for event updates
     - `freebusy.query()` response with busy intervals
     - OAuth token exchange responses

3. **Test authenticator component**
   
   - File: `tests/services/google_calendar/auth/test_calendar_authenticator.py`
   - Test OAuth URL generation with PKCE
   - Test OAuth callback handling with state validation
   - Test credential storage and retrieval
   - Test token refresh logic
   - Test authentication status checks

4. **Test API client component**
   
   - File: `tests/services/google_calendar/api/test_calendar_api_client.py`
   - Test calendar listing with mocked responses
   - Test event listing with search and pagination
   - Test event creation with and without Google Meet
   - Test event updates and modifications
   - Test freebusy queries across multiple calendars
   - Test error handling for various HTTP status codes

5. **Test availability solver**
   
   - File: `tests/services/google_calendar/availability/test_freebusy_solver.py`
   - Test free slot finding algorithm with various busy patterns
   - Test working hours filtering
   - Test multiple calendar merging
   - Test timezone handling
   - Test edge cases: no free slots, all-day events, overlapping intervals

6. **Test service orchestrator**
   
   - File: `tests/services/google_calendar/test_orchestrator.py`
   - Test service coordination between components
   - Test authentication middleware
   - Test error propagation and handling
   - Test dependency injection and component initialization

7. **Test FastAPI routes**
   
   - File: `tests/routes/test_google_calendar.py`
   - Test OAuth endpoints with FastAPI TestClient
   - Test calendar and event endpoints
   - Test availability endpoints
   - Test request validation and error responses
   - Test authentication requirements

8. **Add integration tests**
   
   - File: `tests/integration/test_complete_workflow.py`
   - Test complete OAuth flow simulation
   - Test end-to-end event creation and management
   - Test availability search workflow
   - Test error scenarios across multiple components

9. **Add test utilities and fixtures**
   
   - Shared test fixtures for common data
   - Mock authenticator for testing
   - Helper functions for generating test data
   - Test database/file system isolation

# 7) Types & Interfaces (if applicable)

```python
# tests/conftest.py
import pytest
from unittest.mock import Mock
from datetime import datetime, date

@pytest.fixture
def mock_calendar_service():
    """Mock GoogleCalendarService for testing"""
    service = Mock()
    return service

@pytest.fixture
def sample_calendar_list():
    """Sample calendar list response from Google API"""
    return {
        "items": [
            {
                "id": "primary",
                "summary": "Primary Calendar",
                "timeZone": "America/Bogota",
                "accessRole": "owner"
            }
        ]
    }

@pytest.fixture
def sample_event_list():
    """Sample event list response from Google API"""
    return {
        "items": [
            {
                "id": "event123",
                "summary": "Test Meeting",
                "start": {"dateTime": "2025-11-06T10:00:00-05:00"},
                "end": {"dateTime": "2025-11-06T11:00:00-05:00"}
            }
        ]
    }
```

# 8) Acceptance Criteria

- All service components have comprehensive test coverage
- OAuth flow tested without requiring real Google authentication
- API client tested with mocked Google Calendar API responses
- Availability solver tested with various busy pattern scenarios
- FastAPI routes tested with TestClient and proper validation
- Integration tests cover complete user workflows
- Error handling and edge cases thoroughly tested
- All tests can run in isolation and CI/CD pipeline
- Test fixtures provide reusable test data

# 9) Testing Strategy

- Use pytest fixtures for dependency injection and data setup
- Mock all external dependencies (Google APIs, file system, network)
- Test both success and failure scenarios for each method
- Include performance tests for availability algorithm
- Test concurrent user scenarios where applicable
- Validate all Pydantic model serialization/deserialization
- Test rate limiting and error recovery mechanisms

# 10) Notes / Links

- Use `responses` library for HTTP request mocking
- Mock Google API responses based on actual Google Calendar API documentation
- Test with realistic data patterns (timezone handling, date formats)
- Include tests for backward compatibility and API versioning
- Test with various user configurations (different calendars, permissions)
- Consider adding load tests for availability queries with large datasets