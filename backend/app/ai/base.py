
from abc import ABC, abstractmethod


class BaseAIProvider(ABC):
    """Define the common interface for AI providers."""

    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> str:
        """Generate text from a prompt."""
        raise NotImplementedError
