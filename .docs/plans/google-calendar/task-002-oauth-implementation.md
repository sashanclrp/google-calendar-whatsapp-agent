---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-002"
title: "Google Calendar OAuth Implementation"
status: "planned"
priority: "P0"
labels: ["feature", "google-calendar", "oauth", "authentication"]
dependencies: ["task-001-project-setup.md"]
created: "2025-11-05"

# 1) High-Level Objective

Implement OAuth 2.0 flow for Google Calendar API with PKCE support, state management, and user credential storage following the Gmail service patterns.

# 2) Background / Context

The OAuth flow is critical for allowing WhatsApp users to connect their Google Calendar accounts. It must handle the web-server OAuth flow with proper state validation, PKCE for security, and storage of credentials per user WhatsApp ID.

# 3) Assumptions & Constraints

- ASSUMPTION: Use web-server OAuth flow (not installed app flow)
- Constraint: Support PKCE for enhanced security
- Constraint: Store credentials in `users/google_calendar/{user_wa_id}/token.json`
- Constraint: Must work with ngrok for local development
- Constraint: Handle token refresh automatically
- Constraint: Support multiple concurrent users

# 4) Dependencies (Other Tasks or Artifacts)

- task-001-project-setup.md (directory structure and models)
- Google OAuth2 credentials file
- Redis or temporary storage for state/PKCE verification

# 5) Context Plan

**Beginning (add to model context):**

- `/app/services/google_calendar/models.py` _(read-only)_
- `/app/services/gmail/auth/gmail_authenticator.py` _(read-only)_
- `/app/utils/exceptions.py` _(read-only)_

**End state (must exist after completion):**

- `/app/services/google_calendar/auth/calendar_authenticator.py`
- `/app/services/google_calendar/interfaces/authenticator.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create Calendar Authenticator Interface**
   
   - File: `app/services/google_calendar/interfaces/authenticator.py`
   - Define `CalendarAuthenticatorInterface` with methods:
     ```python
     def get_authorization_url(user_wa_id: str, redirect_uri: str, state: str) -> str
     def handle_oauth_callback(user_wa_id: str, code: str, state: str, redirect_uri: str) -> None
     def is_authenticated(user_wa_id: str) -> bool
     def get_credentials(user_wa_id: str) -> Credentials
     def refresh_token(user_wa_id: str) -> None
     ```

2. **Implement Calendar Authenticator**
   
   - File: `app/services/google_calendar/auth/calendar_authenticator.py`
   - Class: `CalendarAuthenticator(CalendarAuthenticatorInterface)`
   - SCOPES: `['https://www.googleapis.com/auth/calendar']`
   - Implement PKCE flow with `code_verifier` and `code_challenge`
   - Use `Flow.from_client_secrets_file()` for web-server flow
   - Store tokens in `users/google_calendar/{user_wa_id}/token.json`

3. **Add state management**
   
   - Implement secure state generation with nonce
   - Store state + PKCE verifier temporarily (Redis suggested)
   - Validate state on callback to prevent CSRF
   - Expire state after single use

4. **Implement OAuth methods**
   
   - `get_authorization_url()`: Generate auth URL with PKCE
   - `handle_oauth_callback()`: Exchange code for tokens, save to user directory
   - `is_authenticated()`: Check if valid token exists
   - `get_credentials()`: Load and return valid credentials
   - `refresh_token()`: Handle token refresh automatically

5. **Add error handling and logging**
   
   - Use existing logger utility from `app.utils.logger`
   - Handle token expiration and refresh errors
   - Provide meaningful error messages for OAuth failures
   - Log all authentication events for debugging

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/interfaces/authenticator.py
from abc import ABC, abstractmethod
from typing import Any
from google.oauth2.credentials import Credentials

class CalendarAuthenticatorInterface(ABC):
    @abstractmethod
    def get_authorization_url(self, user_wa_id: str, redirect_uri: str, state: str) -> str:
        pass
    
    @abstractmethod
    def handle_oauth_callback(self, user_wa_id: str, code: str, state: str, redirect_uri: str) -> None:
        pass
    
    @abstractmethod
    def is_authenticated(self, user_wa_id: str) -> bool:
        pass
    
    @abstractmethod
    def get_credentials(self, user_wa_id: str) -> Credentials:
        pass
```

# 8) Acceptance Criteria

- `CalendarAuthenticatorInterface` defines all required OAuth methods
- `CalendarAuthenticator` implements web-server OAuth flow with PKCE
- OAuth URLs generated with proper parameters (`access_type=offline`, `prompt=consent`)
- Credentials stored securely per user in `users/google_calendar/{user_wa_id}/token.json`
- State validation prevents CSRF attacks
- Token refresh handled automatically
- All methods properly logged and error-handled

# 9) Testing Strategy

- Test OAuth URL generation with sample user IDs
- Mock OAuth callback flow without real Google API
- Verify credential storage and retrieval
- Test state validation and expiration
- Verify PKCE challenge/response generation

# 10) Notes / Links

- Reference Gmail authenticator for error handling patterns
- Use `google_auth_oauthlib.flow.Flow` for web-server OAuth
- PKCE is required for public clients (mobile/web apps)
- Consider using Redis for state storage in production