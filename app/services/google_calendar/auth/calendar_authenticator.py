"""Google Calendar OAuth 2.0 authenticator with PKCE support.

This module implements web-server OAuth flow for multi-user Calendar API access,
with per-user credential storage and PKCE security for WhatsApp integration.

CRITICAL DIFFERENCES FROM GMAIL SERVICE:
- Uses Flow (web-server) instead of InstalledAppFlow (desktop)
- Per-user credential storage in users/google_calendar/{user_wa_id}/
- PKCE flow with code_verifier and code_challenge
- State management for CSRF protection
- Support for OAuth redirect URIs (not local server)
- Uses settings from app.config.env instead of credentials.json
"""

import hashlib
import json
import os
import secrets
from pathlib import Path
from typing import Dict, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from app.config.env import settings
from app.services.google_calendar.interfaces.authenticator import CalendarAuthenticatorInterface


class AuthenticationError(Exception):
    """Raised when authentication operations fail."""

    pass


class CalendarAuthenticator(CalendarAuthenticatorInterface):
    """Google Calendar OAuth 2.0 authenticator with per-user credential management."""

    SCOPES = ["https://www.googleapis.com/auth/calendar"]

    # PKCE state storage (in-memory for now, consider Redis for production)
    _pkce_verifiers: Dict[str, str] = {}
    _state_nonces: Dict[str, str] = {}

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        users_base_dir: str = "users/google_calendar",
    ):
        """Initialize the Calendar authenticator.

        Args:
            client_id: OAuth2 client ID (defaults to settings.google_oauth_client_id)
            client_secret: OAuth2 client secret (defaults to settings.google_oauth_client_secret)
            users_base_dir: Base directory for per-user credential storage
        """
        # Use settings from config
        self.client_id = client_id or settings.google_oauth_client_id
        self.client_secret = client_secret or settings.google_oauth_client_secret
        self.users_base_dir = Path(users_base_dir)

        # Validate OAuth credentials are configured
        if not self.client_id or not self.client_secret:
            raise ValueError(
                "Google OAuth credentials not configured.\n"
                "Please set environment variables:\n"
                "  GOOGLE_OAUTH_CLIENT_ID\n"
                "  GOOGLE_OAUTH_CLIENT_SECRET\n"
                "Or create a .env file with these values."
            )

    def get_authorization_url(self, user_wa_id: str, redirect_uri: str, state: str) -> str:
        """Generate OAuth 2.0 authorization URL with PKCE.

        Args:
            user_wa_id: WhatsApp user ID
            redirect_uri: OAuth redirect URI
            state: CSRF protection state parameter

        Returns:
            Authorization URL for user to visit

        Raises:
            ValueError: If parameters are invalid
        """
        if not user_wa_id or not redirect_uri or not state:
            raise ValueError("user_wa_id, redirect_uri, and state are required")

        # Generate PKCE code verifier (43-128 characters, base64url-encoded)
        code_verifier = self._generate_code_verifier()

        # Generate code challenge from verifier (SHA256 hash, base64url-encoded)
        code_challenge = self._generate_code_challenge(code_verifier)

        # Store verifier and state for later validation
        self._pkce_verifiers[user_wa_id] = code_verifier
        self._state_nonces[user_wa_id] = state

        # Create OAuth flow with PKCE from settings
        client_config = self._get_client_config()
        flow = Flow.from_client_config(
            client_config,
            scopes=self.SCOPES,
            redirect_uri=redirect_uri,
        )

        # Generate authorization URL with PKCE parameters
        authorization_url, _ = flow.authorization_url(
            access_type="offline",  # Request refresh token
            include_granted_scopes="false",  # Don't include previously granted scopes
            state=state,
            prompt="consent",  # Force consent screen for refresh token
            code_challenge=code_challenge,
            code_challenge_method="S256",  # SHA256 hashing
        )

        return authorization_url

    def handle_oauth_callback(
        self, user_wa_id: str, code: str, state: str, redirect_uri: str
    ) -> None:
        """Handle OAuth callback and store credentials.

        Args:
            user_wa_id: WhatsApp user ID
            code: Authorization code from Google
            state: State parameter for CSRF validation
            redirect_uri: OAuth redirect URI

        Raises:
            ValueError: If state validation fails
            Exception: If token exchange fails
        """
        # Validate state parameter (CSRF protection)
        expected_state = self._state_nonces.get(user_wa_id)
        if not expected_state or expected_state != state:
            raise ValueError("Invalid state parameter - possible CSRF attack")

        # Retrieve PKCE code verifier
        code_verifier = self._pkce_verifiers.get(user_wa_id)
        if not code_verifier:
            raise ValueError("No PKCE verifier found for user")

        try:
            # Create flow and exchange authorization code for tokens
            client_config = self._get_client_config()

            # Create flow - we'll handle scope validation ourselves
            # Google may return additional scopes if user previously granted them
            flow = Flow.from_client_config(
                client_config,
                scopes=self.SCOPES,
                redirect_uri=redirect_uri,
            )

            # Exchange code for credentials with PKCE verifier
            # Note: Google may return more scopes than requested if previously granted
            try:
                flow.fetch_token(code=code, code_verifier=code_verifier)
            except ValueError as scope_error:
                # Handle scope mismatch - fetch token with all scopes Google wants to grant
                if "Scope has changed" in str(scope_error):
                    # Extract the new scopes from the error message
                    # The library is being too strict, so we'll work around it
                    import re
                    match = re.search(r'to "(.*?)"', str(scope_error))
                    if match:
                        all_scopes = match.group(1).split()
                        # Recreate flow with all scopes
                        flow = Flow.from_client_config(
                            client_config,
                            scopes=all_scopes,
                            redirect_uri=redirect_uri,
                        )
                        # Store PKCE verifier again since we created a new flow
                        flow.code_verifier = code_verifier
                        # Try again with expanded scopes
                        flow.fetch_token(code=code, code_verifier=code_verifier)
                else:
                    raise

            credentials = flow.credentials

            # Validate that at least our required scopes are present
            granted_scopes = credentials.scopes or []
            required_scope = "https://www.googleapis.com/auth/calendar"
            if required_scope not in granted_scopes:
                raise AuthenticationError(
                    f"Required Calendar scope not granted. "
                    f"Granted scopes: {granted_scopes}"
                )

            # Save credentials to user-specific file
            self._save_credentials(user_wa_id, credentials)

            # Cleanup temporary PKCE data
            self._pkce_verifiers.pop(user_wa_id, None)
            self._state_nonces.pop(user_wa_id, None)

        except Exception as e:
            # Cleanup on failure
            self._pkce_verifiers.pop(user_wa_id, None)
            self._state_nonces.pop(user_wa_id, None)
            if isinstance(e, AuthenticationError):
                raise
            raise AuthenticationError(f"Failed to exchange authorization code: {e}")

    def is_authenticated(self, user_wa_id: str) -> bool:
        """Check if user has valid credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            True if user has valid credentials, False otherwise
        """
        try:
            credentials = self.get_credentials(user_wa_id)
            return credentials is not None and credentials.valid
        except (FileNotFoundError, Exception):
            return False

    def get_credentials(self, user_wa_id: str) -> Optional[Credentials]:
        """Get credentials for authenticated user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Google OAuth2 credentials or None if not authenticated

        Raises:
            FileNotFoundError: If credentials file doesn't exist
        """
        creds_path = self.get_credentials_path(user_wa_id)

        if not os.path.exists(creds_path):
            raise FileNotFoundError(f"No credentials found for user {user_wa_id}")

        try:
            with open(creds_path, "r") as token_file:
                creds_data = json.load(token_file)

            # Create credentials from saved data
            credentials = Credentials(
                token=creds_data.get("token"),
                refresh_token=creds_data.get("refresh_token"),
                token_uri=creds_data.get("token_uri"),
                client_id=creds_data.get("client_id"),
                client_secret=creds_data.get("client_secret"),
                scopes=creds_data.get("scopes"),
            )

            # Automatically refresh if expired
            if credentials.expired and credentials.refresh_token:
                self.refresh_token(user_wa_id)
                # Reload refreshed credentials
                with open(creds_path, "r") as token_file:
                    creds_data = json.load(token_file)
                credentials = Credentials(
                    token=creds_data.get("token"),
                    refresh_token=creds_data.get("refresh_token"),
                    token_uri=creds_data.get("token_uri"),
                    client_id=creds_data.get("client_id"),
                    client_secret=creds_data.get("client_secret"),
                    scopes=creds_data.get("scopes"),
                )

            return credentials

        except Exception as e:
            raise AuthenticationError(f"Failed to load credentials for user {user_wa_id}: {e}")

    def refresh_token(self, user_wa_id: str) -> None:
        """Refresh expired access token.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            FileNotFoundError: If credentials file doesn't exist
            Exception: If token refresh fails
        """
        creds_path = self.get_credentials_path(user_wa_id)

        if not os.path.exists(creds_path):
            raise FileNotFoundError(f"No credentials found for user {user_wa_id}")

        try:
            with open(creds_path, "r") as token_file:
                creds_data = json.load(token_file)

            credentials = Credentials(
                token=creds_data.get("token"),
                refresh_token=creds_data.get("refresh_token"),
                token_uri=creds_data.get("token_uri"),
                client_id=creds_data.get("client_id"),
                client_secret=creds_data.get("client_secret"),
                scopes=creds_data.get("scopes"),
            )

            if not credentials.refresh_token:
                raise AuthenticationError("No refresh token available - re-authentication required")

            # Refresh the token
            credentials.refresh(Request())

            # Save refreshed credentials
            self._save_credentials(user_wa_id, credentials)

        except Exception as e:
            raise AuthenticationError(f"Failed to refresh token for user {user_wa_id}: {e}")

    def revoke_credentials(self, user_wa_id: str) -> None:
        """Revoke and delete user credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            FileNotFoundError: If credentials file doesn't exist
        """
        creds_path = self.get_credentials_path(user_wa_id)

        if not os.path.exists(creds_path):
            raise FileNotFoundError(f"No credentials found for user {user_wa_id}")

        # TODO: Optionally revoke token with Google before deleting
        # credentials.revoke(Request())

        # Delete credentials file
        os.remove(creds_path)

        # Cleanup any lingering PKCE data
        self._pkce_verifiers.pop(user_wa_id, None)
        self._state_nonces.pop(user_wa_id, None)

    def get_credentials_path(self, user_wa_id: str) -> str:
        """Get path to user's credentials file.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Absolute path to credentials file
        """
        user_dir = self.users_base_dir / user_wa_id
        return str(user_dir / "token.json")

    # =========================================================================
    # Private Helper Methods
    # =========================================================================

    def _save_credentials(self, user_wa_id: str, credentials: Credentials) -> None:
        """Save credentials to user-specific file.

        Args:
            user_wa_id: WhatsApp user ID
            credentials: OAuth2 credentials to save
        """
        creds_path = self.get_credentials_path(user_wa_id)

        # Ensure user directory exists
        os.makedirs(os.path.dirname(creds_path), exist_ok=True)

        # Convert credentials to JSON format
        creds_data = {
            "token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes,
        }

        # Save to file
        with open(creds_path, "w") as token_file:
            json.dump(creds_data, token_file, indent=2)

    def _generate_code_verifier(self) -> str:
        """Generate PKCE code verifier.

        Returns:
            Base64url-encoded random string (43-128 characters)
        """
        # Generate 32 random bytes (will be 43 chars when base64url-encoded)
        verifier_bytes = secrets.token_bytes(32)
        return secrets.token_urlsafe(32)

    def _generate_code_challenge(self, code_verifier: str) -> str:
        """Generate PKCE code challenge from verifier.

        Args:
            code_verifier: PKCE code verifier

        Returns:
            Base64url-encoded SHA256 hash of verifier
        """
        # Hash the verifier with SHA256
        verifier_hash = hashlib.sha256(code_verifier.encode("ascii")).digest()

        # Base64url encode (no padding)
        import base64

        challenge = base64.urlsafe_b64encode(verifier_hash).decode("ascii").rstrip("=")
        return challenge

    def _get_client_config(self) -> Dict[str, any]:
        """Get OAuth client configuration from settings.

        Returns:
            Client configuration dictionary for Google OAuth Flow

        Raises:
            ValueError: If client credentials are not configured
        """
        if not self.client_id or not self.client_secret:
            raise ValueError("Google OAuth credentials not configured")

        return {
            "web": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "redirect_uris": [],  # Will be set per-request
            }
        }

    @staticmethod
    def generate_state() -> str:
        """Generate secure random state parameter for CSRF protection.

        Returns:
            Random URL-safe string (32 characters)
        """
        return secrets.token_urlsafe(32)
