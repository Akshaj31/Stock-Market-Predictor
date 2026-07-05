class InvalidTickerError(Exception):
    """Raised when a requested ticker is invalid or unavailable."""


class ProviderError(Exception):
    """Raised for non-ticker provider failures."""
