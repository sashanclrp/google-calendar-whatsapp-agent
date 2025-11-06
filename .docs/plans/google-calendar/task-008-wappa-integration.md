---
description:
  globs:
  alwaysApply: false
---

id: "TASK-GCAL-008"
title: "Google Calendar Wappa Integration"
status: "planned"
priority: "P1"
labels: ["feature", "google-calendar", "wappa", "integration", "whatsapp"]
dependencies: ["task-006-fastapi-routes.md"]
created: "2025-11-05"

# 1) High-Level Objective

Integrate the Google Calendar service with the Wappa application, enabling WhatsApp users to connect their calendars and perform scheduling operations through WhatsApp messages.

# 2) Background / Context

The Google Calendar service must integrate seamlessly with Wappa's WhatsApp bot functionality. Users should be able to request calendar connections via WhatsApp, receive OAuth URLs, and perform calendar operations through conversational interfaces. This requires proper Wappa event handling, message templates, and error handling.

# 3) Assumptions & Constraints

- ASSUMPTION: Wappa application supports custom settings and router mounting
- Constraint: Users identified by WhatsApp user ID (user_wa_id)
- Constraint: OAuth URLs must be sent via WhatsApp messages
- Constraint: Support ngrok for local development with mobile testing
- Constraint: Handle WhatsApp message size limitations
- Constraint: Provide user-friendly error messages in WhatsApp format
- Constraint: Support multilingual responses (Spanish primary)

# 4) Dependencies (Other Tasks or Artifacts)

- task-006-fastapi-routes.md (FastAPI routes implemented)
- Wappa application structure and settings system
- WhatsApp message formatting and templates

# 5) Context Plan

**Beginning (add to model context):**

- `/app/routes/google_calendar.py` _(read-only)_
- Wappa application configuration patterns _(reference)_
- WhatsApp message handling patterns _(reference)_

**End state (must exist after completion):**

- `/app/config/google_calendar_settings.py`
- `/app/master_event.py` integration
- `/app/services/google_calendar/whatsapp_integration.py`

# 6) Low-Level Steps (Ordered, information-dense)

1. **Create Google Calendar Wappa settings**
   
   - File: `app/config/google_calendar_settings.py`
   - Extend WappaSettings with Google Calendar configuration:
     ```python
     class GoogleCalendarSettings(WappaSettings):
         GOOGLE_CLIENT_ID: Optional[str] = os.getenv("GOOGLE_CLIENT_ID")
         GOOGLE_CLIENT_SECRET: Optional[str] = os.getenv("GOOGLE_CLIENT_SECRET") 
         GOOGLE_REDIRECT_URI: str = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000")
         NGROK_SUBDOMAIN: Optional[str] = os.getenv("NGROK_SUBDOMAIN")
     ```

2. **Add router to Wappa application**
   
   - File: `app/main.py` (or Wappa startup)
   - Import Google Calendar router and mount it:
     ```python
     from app.routes.google_calendar import router as google_calendar_router
     app.add_router(google_calendar_router, prefix="/google-calendar", tags=["google-calendar"])
     ```

3. **Create WhatsApp integration service**
   
   - File: `app/services/google_calendar/whatsapp_integration.py`
   - Class: `GoogleCalendarWhatsAppIntegration`
   - Methods for handling WhatsApp user interactions:
     - `send_oauth_url(user_wa_id: str, redirect_uri: str) -> None`
     - `handle_calendar_command(user_wa_id: str, command: str) -> None`
     - `send_availability_options(user_wa_id: str, slots: List[Dict]) -> None`

4. **Integrate with Wappa event handling**
   
   - File: `app/master_event.py`
   - Extend WappaEventHandler with Google Calendar integration:
     - Detect calendar-related commands in messages
     - Handle OAuth URL requests
     - Process calendar operation commands
     - Send formatted responses back to users

5. **Create message templates**
   
   - Define WhatsApp message templates for:
     - OAuth connection requests
     - Calendar listing responses
     - Event creation confirmations
     - Availability search results
     - Error messages
   - Support for Spanish language responses

6. **Add OAuth URL generation for WhatsApp**
   
   - Generate OAuth URLs with proper ngrok forwarding for mobile
   - Handle WhatsApp deep linking if supported
   - Format OAuth URLs for mobile browser compatibility
   - Include state parameter for user identification

7. **Handle calendar command parsing**
   
   - Parse user commands like:
     - "conectar calendario" (connect calendar)
     - "mis eventos" (my events)
     - "buscar disponibilidad" (search availability)
     - "crear evento" (create event)
   - Extract parameters from natural language

8. **Add ngrok configuration**
   
   - Configure ngrok subdomain for local development
   - Update Google OAuth redirect URIs for ngrok
   - Handle dynamic ngrok URL updates

# 7) Types & Interfaces (if applicable)

```python
# app/services/google_calendar/whatsapp_integration.py
from typing import List, Dict, Any, Optional
from wappa import WappaEventHandler

class GoogleCalendarWhatsAppIntegration:
    def __init__(self, calendar_service: GoogleCalendarService, messenger: Any):
        self.calendar_service = calendar_service
        self.messenger = messenger
    
    async def handle_calendar_message(self, user_wa_id: str, message: str):
        """Handle incoming WhatsApp messages related to calendar"""
        message_lower = message.lower()
        
        if "conectar" in message_lower and "calendario" in message_lower:
            await self._handle_connect_request(user_wa_id)
        elif "mis eventos" in message_lower:
            await self._handle_list_events(user_wa_id)
        elif "disponibilidad" in message_lower:
            await self._handle_availability_request(user_wa_id)
        # Add more command handlers
    
    async def _handle_connect_request(self, user_wa_id: str):
        """Send OAuth URL to user for calendar connection"""
        redirect_uri = f"https://{settings.ngrok_subdomain}.ngrok.io/google-calendar/oauth/callback"
        auth_url = self.calendar_service.get_authorization_url(user_wa_id, redirect_uri)
        
        message = f"🔗 *Conecta tu Google Calendar*\n\n"
        message += f"1. Toca este enlace: {auth_url}\n"
        message += f"2. Autoriza el acceso a tu calendario\n"
        message += f"3. Regresa a WhatsApp\n\n"
        message += f"¡Tu calendario estará listo para usar!"
        
        await self.messenger.send_text(message, user_wa_id)
```

# 8) Acceptance Criteria

- Wappa application successfully mounts Google Calendar router
- WhatsApp users can request calendar connections via natural language
- OAuth URLs are generated and sent via WhatsApp messages
- Calendar commands are parsed and executed correctly
- Responses are formatted appropriately for WhatsApp
- ngrok configuration works for local development
- Spanish language support integrated
- Error messages are user-friendly and informative

# 9) Testing Strategy

- Test WhatsApp message parsing with various command formats
- Test OAuth URL generation with ngrok configuration
- Test integration with Wappa event handling system
- Test message formatting and template responses
- Test error handling for invalid commands
- Test with real WhatsApp webhooks (if possible)
- Test with mobile OAuth flow using ngrok

# 10) Notes / Links

- Use Wappa's existing patterns for event handling and messaging
- Consider rate limiting for OAuth requests per user
- Support both command-based and natural language parsing
- Include help text for available calendar commands
- Test with actual WhatsApp Business API for full integration
- Consider adding persistent storage for user calendar preferences