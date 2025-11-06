"""Google Calendar OAuth routes for Wappa integration.

This module provides FastAPI routes for handling Google Calendar OAuth flow,
integrated with WhatsApp bot via MasterEventHandler callbacks.
"""

from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import HTMLResponse
from typing import Optional

from app.config.env import settings
from app.services.google_calendar import GoogleCalendarService
from app.services.google_calendar.auth.calendar_authenticator import AuthenticationError
from app.services.google_calendar.api.calendar_api_client import ApiError


def create_calendar_router(event_handler) -> APIRouter:
    """Create Google Calendar OAuth router with event handler integration.

    Args:
        event_handler: MasterEventHandler instance for WhatsApp notifications

    Returns:
        Configured FastAPI router
    """
    router = APIRouter()
    service = GoogleCalendarService()

    @router.get("/oauth/start")
    async def oauth_start(
        user_wa_id: str = Query(..., description="WhatsApp user ID"),
        redirect_uri: Optional[str] = Query(None, description="Custom redirect URI (optional)")
    ):
        """Generate OAuth authorization URL for user.

        This endpoint is typically called by the WhatsApp bot when a user
        requests to connect their Google Calendar.

        Args:
            user_wa_id: WhatsApp user ID for credential isolation
            redirect_uri: Optional custom redirect URI (defaults to env settings)

        Returns:
            JSON with authorization_url and state

        Example:
            GET /google-calendar/oauth/start?user_wa_id=1234567890
            Response: {"authorization_url": "https://accounts.google.com/...", "state": "..."}
        """
        # Check if already authenticated
        if service.is_authenticated(user_wa_id):
            return {
                "status": "already_authenticated",
                "message": "User already connected to Google Calendar",
                "is_authenticated": True
            }

        # Use redirect URI from settings or query parameter
        redirect = redirect_uri or settings.google_calendar_redirect_uri

        if not redirect:
            raise HTTPException(
                status_code=500,
                detail="GOOGLE_CALENDAR_REDIRECT_URI not configured in environment"
            )

        try:
            # Generate secure state parameter
            state = service.issue_state(user_wa_id)

            # Generate OAuth authorization URL
            auth_url = service.get_authorization_url(
                user_wa_id=user_wa_id,
                redirect_uri=redirect,
                state=state
            )

            return {
                "authorization_url": auth_url,
                "state": state,
                "redirect_uri": redirect,
                "message": "Send this URL to the user for authorization"
            }

        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate OAuth URL: {e}")

    @router.get("/oauth/callback")
    async def oauth_callback(
        code: str = Query(..., description="Authorization code from Google"),
        state: str = Query(..., description="State parameter with encoded user_wa_id"),
        redirect_uri: Optional[str] = Query(None, description="OAuth redirect URI")
    ):
        """Handle OAuth callback from Google.

        After user authorizes, Google redirects to this endpoint with the
        authorization code. This endpoint exchanges the code for tokens and
        stores credentials.

        Args:
            code: Authorization code from Google
            state: State parameter containing encoded user_wa_id and nonce
            redirect_uri: OAuth redirect URI (defaults to env settings)

        Returns:
            HTML success page and triggers WhatsApp notification

        Raises:
            HTTPException: On validation or token exchange failure
        """
        # Decode state parameter to extract user_wa_id
        import json
        import base64

        try:
            # Decode base64 encoded state
            state_json = base64.urlsafe_b64decode(state).decode()
            state_data = json.loads(state_json)
            user_wa_id = state_data.get("user_wa_id")
            nonce = state_data.get("nonce")

            if not user_wa_id:
                return HTMLResponse(
                    content=_error_page("Invalid state parameter: missing user_wa_id"),
                    status_code=400
                )

        except (ValueError, KeyError, json.JSONDecodeError) as e:
            return HTMLResponse(
                content=_error_page(f"Failed to decode state parameter: {e}"),
                status_code=400
            )

        # Use redirect URI from settings or query parameter
        redirect = redirect_uri or settings.google_calendar_redirect_uri

        if not redirect:
            return HTMLResponse(
                content=_error_page("Configuration error: Redirect URI not set"),
                status_code=500
            )

        try:
            # Exchange authorization code for tokens
            # Note: We pass the original nonce as the state for validation
            service.handle_oauth_callback(
                user_wa_id=user_wa_id,
                code=code,
                state=nonce,
                redirect_uri=redirect
            )

            # Get authentication status
            auth_status = service.get_auth_status(user_wa_id)

            # Trigger WhatsApp notification via event handler
            if hasattr(event_handler, 'oauth_success'):
                try:
                    await event_handler.oauth_success(user_wa_id, auth_status)
                except Exception as notification_error:
                    # Log but don't fail the OAuth flow
                    print(f"Warning: Failed to send WhatsApp notification: {notification_error}")

            # Return success HTML page
            return HTMLResponse(content=_success_page(user_wa_id))

        except ValueError as e:
            # State validation failed (possible CSRF attack)
            error_msg = f"Invalid state parameter: {e}"
            return HTMLResponse(
                content=_error_page(error_msg, "State validation failed"),
                status_code=401
            )

        except AuthenticationError as e:
            # Token exchange failed
            error_msg = f"Authentication failed: {e}"
            return HTMLResponse(
                content=_error_page(error_msg, "Token exchange failed"),
                status_code=400
            )

        except Exception as e:
            # Unexpected error
            error_msg = f"Unexpected error: {e}"
            return HTMLResponse(
                content=_error_page(error_msg, "Internal server error"),
                status_code=500
            )

    @router.get("/oauth/status")
    async def oauth_status(
        user_wa_id: str = Query(..., description="WhatsApp user ID")
    ):
        """Check authentication status for user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            JSON with authentication status and credentials path

        Example:
            GET /google-calendar/oauth/status?user_wa_id=1234567890
            Response: {
                "user_wa_id": "1234567890",
                "is_authenticated": true,
                "credentials_path": "users/google_calendar/1234567890/token.json"
            }
        """
        try:
            status = service.get_auth_status(user_wa_id)
            return status

        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.delete("/oauth/revoke")
    async def oauth_revoke(
        user_wa_id: str = Query(..., description="WhatsApp user ID")
    ):
        """Revoke and delete user credentials.

        This endpoint allows users to disconnect their Google Calendar.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            JSON confirmation message

        Raises:
            HTTPException: If credentials don't exist or revocation fails

        Example:
            DELETE /google-calendar/oauth/revoke?user_wa_id=1234567890
            Response: {"status": "success", "message": "Calendar access revoked"}
        """
        try:
            service.revoke_credentials(user_wa_id)

            return {
                "status": "success",
                "message": "Calendar access revoked successfully",
                "user_wa_id": user_wa_id
            }

        except FileNotFoundError:
            raise HTTPException(
                status_code=404,
                detail=f"No credentials found for user {user_wa_id}"
            )

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to revoke credentials: {e}"
            )

    return router


# =========================================================================
# HTML Response Templates
# =========================================================================

def _success_page(user_wa_id: str) -> str:
    """Generate HTML success page after OAuth completion.

    Args:
        user_wa_id: WhatsApp user ID

    Returns:
        HTML content
    """
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Calendar Connected</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }}
            .container {{
                background: white;
                padding: 3rem;
                border-radius: 1rem;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                text-align: center;
                max-width: 500px;
            }}
            .success-icon {{
                font-size: 4rem;
                margin-bottom: 1rem;
            }}
            h1 {{
                color: #2d3748;
                margin-bottom: 0.5rem;
                font-size: 2rem;
            }}
            p {{
                color: #718096;
                margin-bottom: 2rem;
                font-size: 1.1rem;
            }}
            .user-id {{
                background: #f7fafc;
                padding: 1rem;
                border-radius: 0.5rem;
                font-family: monospace;
                color: #4a5568;
                margin-bottom: 1.5rem;
            }}
            .close-button {{
                background: #667eea;
                color: white;
                border: none;
                padding: 0.75rem 2rem;
                border-radius: 0.5rem;
                font-size: 1rem;
                cursor: pointer;
                transition: background 0.3s;
            }}
            .close-button:hover {{
                background: #5a67d8;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="success-icon">✅</div>
            <h1>Calendar Connected!</h1>
            <p>Your Google Calendar has been successfully connected to the WhatsApp bot.</p>
            <div class="user-id">User ID: {user_wa_id}</div>
            <p style="color: #48bb78; font-weight: 600;">Check your WhatsApp for confirmation message</p>
            <button class="close-button" onclick="window.close()">Close This Window</button>
        </div>
        <script>
            // Auto-close after 3 seconds (optional)
            // setTimeout(() => window.close(), 3000);
        </script>
    </body>
    </html>
    """


def _error_page(error_message: str, error_type: str = "Error") -> str:
    """Generate HTML error page for OAuth failures.

    Args:
        error_message: Detailed error message
        error_type: Error type/title

    Returns:
        HTML content
    """
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Connection Failed</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            }}
            .container {{
                background: white;
                padding: 3rem;
                border-radius: 1rem;
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                text-align: center;
                max-width: 500px;
            }}
            .error-icon {{
                font-size: 4rem;
                margin-bottom: 1rem;
            }}
            h1 {{
                color: #2d3748;
                margin-bottom: 0.5rem;
                font-size: 2rem;
            }}
            .error-type {{
                color: #e53e3e;
                font-weight: 600;
                margin-bottom: 1rem;
            }}
            p {{
                color: #718096;
                margin-bottom: 2rem;
                font-size: 1rem;
            }}
            .error-details {{
                background: #fff5f5;
                border-left: 4px solid #fc8181;
                padding: 1rem;
                text-align: left;
                margin-bottom: 2rem;
                font-family: monospace;
                font-size: 0.9rem;
                color: #742a2a;
                overflow-wrap: break-word;
            }}
            .retry-button {{
                background: #f5576c;
                color: white;
                border: none;
                padding: 0.75rem 2rem;
                border-radius: 0.5rem;
                font-size: 1rem;
                cursor: pointer;
                transition: background 0.3s;
                text-decoration: none;
                display: inline-block;
            }}
            .retry-button:hover {{
                background: #e53e3e;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="error-icon">❌</div>
            <h1>Connection Failed</h1>
            <p class="error-type">{error_type}</p>
            <p>We couldn't connect your Google Calendar. Please try again.</p>
            <div class="error-details">{error_message}</div>
            <p style="font-size: 0.9rem; color: #a0aec0;">Contact support if this problem persists</p>
            <button class="retry-button" onclick="window.close()">Close Window</button>
        </div>
    </body>
    </html>
    """
