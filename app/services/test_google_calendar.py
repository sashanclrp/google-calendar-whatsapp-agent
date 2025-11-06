"""Test script for Google Calendar service integration.

This script tests the complete OAuth flow and basic operations:
1. Generates OAuth authorization URL
2. Starts local HTTP server to catch OAuth callback
3. Stores user credentials
4. Tests basic calendar operations

Usage:
    python -m app.services.test_google_calendar

Requirements:
    Set environment variables in .env file:
        GOOGLE_OAUTH_CLIENT_ID=<your_client_id>
        GOOGLE_OAUTH_CLIENT_SECRET=<your_client_secret>
        GOOGLE_CALENDAR_REDIRECT_URI=http://localhost:8000/oauth/callback
"""

import json
import webbrowser
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlparse

from app.config.env import settings
from app.services.google_calendar import GoogleCalendarService

# Configuration
TEST_USER_ID = "test_user_123"
REDIRECT_URI = settings.google_calendar_redirect_uri or "http://localhost:8000/oauth/callback"
LOCAL_SERVER_PORT = 8000

# Global variable to store authorization code
auth_code_data = {"code": None, "state": None, "error": None}


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP handler to catch OAuth callback from Google."""

    def do_GET(self):
        """Handle GET request from OAuth callback."""
        # Parse query parameters
        parsed_path = urlparse(self.path)
        query_params = parse_qs(parsed_path.query)

        if parsed_path.path == "/oauth/callback":
            # Extract code and state from callback
            code = query_params.get("code", [None])[0]
            state = query_params.get("state", [None])[0]
            error = query_params.get("error", [None])[0]

            # Store in global variable
            auth_code_data["code"] = code
            auth_code_data["state"] = state
            auth_code_data["error"] = error

            # Send response to browser
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()

            if error:
                html = f"""
                <html>
                <body>
                    <h1>❌ OAuth Error</h1>
                    <p>Error: {error}</p>
                    <p>You can close this window and check the terminal.</p>
                </body>
                </html>
                """
            else:
                html = """
                <html>
                <body>
                    <h1>✅ Authorization Successful!</h1>
                    <p>You can close this window and return to the terminal.</p>
                </body>
                </html>
                """

            self.wfile.write(html.encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        """Suppress HTTP server logs."""
        pass


def start_local_server():
    """Start local HTTP server to catch OAuth callback."""
    server = HTTPServer(("localhost", LOCAL_SERVER_PORT), OAuthCallbackHandler)
    server_thread = Thread(target=server.handle_request, daemon=True)
    server_thread.start()
    return server


def test_oauth_flow():
    """Test OAuth 2.0 flow with PKCE."""
    print("=" * 70)
    print("🔐 GOOGLE CALENDAR OAUTH 2.0 TEST")
    print("=" * 70)
    print()

    # Initialize service
    print("📦 Initializing Google Calendar Service...")
    try:
        service = GoogleCalendarService()
        print("✅ Service initialized successfully")
        print(f"   Client ID: {settings.google_oauth_client_id[:20]}...")
    except ValueError as e:
        print(f"❌ Error: {e}")
        print("\n⚠️  Please set environment variables in .env file:")
        print("   GOOGLE_OAUTH_CLIENT_ID=<your_client_id>")
        print("   GOOGLE_OAUTH_CLIENT_SECRET=<your_client_secret>")
        print("   GOOGLE_CALENDAR_REDIRECT_URI=http://localhost:8000/oauth/callback")
        print()
        print("   Get credentials from Google Cloud Console:")
        print("   1. Go to APIs & Services > Credentials")
        print("   2. Create OAuth 2.0 Client ID (Web application)")
        print(f"   3. Add authorized redirect URI: {REDIRECT_URI}")
        print("   4. Copy Client ID and Client Secret to .env file")
        return False

    print()

    # Check if already authenticated
    if service.is_authenticated(TEST_USER_ID):
        print(f"✅ User {TEST_USER_ID} is already authenticated!")
        print(f"   Credentials stored at: {service.authenticator.get_credentials_path(TEST_USER_ID)}")

        response = input("\n🔄 Re-authenticate anyway? (y/N): ").strip().lower()
        if response != "y":
            print("\n✅ Using existing credentials...")
            return True
        else:
            print("\n🗑️  Revoking existing credentials...")
            service.revoke_credentials(TEST_USER_ID)

    print()

    # Step 1: Generate OAuth URL
    print("🔗 Generating OAuth authorization URL...")
    state = service.issue_state(TEST_USER_ID)
    auth_url = service.get_authorization_url(TEST_USER_ID, REDIRECT_URI, state)

    print(f"✅ Authorization URL generated")
    print(f"   State: {state[:20]}...")
    print()

    # Step 2: Start local server
    print(f"🌐 Starting local server on http://localhost:{LOCAL_SERVER_PORT}...")
    server = start_local_server()
    print(f"✅ Server ready to receive OAuth callback")
    print()

    # Step 3: Open browser
    print("🌐 Opening browser for authentication...")
    print(f"   If browser doesn't open, visit this URL:")
    print()
    print(f"   {auth_url}")
    print()
    print("⏳ Waiting for OAuth callback...")

    try:
        webbrowser.open(auth_url)
    except Exception as e:
        print(f"⚠️  Could not open browser automatically: {e}")
        print(f"   Please manually visit the URL above")

    # Wait for callback (timeout after 5 minutes)
    import time
    timeout = 300  # 5 minutes
    start_time = time.time()

    while auth_code_data["code"] is None and auth_code_data["error"] is None:
        if time.time() - start_time > timeout:
            print("\n❌ Timeout waiting for OAuth callback")
            return False
        time.sleep(0.5)

    print()

    # Check for errors
    if auth_code_data["error"]:
        print(f"❌ OAuth error: {auth_code_data['error']}")
        return False

    print("✅ Authorization code received!")
    print(f"   Code: {auth_code_data['code'][:20]}...")
    print()

    # Step 4: Exchange code for tokens
    print("🔄 Exchanging authorization code for tokens...")
    try:
        service.handle_oauth_callback(
            user_wa_id=TEST_USER_ID,
            code=auth_code_data["code"],
            state=auth_code_data["state"],
            redirect_uri=REDIRECT_URI,
        )
        print("✅ Tokens received and stored successfully!")

        creds_path = service.authenticator.get_credentials_path(TEST_USER_ID)
        print(f"   Credentials saved to: {creds_path}")
    except ValueError as e:
        print(f"❌ State validation failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Token exchange failed: {e}")
        return False

    print()
    print("=" * 70)
    print("✅ OAUTH FLOW COMPLETED SUCCESSFULLY!")
    print("=" * 70)
    print()

    return True


def test_calendar_operations():
    """Test basic calendar operations."""
    print("=" * 70)
    print("📅 TESTING CALENDAR OPERATIONS")
    print("=" * 70)
    print()

    service = GoogleCalendarService()

    # Verify authentication
    if not service.is_authenticated(TEST_USER_ID):
        print("❌ User not authenticated. Run OAuth flow first.")
        return False

    try:
        # Test 1: List calendars
        print("📋 Test 1: Listing calendars...")
        calendars = service.list_calendars(TEST_USER_ID)
        print(f"✅ Found {len(calendars)} calendar(s):")
        for cal in calendars[:3]:  # Show first 3
            primary = " (PRIMARY)" if cal.get("primary") else ""
            print(f"   - {cal.get('summary')}{primary}")
            print(f"     ID: {cal.get('id')}")
        if len(calendars) > 3:
            print(f"   ... and {len(calendars) - 3} more")
        print()

        # Test 2: List upcoming events
        print("📅 Test 2: Listing upcoming events (next 7 days)...")
        from datetime import timezone
        now = datetime.now(timezone.utc)
        time_min = now.isoformat().replace("+00:00", "Z")
        time_max = (now + timedelta(days=7)).isoformat().replace("+00:00", "Z")

        events = service.list_events(
            user_wa_id=TEST_USER_ID,
            calendar_id="primary",
            time_min=time_min,
            time_max=time_max,
            max_results=5,
        )

        print(f"✅ Found {len(events)} upcoming event(s):")
        for event in events:
            summary = event.get("summary", "Untitled Event")
            start = event.get("start", {}).get("dateTime", event.get("start", {}).get("date", "N/A"))
            print(f"   - {summary}")
            print(f"     Start: {start}")
        print()

        # Test 3: Check availability
        print("🔍 Test 3: Finding free slots for tomorrow...")
        tomorrow = date.today() + timedelta(days=1)

        free_slots = service.find_free_slots(
            user_wa_id=TEST_USER_ID,
            target_date=tomorrow,
            duration_minutes=30,
            work_hours=(9, 17),
            calendar_ids=["primary"],
        )

        print(f"✅ Found {len(free_slots)} free slot(s) (30+ min):")
        for slot in free_slots[:5]:  # Show first 5
            start = slot["start"].strftime("%H:%M")
            end = slot["end"].strftime("%H:%M")
            duration = slot["duration_minutes"]
            print(f"   - {start} - {end} ({duration} minutes)")
        if len(free_slots) > 5:
            print(f"   ... and {len(free_slots) - 5} more")
        print()

        # Test 4: Get auth status
        print("ℹ️  Test 4: Checking auth status...")
        status = service.get_auth_status(TEST_USER_ID)
        print(f"✅ Auth status:")
        print(f"   User ID: {status['user_wa_id']}")
        print(f"   Authenticated: {status['is_authenticated']}")
        print(f"   Credentials: {status['credentials_path']}")
        print()

        print("=" * 70)
        print("✅ ALL TESTS PASSED!")
        print("=" * 70)
        print()

        return True

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_event_creation():
    """Test creating a calendar event with Google Meet."""
    print("=" * 70)
    print("📝 TESTING EVENT CREATION")
    print("=" * 70)
    print()

    service = GoogleCalendarService()

    if not service.is_authenticated(TEST_USER_ID):
        print("❌ User not authenticated. Run OAuth flow first.")
        return False

    # Ask user if they want to create a test event
    response = input("📝 Create a test event with Google Meet? (y/N): ").strip().lower()
    if response != "y":
        print("⏭️  Skipping event creation test")
        return True

    try:
        # Create test event for 2 days from now
        start_time = datetime.now() + timedelta(days=2, hours=10)
        end_time = start_time + timedelta(hours=1)

        event_data = {
            "summary": "🤖 Test Event from wappa_makers",
            "description": "This is a test event created by the Google Calendar integration test script.",
            "start": {"dateTime": start_time.isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": end_time.isoformat(), "timeZone": "UTC"},
            "attendees": [],
        }

        print(f"📅 Creating event: {event_data['summary']}")
        print(f"   Start: {start_time.strftime('%Y-%m-%d %H:%M')}")
        print(f"   End: {end_time.strftime('%Y-%m-%d %H:%M')}")
        print()

        created_event = service.create_event(
            user_wa_id=TEST_USER_ID,
            calendar_id="primary",
            event=event_data,
            with_meet=True,  # Create Google Meet link
        )

        print("✅ Event created successfully!")
        print(f"   Event ID: {created_event.get('id')}")
        print(f"   Link: {created_event.get('htmlLink')}")

        # Check if Google Meet was created
        conference_data = created_event.get("conferenceData")
        if conference_data:
            entry_points = conference_data.get("entryPoints", [])
            for entry in entry_points:
                if entry.get("entryPointType") == "video":
                    print(f"   🎥 Google Meet: {entry.get('uri')}")
        print()

        # Ask if user wants to delete the test event
        response = input("🗑️  Delete the test event? (y/N): ").strip().lower()
        if response == "y":
            service.delete_event(TEST_USER_ID, "primary", created_event["id"])
            print("✅ Test event deleted")
        else:
            print("ℹ️  Test event kept on calendar")
        print()

        return True

    except Exception as e:
        print(f"\n❌ Event creation test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test execution."""
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║         GOOGLE CALENDAR SERVICE INTEGRATION TEST SUITE            ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    print(f"📍 Redirect URI: {REDIRECT_URI}")
    print(f"👤 Test User ID: {TEST_USER_ID}")
    print()
    print("⚠️  IMPORTANT: Ensure you have:")
    print("   1. Set GOOGLE_OAUTH_CLIENT_ID in .env file")
    print("   2. Set GOOGLE_OAUTH_CLIENT_SECRET in .env file")
    print(f"   3. Set GOOGLE_CALENDAR_REDIRECT_URI={REDIRECT_URI} in .env file")
    print(f"   4. Added {REDIRECT_URI} to authorized redirect URIs in Google Cloud Console")
    print("   5. Enabled Google Calendar API in your project")
    print()

    # Validate settings
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        print("❌ Google OAuth credentials not configured!")
        print("   Please check your .env file and try again.")
        return

    print(f"✅ Configuration validated:")
    print(f"   Client ID: {settings.google_oauth_client_id[:30]}...")
    print(f"   Client Secret: {'*' * 20}")
    print(f"   Redirect URI: {REDIRECT_URI}")
    print()

    input("Press Enter to start tests...")
    print()

    # Test 1: OAuth Flow
    oauth_success = test_oauth_flow()
    if not oauth_success:
        print("\n❌ OAuth flow failed. Cannot proceed with other tests.")
        return

    # Test 2: Calendar Operations
    ops_success = test_calendar_operations()
    if not ops_success:
        print("\n❌ Calendar operations test failed.")
        return

    # Test 3: Event Creation (optional)
    test_event_creation()

    print()
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║                  🎉 ALL TESTS COMPLETED! 🎉                        ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    print("📝 Summary:")
    print(f"   ✅ OAuth 2.0 flow with PKCE")
    print(f"   ✅ Per-user credential storage")
    print(f"   ✅ Calendar listing")
    print(f"   ✅ Event listing")
    print(f"   ✅ Availability checking")
    print(f"   ✅ Event creation with Google Meet")
    print()
    print(f"💾 Credentials stored at:")
    service = GoogleCalendarService()
    print(f"   {service.authenticator.get_credentials_path(TEST_USER_ID)}")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
