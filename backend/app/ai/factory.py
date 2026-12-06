
from app.ai.base import BaseAIProvider
from app.ai.exceptions import AIConfigurationError
from app.core.config import get_settings


def get_ai_provider() -> BaseAIProvider:
    """Return the configured AI provider."""

    settings = get_settings()

    if settings.ai_provider == "openai":
        from app.ai.providers.openai_provider import OpenAIProvider

        return OpenAIProvider()

    if settings.ai_provider == "google":
        from app.ai.providers.google_provider import GoogleProvider

        return GoogleProvider()

    raise AIConfigurationError(
        f"Unsupported AI provider: {settings.ai_provider}"
    )
