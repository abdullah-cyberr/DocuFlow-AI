from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "DocuFlow AI"
    app_version: str = "0.1.0"
    environment: Literal["development", "testing", "production"] = (
        "development"
    )
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = Field(
        default="",
        repr=False,
    )

    # AI Provider
    ai_provider: Literal["openai", "google"] = "openai"
    openai_api_key: str | None = Field(default=None, repr=False)
    google_api_key: str | None = Field(default=None, repr=False)

    # Authentication and Security
    jwt_secret_key: str = Field(
        default="",
        repr=False,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(
        default=30,
        gt=0,
    )

    # PDF Rendering
    edge_browser_path: Path | None = None

    # Frontend
    frontend_url: str = "http://localhost:5173"

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        """Validate security-sensitive production settings."""

        if self.environment == "production":
            if self.debug:
                raise ValueError(
                    "DEBUG must be False in production."
                )

            if len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must contain at least "
                    "32 characters in production."
                )
            if self.ai_provider == "openai" and not self.openai_api_key:
                raise ValueError(
                    "OPENAI_API_KEY is required when "
                    "AI_PROVIDER is openai in production."
                )

            if self.ai_provider == "google" and not self.google_api_key:
                raise ValueError(
                    "GOOGLE_API_KEY is required when "
                    "AI_PROVIDER is google in production."
                )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""
    return Settings()