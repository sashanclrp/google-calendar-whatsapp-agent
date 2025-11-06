"""Abstract interface for Google Calendar authentication.

This interface defines the contract for OAuth 2.0 authentication
with Google Calendar API, supporting per-user credential management.
"""

from abc import ABC, abstractmethod
from typing import Optional

from google.oauth2.credentials import Credentials


class CalendarAuthenticatorInterface(ABC):
    """Interface for Google Calendar OAuth 2.0 authentication."""

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def is_authenticated(self, user_wa_id: str) -> bool:
        """Check if user has valid credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            True if user has valid credentials, False otherwise
        """
        pass

    @abstractmethod
    def get_credentials(self, user_wa_id: str) -> Optional[Credentials]:
        """Get credentials for authenticated user.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Google OAuth2 credentials or None if not authenticated

        Raises:
            FileNotFoundError: If credentials file doesn't exist
        """
        pass

    @abstractmethod
    def refresh_token(self, user_wa_id: str) -> None:
        """Refresh expired access token.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            FileNotFoundError: If credentials file doesn't exist
            Exception: If token refresh fails
        """
        pass

    @abstractmethod
    def revoke_credentials(self, user_wa_id: str) -> None:
        """Revoke and delete user credentials.

        Args:
            user_wa_id: WhatsApp user ID

        Raises:
            FileNotFoundError: If credentials file doesn't exist
        """
        pass

    @abstractmethod
    def get_credentials_path(self, user_wa_id: str) -> str:
        """Get path to user's credentials file.

        Args:
            user_wa_id: WhatsApp user ID

        Returns:
            Absolute path to credentials file
        """
        pass
