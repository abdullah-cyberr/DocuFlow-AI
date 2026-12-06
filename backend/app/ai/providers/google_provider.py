
from google import genai
from google.genai import errors

from app.ai.base import BaseAIProvider
from app.ai.exceptions import (
    AIAuthenticationError,
    AIConnectionError,
    AIProviderError,
    AIRateLimitError,
    AIResponseError,
)
from app.core.config import get_settings


class GoogleProvider(BaseAIProvider):
    """Generate text using the Google Gemini API."""

    def __init__(self) -> None:
        settings = get_settings()

        if not settings.google_api_key:
            raise AIAuthenticationError(
                "Google API key is not configured."
            )

        self.client = genai.Client(
            api_key=settings.google_api_key,
        )

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate text using a Gemini model."""

        if not prompt.strip():
            raise AIResponseError("Prompt cannot be empty.")

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config={
                    "system_instruction": system_instruction,
                } if system_instruction else None,
            )

            content = response.text

            if not content or not content.strip():
                raise AIResponseError(
                    "Gemini returned an empty response."
                )

            return content.strip()

        except errors.ClientError as exc:
            if exc.code == 429:
                raise AIRateLimitError(
                    "Gemini rate limit exceeded."
                ) from None

            if exc.code in (401, 403):
                raise AIAuthenticationError(
                    "Gemini authentication failed."
                ) from None

            raise AIProviderError(
                "Gemini service returned a client error."
            ) from None

        except errors.ServerError:
            raise AIProviderError(
                "Gemini service is temporarily unavailable."
            ) from None

        except errors.APIError:
            raise AIProviderError(
                "Gemini API request failed."
            ) from None

        except (TimeoutError, OSError):
            raise AIConnectionError(
                "Could not connect to Gemini."
            ) from None
