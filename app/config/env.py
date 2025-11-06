import os
from wappa.core.config.settings import Settings as WappaSettings

class CustomSettings(WappaSettings):
    """Extended settings with your custom environment variables."""

    def __init__(self):
        # Initialize parent settings first
        super().__init__()

        # Add your custom variables
        self.google_oauth_client_id:  str | None = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
        self.google_oauth_client_secret: str | None = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "")
        self.google_calendar_redirect_uri: str | None = os.getenv("GOOGLE_CALENDAR_REDIRECT_URI", "")

# Create your custom settings instance
settings = CustomSettings()