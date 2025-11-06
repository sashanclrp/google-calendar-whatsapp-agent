# Google Calendar Service Implementation Plan

## Overview

This document provides a comprehensive plan for implementing a Google Calendar service for the Wappa WhatsApp integration system. The service will allow WhatsApp users to connect their Google Calendar accounts via OAuth, store credentials per user, and perform calendar operations including event management and availability search.

## Project Structure

The implementation follows the established patterns from the existing Gmail service, providing:

- **OAuth 2.0 Integration**: Secure authentication flow with Google Calendar API
- **Calendar Operations**: List calendars, create/update events, search availability
- **WhatsApp Integration**: Natural language commands via WhatsApp
- **Google Meet Support**: Automatic Google Meet link generation for events
- **Availability Search**: Find free time slots using freebusy data

## Implementation Tasks

### 1. Project Setup ([task-001-project-setup.md](task-001-project-setup.md))
**Priority: P0 | Status: Planned**
- Create directory structure matching Gmail service patterns
- Implement base Pydantic models for request/response validation
- Define interface contracts for all service components
- Set up initial module files and imports

### 2. OAuth Implementation ([task-002-oauth-implementation.md](task-002-oauth-implementation.md))
**Priority: P0 | Status: Planned**
- Implement OAuth 2.0 flow with PKCE support
- Create CalendarAuthenticator with state management
- Handle credential storage per user WhatsApp ID
- Support ngrok for local development

### 3. API Client ([task-003-api-client.md](task-003-api-client.md))
**Priority: P0 | Status: Planned**
- Implement Google Calendar API v3 client
- Add calendar listing, event management operations
- Support Google Meet creation with conferenceDataVersion=1
- Handle freebusy queries across multiple calendars

### 4. Availability Solver ([task-004-availability-solver.md](task-004-availability-solver.md))
**Priority: P1 | Status: Planned**
- Create free slot finding algorithm
- Support configurable working hours (9-18 default)
- Handle multiple calendar merging and timezone awareness
- Optimize for performance with large datasets

### 5. Service Orchestrator ([task-005-service-orchestrator.md](task-005-service-orchestrator.md))
**Priority: P0 | Status: Planned**
- Coordinate all service components
- Provide unified API facade for routes
- Handle authentication middleware
- Implement business logic and error handling

### 6. FastAPI Routes ([task-006-fastapi-routes.md](task-006-fastapi-routes.md))
**Priority: P0 | Status: Planned**
- Create RESTful API endpoints with `/google-calendar` prefix
- Implement OAuth, calendar, event, and availability endpoints
- Use Pydantic models for request/response validation
- Integrate with Wappa router system

### 7. Testing ([task-007-testing.md](task-007-testing.md))
**Priority: P1 | Status: Planned**
- Create comprehensive test suite with pytest
- Mock Google Calendar API responses for testing
- Test all components: authenticator, API client, solver, orchestrator, routes
- Include integration tests for complete workflows

### 8. Wappa Integration ([task-008-wappa-integration.md](task-008-wappa-integration.md))
**Priority: P1 | Status: Planned**
- Integrate with Wappa WhatsApp bot functionality
- Create natural language command parsing
- Send OAuth URLs via WhatsApp messages
- Support Spanish language responses

### 9. Documentation ([task-009-documentation.md](task-009-documentation.md))
**Priority: P2 | Status: Planned**
- Create setup, API, deployment, and troubleshooting documentation
- Provide code examples and usage patterns
- Document security considerations and best practices
- Include troubleshooting guide for common issues

## Key Features

### OAuth Flow
- **Web-server OAuth**: Standard OAuth flow suitable for web applications
- **PKCE Support**: Enhanced security for public clients
- **State Management**: Prevent CSRF attacks with secure state validation
- **Token Storage**: Store credentials in `users/google_calendar/{user_wa_id}/token.json`

### Calendar Operations
- **List Calendars**: `GET /calendars` - List user's available calendars
- **Event Management**: `POST /events`, `PUT /events/{id}` - Create and update events
- **Event Search**: `GET /events` - Search events by time range and query
- **Google Meet**: Automatic Google Meet link generation for meetings

### Availability
- **Freebusy Queries**: `POST /freebusy` - Query busy intervals across calendars
- **Slot Finding**: `POST /availability/day` - Find available time slots
- **Working Hours**: Configurable working hours (default 9-18)
- **Multi-calendar**: Search availability across multiple calendars

### WhatsApp Integration
- **Natural Language**: Support commands like "conectar calendario", "mis eventos"
- **OAuth URLs**: Send OAuth connection URLs via WhatsApp
- **User-friendly**: Spanish language responses and help
- **ngrok Support**: Local development with mobile testing

## Technology Stack

- **Backend**: Python, FastAPI, Pydantic
- **Google APIs**: Google Calendar API v3, google-auth-oauthlib
- **Authentication**: OAuth 2.0 with PKCE
- **WhatsApp**: Wappa integration
- **Testing**: pytest, unittest.mock, responses
- **Development**: ngrok for OAuth callback testing

## Directory Structure

```
app/services/google_calendar/
├── __init__.py
├── auth/
│   ├── __init__.py
│   └── calendar_authenticator.py
├── api/
│   ├── __init__.py
│   └── calendar_api_client.py
├── availability/
│   ├── __init__.py
│   └── freebusy_solver.py
├── interfaces/
│   ├── __init__.py
│   ├── authenticator.py
│   ├── api_client.py
│   └── freebusy_solver.py
├── models.py
├── orchestrator.py
└── whatsapp_integration.py

app/routes/
└── google_calendar.py

docs/google-calendar/
├── README.md
├── SETUP.md
├── API.md
├── DEPLOYMENT.md
└── TROUBLESHOOTING.md

tests/services/google_calendar/
├── auth/
├── api/
├── availability/
├── integration/
└── conftest.py
```

## Quick Start

1. **Set up Google Cloud Console**:
   - Create OAuth 2.0 credentials
   - Enable Google Calendar API
   - Configure redirect URIs

2. **Install dependencies**:
   ```bash
   pip install google-auth google-auth-oauthlib google-api-python-client fastapi pydantic
   ```

3. **Run local development**:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. **Start ngrok for OAuth**:
   ```bash
   ngrok http 8000
   ```

## Security Considerations

- **OAuth Credentials**: Secure storage of Google OAuth credentials
- **User Tokens**: Encrypt and securely store user access tokens
- **HTTPS Required**: Use HTTPS in production for OAuth flows
- **State Validation**: Prevent CSRF attacks with secure state management
- **Token Refresh**: Handle token expiration and refresh automatically

## Deployment Checklist

- [ ] Google Cloud Console OAuth configuration
- [ ] Environment variables configured
- [ ] HTTPS endpoint configured for OAuth callbacks
- [ ] Database setup for user session storage
- [ ] Monitoring and logging configured
- [ ] Rate limiting implemented
- [ ] Security scanning completed

## API Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/oauth/start` | Get OAuth authorization URL |
| GET | `/oauth/callback` | Handle OAuth callback |
| GET | `/calendars` | List user calendars |
| GET | `/events` | List/search events |
| POST | `/events` | Create new event |
| PUT | `/events/{event_id}` | Update event |
| POST | `/availability/day` | Find available time slots |
| POST | `/freebusy` | Query busy intervals |

## Support

For implementation questions or issues, refer to the troubleshooting guide in `docs/google-calendar/TROUBLESHOOTING.md`.

---

**Next Steps**: Start with [task-001-project-setup.md](task-001-project-setup.md) to begin implementation.