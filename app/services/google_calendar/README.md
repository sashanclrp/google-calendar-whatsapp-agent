# Google Calendar Service Documentation

Complete guide for integrating Google Calendar with your WhatsApp bot using the `GoogleCalendarService`.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Configuration](#configuration)
3. [OAuth Authentication Flow](#oauth-authentication-flow)
4. [Calendar Operations](#calendar-operations)
5. [Availability & Scheduling](#availability--scheduling)
6. [Error Handling](#error-handling)
7. [Complete Examples](#complete-examples)

---

## Quick Start

### Installation & Setup

1. **Install dependencies** (already in `pyproject.toml`):
```bash
uv sync
```

2. **Configure environment variables** in `.env`:
```bash
GOOGLE_OAUTH_CLIENT_ID=your_client_id_here
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret_here
GOOGLE_CALENDAR_REDIRECT_URI=https://your-domain.com/oauth/callback
```

3. **Import the service**:
```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
```

---

## Configuration

### Getting Google OAuth Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable **Google Calendar API**:
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Calendar API"
   - Click "Enable"
4. Create **OAuth 2.0 Client ID**:
   - Navigate to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client ID"
   - Application type: "Web application"
   - Add authorized redirect URI: `https://your-domain.com/oauth/callback`
   - Copy Client ID and Client Secret

5. Add to `.env` file:
```bash
GOOGLE_OAUTH_CLIENT_ID=123456789-abcdefghijk.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=GOCSPX-abc123def456ghi789
GOOGLE_CALENDAR_REDIRECT_URI=https://your-domain.com/oauth/callback
```

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_OAUTH_CLIENT_ID` | Yes | OAuth 2.0 Client ID from Google Cloud Console |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Yes | OAuth 2.0 Client Secret |
| `GOOGLE_CALENDAR_REDIRECT_URI` | Yes | Authorized redirect URI for OAuth callback |

---

## OAuth Authentication Flow

### Overview

The service uses **OAuth 2.0 Web Server Flow with PKCE** for secure authentication. Each WhatsApp user gets their own isolated credentials stored in `users/google_calendar/{user_wa_id}/token.json`.

### Step-by-Step Implementation

#### Step 1: Generate Authorization URL

When a user wants to connect their Google Calendar, generate an authorization URL:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()

# User's WhatsApp ID (unique identifier)
user_wa_id = "1234567890"

# Generate secure state parameter for CSRF protection
state = service.issue_state(user_wa_id)

# Your OAuth redirect URI (from .env)
redirect_uri = "https://your-domain.com/oauth/callback"

# Generate authorization URL
auth_url = service.get_authorization_url(
    user_wa_id=user_wa_id,
    redirect_uri=redirect_uri,
    state=state
)

# Send this URL to the user (via WhatsApp, SMS, etc.)
print(f"Please visit this URL to authorize: {auth_url}")
```

**What happens:**
- User clicks the URL and is redirected to Google's consent screen
- User grants calendar permissions
- Google redirects back to your `redirect_uri` with `code` and `state` parameters

#### Step 2: Handle OAuth Callback

Create a webhook endpoint to handle Google's OAuth callback:

```python
from fastapi import APIRouter, Query, HTTPException
from app.services.google_calendar import GoogleCalendarService

router = APIRouter(prefix="/oauth")
service = GoogleCalendarService()

@router.get("/callback")
async def google_oauth_callback(
    code: str = Query(..., description="Authorization code from Google"),
    state: str = Query(..., description="State parameter for CSRF validation"),
    user_wa_id: str = Query(..., description="WhatsApp user ID")
):
    """Handle OAuth callback from Google."""

    # Your OAuth redirect URI (must match authorization request)
    redirect_uri = "https://your-domain.com/oauth/callback"

    try:
        # Exchange authorization code for access token
        service.handle_oauth_callback(
            user_wa_id=user_wa_id,
            code=code,
            state=state,
            redirect_uri=redirect_uri
        )

        return {"status": "success", "message": "Calendar connected successfully!"}

    except ValueError as e:
        # State validation failed (CSRF attack detected)
        raise HTTPException(status_code=400, detail=f"Invalid state: {e}")

    except Exception as e:
        # Token exchange failed
        raise HTTPException(status_code=500, detail=f"Authentication failed: {e}")
```

#### Step 3: Check Authentication Status

Before making any calendar API calls, verify the user is authenticated:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Simple check
if service.is_authenticated(user_wa_id):
    print("User is authenticated!")
else:
    print("User needs to authenticate first")

# Detailed status
status = service.get_auth_status(user_wa_id)
print(f"Authenticated: {status['is_authenticated']}")
print(f"Credentials stored at: {status['credentials_path']}")
```

#### Step 4: Revoke Access (Optional)

Allow users to disconnect their Google Calendar:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

try:
    service.revoke_credentials(user_wa_id)
    print("Calendar access revoked successfully")
except FileNotFoundError:
    print("User was not authenticated")
```

### Complete OAuth Flow Example

```python
from app.services.google_calendar import GoogleCalendarService

def connect_google_calendar(user_wa_id: str) -> str:
    """Initiate OAuth flow for a user."""
    service = GoogleCalendarService()

    # Check if already authenticated
    if service.is_authenticated(user_wa_id):
        return "You're already connected to Google Calendar!"

    # Generate authorization URL
    state = service.issue_state(user_wa_id)
    redirect_uri = "https://your-domain.com/oauth/callback"

    auth_url = service.get_authorization_url(
        user_wa_id=user_wa_id,
        redirect_uri=redirect_uri,
        state=state
    )

    return f"Click here to connect your Google Calendar: {auth_url}"


def handle_callback(user_wa_id: str, code: str, state: str):
    """Handle OAuth callback after user grants permission."""
    service = GoogleCalendarService()
    redirect_uri = "https://your-domain.com/oauth/callback"

    try:
        service.handle_oauth_callback(user_wa_id, code, state, redirect_uri)
        return "Successfully connected to Google Calendar!"
    except ValueError:
        return "Invalid request. Please try again."
    except Exception as e:
        return f"Failed to connect: {e}"
```

---

## Calendar Operations

All calendar operations require the user to be authenticated first. If not authenticated, operations will raise `AuthenticationError`.

### List All Calendars

Retrieve all calendars the user has access to:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# List all calendars
calendars = service.list_calendars(user_wa_id)

for calendar in calendars:
    name = calendar.get('summary')
    cal_id = calendar.get('id')
    is_primary = calendar.get('primary', False)

    print(f"Calendar: {name}")
    print(f"  ID: {cal_id}")
    print(f"  Primary: {is_primary}")
    print()
```

**Response format:**
```python
[
    {
        'id': 'user@gmail.com',
        'summary': 'Personal Calendar',
        'primary': True,
        'timeZone': 'America/New_York',
        'accessRole': 'owner'
    },
    {
        'id': 'family123@group.calendar.google.com',
        'summary': 'Family Events',
        'primary': False,
        'timeZone': 'America/New_York',
        'accessRole': 'reader'
    }
]
```

### List Events

Retrieve events within a time range:

```python
from datetime import datetime, timedelta, timezone
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Get events for next 7 days
now = datetime.now(timezone.utc)
time_min = now.isoformat().replace("+00:00", "Z")
time_max = (now + timedelta(days=7)).isoformat().replace("+00:00", "Z")

events = service.list_events(
    user_wa_id=user_wa_id,
    calendar_id="primary",  # Use 'primary' for user's main calendar
    time_min=time_min,
    time_max=time_max,
    max_results=50  # Optional, default is 250
)

for event in events:
    title = event.get('summary', 'Untitled Event')
    start = event.get('start', {}).get('dateTime', 'N/A')

    print(f"Event: {title}")
    print(f"  Start: {start}")
    print()
```

**Search events by keyword:**
```python
# Find all events with "meeting" in title or description
events = service.list_events(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    time_min=time_min,
    time_max=time_max,
    q="meeting"  # Search query
)
```

### Get Specific Event

Retrieve details of a single event:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

event = service.get_event(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    event_id="abc123def456"
)

print(f"Title: {event.get('summary')}")
print(f"Start: {event.get('start', {}).get('dateTime')}")
print(f"End: {event.get('end', {}).get('dateTime')}")
print(f"Description: {event.get('description', 'No description')}")
```

### Create Event

Create a new calendar event:

```python
from datetime import datetime, timedelta
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Create event starting tomorrow at 2 PM, lasting 1 hour
start_time = datetime.now() + timedelta(days=1, hours=14)
end_time = start_time + timedelta(hours=1)

event_data = {
    "summary": "Team Meeting",
    "description": "Discuss Q1 goals and project roadmap",
    "start": {
        "dateTime": start_time.isoformat(),
        "timeZone": "America/New_York"
    },
    "end": {
        "dateTime": end_time.isoformat(),
        "timeZone": "America/New_York"
    },
    "attendees": [
        {"email": "colleague@example.com"},
        {"email": "manager@example.com"}
    ]
}

# Create event with Google Meet link
created_event = service.create_event(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    event=event_data,
    with_meet=True,  # Automatically create Google Meet link
    send_updates="all"  # Send email invitations to attendees
)

print(f"Event created: {created_event.get('htmlLink')}")

# Check if Google Meet was created
conference_data = created_event.get('conferenceData')
if conference_data:
    for entry in conference_data.get('entryPoints', []):
        if entry.get('entryPointType') == 'video':
            print(f"Google Meet link: {entry.get('uri')}")
```

**Event data structure:**
```python
{
    "summary": "Event Title",  # Required
    "description": "Event description",  # Optional
    "location": "123 Main St, New York, NY",  # Optional
    "start": {
        "dateTime": "2024-01-15T14:00:00-05:00",  # ISO 8601 format
        "timeZone": "America/New_York"
    },
    "end": {
        "dateTime": "2024-01-15T15:00:00-05:00",
        "timeZone": "America/New_York"
    },
    "attendees": [  # Optional
        {"email": "user1@example.com"},
        {"email": "user2@example.com"}
    ],
    "reminders": {  # Optional
        "useDefault": False,
        "overrides": [
            {"method": "email", "minutes": 24 * 60},  # 1 day before
            {"method": "popup", "minutes": 30}  # 30 min before
        ]
    }
}
```

**Send notification options:**
- `"none"` (default): No notifications sent
- `"all"`: Notify all attendees
- `"externalOnly"`: Only notify non-Google Calendar guests

### Create All-Day Event

For all-day events, use `date` instead of `dateTime`:

```python
from datetime import date
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

event_data = {
    "summary": "Company Holiday",
    "start": {
        "date": "2024-12-25"  # Use 'date' for all-day events
    },
    "end": {
        "date": "2024-12-26"  # End date is exclusive
    }
}

service.create_event(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    event=event_data,
    with_meet=False  # No Google Meet for all-day events
)
```

### Update Event

Modify an existing event:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# First, get the event to modify
event = service.get_event(user_wa_id, "primary", "abc123def456")

# Update fields
event['summary'] = "Updated Meeting Title"
event['description'] = "New description with updated agenda"

# Save changes
updated_event = service.update_event(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    event_id="abc123def456",
    event=event,
    send_updates="all"  # Notify attendees of changes
)

print(f"Event updated: {updated_event.get('updated')}")
```

### Delete Event

Remove an event from the calendar:

```python
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

service.delete_event(
    user_wa_id=user_wa_id,
    calendar_id="primary",
    event_id="abc123def456",
    send_updates="all"  # Notify attendees of cancellation
)

print("Event deleted successfully")
```

---

## Availability & Scheduling

### Check Free/Busy Status

Query raw free/busy information across multiple calendars:

```python
from datetime import datetime, timedelta, timezone
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Check availability for next 3 days
now = datetime.now(timezone.utc)
time_min = now.isoformat().replace("+00:00", "Z")
time_max = (now + timedelta(days=3)).isoformat().replace("+00:00", "Z")

freebusy_data = service.get_freebusy(
    user_wa_id=user_wa_id,
    calendar_ids=["primary", "work@example.com"],
    time_min=time_min,
    time_max=time_max,
    time_zone="America/New_York"
)

# Parse busy periods
for cal_id, cal_data in freebusy_data.get('calendars', {}).items():
    print(f"Calendar: {cal_id}")

    for busy_period in cal_data.get('busy', []):
        start = busy_period['start']
        end = busy_period['end']
        print(f"  Busy: {start} to {end}")
```

### Find Available Time Slots

Find free time slots that meet specific criteria:

```python
from datetime import date, timedelta
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Find 30-minute slots available tomorrow
tomorrow = date.today() + timedelta(days=1)

free_slots = service.find_free_slots(
    user_wa_id=user_wa_id,
    target_date=tomorrow,
    duration_minutes=30,
    work_hours=(9, 17),  # 9 AM to 5 PM
    calendar_ids=["primary"],
    time_zone="America/New_York",
    exclude_weekends=True  # Skip Saturdays and Sundays
)

print(f"Found {len(free_slots)} available slots:")

for slot in free_slots:
    start = slot['start'].strftime('%I:%M %p')
    end = slot['end'].strftime('%I:%M %p')
    duration = slot['duration_minutes']

    print(f"  {start} - {end} ({duration} minutes)")
```

**Output example:**
```
Found 5 available slots:
  09:00 AM - 10:30 AM (90 minutes)
  10:30 AM - 12:00 PM (90 minutes)
  01:00 PM - 02:00 PM (60 minutes)
  03:00 PM - 04:30 PM (90 minutes)
  04:30 PM - 05:00 PM (30 minutes)
```

### Custom Business Hours

Configure different working hours:

```python
from datetime import date
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

# Early morning availability (6 AM - 2 PM)
early_slots = service.find_free_slots(
    user_wa_id=user_wa_id,
    target_date=date.today(),
    duration_minutes=60,
    work_hours=(6, 14),  # 6 AM to 2 PM
    exclude_weekends=True
)

# Extended hours (8 AM - 8 PM)
extended_slots = service.find_free_slots(
    user_wa_id=user_wa_id,
    target_date=date.today(),
    duration_minutes=30,
    work_hours=(8, 20),  # 8 AM to 8 PM
    exclude_weekends=False  # Include weekends
)
```

### Weekend Handling

Control weekend availability:

```python
from datetime import date
from app.services.google_calendar import GoogleCalendarService

service = GoogleCalendarService()
user_wa_id = "1234567890"

saturday = date(2024, 1, 13)  # A Saturday

# Exclude weekends (default behavior)
slots_no_weekends = service.find_free_slots(
    user_wa_id=user_wa_id,
    target_date=saturday,
    duration_minutes=30,
    exclude_weekends=True
)
print(f"With exclude_weekends=True: {len(slots_no_weekends)} slots")  # Returns 0

# Include weekends
slots_with_weekends = service.find_free_slots(
    user_wa_id=user_wa_id,
    target_date=saturday,
    duration_minutes=30,
    exclude_weekends=False
)
print(f"With exclude_weekends=False: {len(slots_with_weekends)} slots")  # Returns available slots
```

---

## Error Handling

### Exception Types

The service raises specific exceptions for different error scenarios:

```python
from app.services.google_calendar import GoogleCalendarService
from app.services.google_calendar.auth.calendar_authenticator import AuthenticationError
from app.services.google_calendar.api.calendar_api_client import ApiError

service = GoogleCalendarService()
user_wa_id = "1234567890"

try:
    events = service.list_events(
        user_wa_id=user_wa_id,
        calendar_id="primary",
        time_min="2024-01-01T00:00:00Z",
        time_max="2024-01-31T23:59:59Z"
    )

except AuthenticationError as e:
    # User not authenticated or credentials expired
    print(f"Please authenticate first: {e}")
    # Redirect user to OAuth flow

except ApiError as e:
    # Google API call failed
    print(f"Calendar API error: {e}")
    # Log error and show user-friendly message

except FileNotFoundError as e:
    # Credentials file not found
    print(f"Credentials not found: {e}")
    # Redirect user to OAuth flow

except ValueError as e:
    # Invalid parameters (e.g., invalid date format)
    print(f"Invalid input: {e}")
    # Show validation error to user

except Exception as e:
    # Unexpected error
    print(f"Unexpected error: {e}")
    # Log for debugging
```

### Authentication Errors

Handle authentication-specific errors:

```python
from app.services.google_calendar import GoogleCalendarService
from app.services.google_calendar.auth.calendar_authenticator import AuthenticationError

service = GoogleCalendarService()
user_wa_id = "1234567890"

def safe_calendar_operation(user_wa_id: str):
    """Safely execute calendar operation with auth check."""

    # Always check authentication first
    if not service.is_authenticated(user_wa_id):
        return {
            "error": "not_authenticated",
            "message": "Please connect your Google Calendar first",
            "action": "redirect_to_oauth"
        }

    try:
        calendars = service.list_calendars(user_wa_id)
        return {"success": True, "calendars": calendars}

    except AuthenticationError as e:
        # Credentials expired or invalid
        return {
            "error": "auth_expired",
            "message": "Please reconnect your Google Calendar",
            "action": "redirect_to_oauth"
        }
```

### API Errors

Handle Google Calendar API errors:

```python
from app.services.google_calendar import GoogleCalendarService
from app.services.google_calendar.api.calendar_api_client import ApiError

service = GoogleCalendarService()

def create_event_safely(user_wa_id: str, event_data: dict):
    """Create event with comprehensive error handling."""

    try:
        event = service.create_event(
            user_wa_id=user_wa_id,
            calendar_id="primary",
            event=event_data,
            with_meet=True
        )
        return {"success": True, "event_id": event['id']}

    except ApiError as e:
        error_message = str(e)

        if "404" in error_message:
            return {"error": "calendar_not_found"}

        elif "403" in error_message:
            return {"error": "permission_denied"}

        elif "400" in error_message:
            return {"error": "invalid_event_data"}

        else:
            return {"error": "api_error", "details": error_message}
```

---

## Complete Examples

### WhatsApp Bot Integration

```python
from wappa import WappaEventHandler
from wappa.webhooks import IncomingMessageWebhook
from app.services.google_calendar import GoogleCalendarService
from datetime import datetime, timedelta, timezone, date

class CalendarEventHandler(WappaEventHandler):
    """WhatsApp bot handler for Google Calendar operations."""

    def __init__(self):
        super().__init__()
        self.calendar_service = GoogleCalendarService()

    async def process_message(self, webhook: IncomingMessageWebhook):
        """Process incoming WhatsApp messages."""
        user_id = webhook.user.user_id
        message_text = webhook.message.text.lower()

        # Connect calendar command
        if message_text == "connect calendar":
            await self.handle_connect_calendar(user_id)

        # List events command
        elif message_text == "my events":
            await self.handle_list_events(user_id)

        # Check availability command
        elif message_text == "check availability":
            await self.handle_check_availability(user_id)

    async def handle_connect_calendar(self, user_id: str):
        """Initiate OAuth flow."""

        if self.calendar_service.is_authenticated(user_id):
            await self.messenger.send_text(
                "You're already connected to Google Calendar! ",
                user_id
            )
            return

        state = self.calendar_service.issue_state(user_id)
        redirect_uri = "https://your-bot.com/oauth/callback"

        auth_url = self.calendar_service.get_authorization_url(
            user_wa_id=user_id,
            redirect_uri=redirect_uri,
            state=state
        )

        await self.messenger.send_text(
            f"Click here to connect your Google Calendar:\n{auth_url}",
            user_id
        )

    async def handle_list_events(self, user_id: str):
        """List upcoming events."""

        if not self.calendar_service.is_authenticated(user_id):
            await self.messenger.send_text(
                "Please connect your calendar first. Send 'connect calendar'",
                user_id
            )
            return

        try:
            now = datetime.now(timezone.utc)
            time_min = now.isoformat().replace("+00:00", "Z")
            time_max = (now + timedelta(days=7)).isoformat().replace("+00:00", "Z")

            events = self.calendar_service.list_events(
                user_wa_id=user_id,
                calendar_id="primary",
                time_min=time_min,
                time_max=time_max,
                max_results=10
            )

            if not events:
                await self.messenger.send_text(
                    "No upcoming events in the next 7 days =Å",
                    user_id
                )
                return

            response = f"Your upcoming events ({len(events)}):\n\n"

            for event in events:
                title = event.get('summary', 'Untitled')
                start = event.get('start', {}).get('dateTime', 'N/A')

                if start != 'N/A':
                    dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                    formatted_time = dt.strftime('%b %d at %I:%M %p')
                    response += f"=Ì {title}\n   {formatted_time}\n\n"

            await self.messenger.send_text(response, user_id)

        except Exception as e:
            await self.messenger.send_text(
                f"Failed to retrieve events: {e}",
                user_id
            )
```

---

## API Reference Summary

### OAuth Operations

| Method | Description |
|--------|-------------|
| `issue_state(user_wa_id)` | Generate CSRF protection token |
| `get_authorization_url(user_wa_id, redirect_uri, state)` | Create OAuth URL |
| `handle_oauth_callback(user_wa_id, code, state, redirect_uri)` | Exchange code for tokens |
| `is_authenticated(user_wa_id)` | Check auth status |
| `get_auth_status(user_wa_id)` | Get detailed auth info |
| `revoke_credentials(user_wa_id)` | Disconnect calendar |

### Calendar Operations

| Method | Description |
|--------|-------------|
| `list_calendars(user_wa_id)` | Get all calendars |
| `list_events(user_wa_id, calendar_id, time_min, time_max, q, max_results)` | List events |
| `get_event(user_wa_id, calendar_id, event_id)` | Get single event |
| `create_event(user_wa_id, calendar_id, event, with_meet, send_updates)` | Create event |
| `update_event(user_wa_id, calendar_id, event_id, event, send_updates)` | Update event |
| `delete_event(user_wa_id, calendar_id, event_id, send_updates)` | Delete event |

### Availability Operations

| Method | Description |
|--------|-------------|
| `get_freebusy(user_wa_id, calendar_ids, time_min, time_max, time_zone)` | Get busy periods |
| `find_free_slots(user_wa_id, target_date, duration_minutes, work_hours, calendar_ids, time_zone, exclude_weekends)` | Find free slots |

---

## Support & Resources

- **Google Calendar API Docs**: https://developers.google.com/calendar/api/v3/reference
- **OAuth 2.0 Guide**: https://developers.google.com/identity/protocols/oauth2
- **Test Script**: `app/services/test_google_calendar.py`
- **Architecture**: `.docs/plans/google-calendar/README.md`
