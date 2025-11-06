from wappa import WappaEventHandler
from wappa.webhooks import IncomingMessageWebhook
from typing import Dict, Any
from datetime import date, datetime, timedelta
from app.config.env import settings
from app.services.google_calendar import GoogleCalendarService


class MasterEventHandler(WappaEventHandler):
    """Master event handler for WhatsApp webhook processing.

    Handles all incoming WhatsApp messages and coordinates responses,
    including Google Calendar OAuth integration.
    """

    def __init__(self):
        """Initialize the event handler."""
        super().__init__()
        self.calendar_service = GoogleCalendarService()

    async def process_message(self, webhook: IncomingMessageWebhook):
        """Process incoming WhatsApp messages.

        Args:
            webhook: Incoming message webhook from WhatsApp
        """
        # Mark message as read
        await self.messenger.mark_as_read(webhook.message.message_id, webhook.user.user_id)

        # Get message text and user ID
        message_text = webhook.get_message_text().lower().strip()
        user_id = webhook.user.user_id

        # Handle Google Calendar connection command
        if message_text == "connect calendar":
            await self.handle_connect_calendar(user_id)
            return

        # Handle calendar status check
        if message_text == "calendar status":
            await self.handle_calendar_status(user_id)
            return

        # Handle calendar disconnect
        if message_text == "disconnect calendar":
            await self.handle_disconnect_calendar(user_id)
            return

        if message_text == "next events":
            await self.handle_next_events(user_id)
            return

        # Default response
        await self.messenger.send_text("Wappa App ready", user_id)



    async def handle_next_events(self, user_id: str):
        """Handle 'next events' command from WhatsApp.

        Retrieves and displays the next 5 upcoming events.

        Args:
            user_id: WhatsApp user ID
        """
        # Check if authenticated
        if not self.calendar_service.is_authenticated(user_id):
            await self.messenger.send_text(
                "❌ Your calendar is not connected.\n\n"
                "Send 'connect calendar' to link your Google Calendar.",
                user_id
            )
            return

        try:
            # Get events for next 7 days
            from datetime import timezone
            now = datetime.now(timezone.utc)
            time_min = now.isoformat().replace("+00:00", "Z")
            time_max = (now + timedelta(days=7)).isoformat().replace("+00:00", "Z")

            events = self.calendar_service.list_events(
                user_wa_id=user_id,
                calendar_id="primary",
                time_min=time_min,
                time_max=time_max,
                max_results=5,
            )

            # Check if no events
            if not events:
                await self.messenger.send_text(
                    "📅 *Your Upcoming Events*\n\n"
                    "No events found in the next 7 days.\n\n"
                    "Your calendar is clear! 🎉",
                    user_id
                )
                return

            # Format events into message
            message = f"📅 *Your Next {len(events)} Event{'s' if len(events) > 1 else ''}*\n\n"

            for i, event in enumerate(events, 1):
                summary = event.get("summary", "Untitled Event")
                start_data = event.get("start", {})

                # Handle both dateTime and date (all-day events)
                start_str = start_data.get("dateTime") or start_data.get("date")

                if start_str:
                    try:
                        # Parse the datetime
                        if "T" in start_str:
                            # DateTime format (2024-01-15T14:00:00Z)
                            dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                            formatted_time = dt.strftime("%a, %b %d at %I:%M %p")
                        else:
                            # Date only format (2024-01-15)
                            dt = datetime.strptime(start_str, "%Y-%m-%d")
                            formatted_time = dt.strftime("%a, %b %d (All day)")
                    except:
                        formatted_time = start_str
                else:
                    formatted_time = "No time specified"

                # Add event to message
                message += f"{i}. *{summary}*\n"
                message += f"   📆 {formatted_time}\n"

                # Add location if available
                location = event.get("location")
                if location:
                    message += f"   📍 {location}\n"

                # Add Google Meet link if available
                conference_data = event.get("conferenceData")
                if conference_data:
                    for entry_point in conference_data.get("entryPoints", []):
                        if entry_point.get("entryPointType") == "video":
                            meet_link = entry_point.get("uri")
                            if meet_link:
                                message += f"   🎥 {meet_link}\n"

                message += "\n"

            # Send the formatted message
            await self.messenger.send_text(message.strip(), user_id)

        except Exception as e:
            await self.messenger.send_text(
                f"❌ Failed to retrieve events:\n{str(e)}\n\n"
                "Please try again or contact support.",
                user_id
            )


    async def handle_connect_calendar(self, user_id: str):
        """Handle 'connect calendar' command from WhatsApp.

        Generates OAuth URL and sends it to the user.

        Args:
            user_id: WhatsApp user ID
        """
        # Check if already connected
        if self.calendar_service.is_authenticated(user_id):
            await self.messenger.send_text(
                "✅ Your Google Calendar is already connected!\n\n"
                "Send 'calendar status' to check your connection.\n"
                "Send 'disconnect calendar' to unlink your calendar.",
                user_id
            )
            return

        try:
            # Get redirect URI from settings
            redirect_uri = settings.google_calendar_redirect_uri

            if not redirect_uri:
                await self.messenger.send_text(
                    "❌ Calendar integration is not configured.\n\n"
                    "Please contact the administrator.",
                    user_id
                )
                return

            # Generate state parameter (includes user_id and random token)
            import json
            import base64
            from app.services.google_calendar.auth.calendar_authenticator import CalendarAuthenticator

            # Generate random nonce for CSRF protection
            nonce = CalendarAuthenticator.generate_state()

            # Encode user_wa_id in state parameter
            state_data = {
                "user_wa_id": user_id,
                "nonce": nonce
            }
            state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()

            # Generate OAuth authorization URL
            auth_url = self.calendar_service.get_authorization_url(
                user_wa_id=user_id,
                redirect_uri=redirect_uri,
                state=state
            )

            # Override the stored state with just the nonce for validation
            # (get_authorization_url stores the full encoded state, but we validate with nonce)
            self.calendar_service.authenticator._state_nonces[user_id] = nonce

            # Send OAuth URL to user
            message = f"""
            📅 *Connect Your Google Calendar*
            Click the link below to authorize access to your Google Calendar:\n\n
            🔒 This is a secure connection. You'll be redirected to Google to grant permissions.\n\n
            After authorization, you'll receive a confirmation message here.
            """

            await self.messenger.send_cta_message("Google Auth", auth_url, user_id, message.strip())
            
        except Exception as e:
            await self.messenger.send_text(
                f"❌ Failed to generate authorization link:\n{str(e)}\n\n"
                "Please try again or contact support.",
                user_id
            )

    async def handle_calendar_status(self, user_id: str):
        """Handle 'calendar status' command from WhatsApp.

        Checks and reports the user's calendar connection status.

        Args:
            user_id: WhatsApp user ID
        """
        try:
            status = self.calendar_service.get_auth_status(user_id)

            if status["is_authenticated"]:
                message = (
                    "✅ *Calendar Connected*\n\n"
                    "Your Google Calendar is connected and active.\n\n"
                    f"📁 Credentials stored securely\n\n"
                    "Commands:\n"
                    "• 'disconnect calendar' - Unlink your calendar"
                )
            else:
                message = (
                    "❌ *Calendar Not Connected*\n\n"
                    "Your Google Calendar is not connected.\n\n"
                    "Send 'connect calendar' to link your account."
                )

            await self.messenger.send_text(message, user_id)

        except Exception as e:
            await self.messenger.send_text(
                f"❌ Failed to check status:\n{str(e)}",
                user_id
            )

    async def handle_disconnect_calendar(self, user_id: str):
        """Handle 'disconnect calendar' command from WhatsApp.

        Revokes and deletes the user's calendar credentials.

        Args:
            user_id: WhatsApp user ID
        """
        try:
            # Check if connected first
            if not self.calendar_service.is_authenticated(user_id):
                await self.messenger.send_text(
                    "ℹ️ Your calendar is not connected.\n\n"
                    "Send 'connect calendar' to link your Google Calendar.",
                    user_id
                )
                return

            # Revoke credentials
            self.calendar_service.revoke_credentials(user_id)

            await self.messenger.send_text(
                "✅ *Calendar Disconnected*\n\n"
                "Your Google Calendar has been unlinked.\n"
                "All stored credentials have been deleted.\n\n"
                "Send 'connect calendar' if you want to reconnect.",
                user_id
            )

        except Exception as e:
            await self.messenger.send_text(
                f"❌ Failed to disconnect calendar:\n{str(e)}",
                user_id
            )

    async def oauth_success(self, user_wa_id: str, auth_status: Dict[str, Any]):
        """Callback triggered after successful OAuth authentication.

        This method is called by the OAuth callback route after the user
        successfully authorizes their Google Calendar.

        Args:
            user_wa_id: WhatsApp user ID
            auth_status: Authentication status dictionary from service
        """
        try:
            # Send success confirmation to WhatsApp
            message = (
                "✅ *Calendar Connected Successfully!*\n\n"
                "Your Google Calendar is now linked to this WhatsApp bot.\n\n"
                "You can now:\n"
                "• View your events\n"
                "• Create new events\n"
                "• Check your availability\n"
                "• Manage your schedule\n\n"
                "📱 Try these commands:\n"
                "• 'calendar status' - Check connection\n"
                "• 'disconnect calendar' - Unlink calendar"
            )

            await self.messenger.send_text(message, user_wa_id)

        except Exception as e:
            # Log error but don't fail the OAuth flow
            print(f"Warning: Failed to send OAuth success notification to {user_wa_id}: {e}")