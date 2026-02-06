"""Application configuration using pydantic-settings."""

import logging
from pydantic_settings import BaseSettings

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Required: Gemini API key
    gemini_api_key: str

    # CORS origins (comma-separated string, default allows all)
    cors_origins: str = "*"

    # Gemini model to use
    gemini_model: str = "gemini-2.0-flash"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse CORS origins into a list."""
        if self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",")]


# No caching - reload settings each time for dev
def get_settings() -> Settings:
    """Get settings instance (reloads .env each time)."""
    settings = Settings()
    logger.info(f"🔧 Loaded GEMINI_API_KEY: {settings.gemini_api_key}")
    return settings
