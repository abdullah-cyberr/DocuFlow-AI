
class AIProviderError(Exception):
    """Base exception for AI provider errors."""


class AIConfigurationError(AIProviderError):
    """Raised when AI provider configuration is invalid."""


class AIAuthenticationError(AIProviderError):
    """Raised when AI provider authentication fails."""


class AIRateLimitError(AIProviderError):
    """Raised when the AI provider rate limit is exceeded."""


class AIConnectionError(AIProviderError):
    """Raised when connection to the AI provider fails."""


class AIResponseError(AIProviderError):
    """Raised when the AI provider returns an invalid response."""
