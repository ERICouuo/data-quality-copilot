class DatabaseUnavailableError(RuntimeError):
    """Raised when the quality database cannot be opened."""


class LLMTimeoutError(TimeoutError):
    """Raised when an LLM request times out."""


class LLMUnavailableError(ConnectionError):
    """Raised when the LLM provider is temporarily unavailable."""


class LLMConfigurationError(RuntimeError):
    """Raised when the LLM provider authentication or configuration is invalid."""


class LLMResponseError(RuntimeError):
    """Raised when the LLM provider returns unusable content."""
