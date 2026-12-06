
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

from app.ai.base import BaseAIProvider
from app.ai.exceptions import (
    AIAuthenticationError,
    AIConnectionError,
    AIProviderError,
    AIRateLimitError,
    AIResponseError,
)
from app.core.config import get_settings


class OpenAIProvider(BaseAIProvider):
    """Generate text using the OpenAI API."""

    def __init__(self) -> None:
        settings = get_settings()

        if not settings.openai_api_key:
            raise AIAuthenticationError(
                "OpenAI API key is not configured."
            )

        self.client = OpenAI(
            api_key=settings.openai_api_key,
        )

    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate text using an OpenAI chat model."""

        if not prompt.strip():
            raise AIResponseError("Prompt cannot be empty.")

        messages = []

        if system_instruction:
            messages.append(
                {
                    "role": "system",
                    "content": system_instruction,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        try:
            response = self.client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=messages,
            )

            content = response.choices[0].message.content

            if not content or not content.strip():
                raise AIResponseError(
                    "OpenAI returned an empty response."
                )

            return content.strip()

        except AuthenticationError:
            raise AIAuthenticationError(
                "OpenAI authentication failed."
            ) from None

        except RateLimitError:
            raise AIRateLimitError(
                "OpenAI rate limit exceeded."
            ) from None

        except APIConnectionError:
            raise AIConnectionError(
                "Could not connect to OpenAI."
            ) from None

        except APIStatusError:
            raise AIProviderError(
                "OpenAI service returned an error."
            ) from None
