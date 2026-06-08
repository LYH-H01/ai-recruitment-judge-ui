class QwenpawError(Exception):
    """Base exception for qwenpaw integration errors."""
    def __init__(self, message: str, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


class QwenpawTimeoutError(QwenpawError):
    """Raised when qwenpaw request times out."""
    def __init__(self, timeout_seconds: int):
        super().__init__(f"qwenpaw request timed out after {timeout_seconds}s")


class QwenpawConnectionError(QwenpawError):
    """Raised when connection to qwenpaw fails."""
    def __init__(self, base_url: str):
        super().__init__(f"Cannot connect to qwenpaw at {base_url}")


class QwenpawResponseError(QwenpawError):
    """Raised when qwenpaw returns an error response."""
    def __init__(self, status_code: int, detail: str = ""):
        super().__init__(f"qwenpaw returned status {status_code}: {detail}", status_code)


class QwenpawParseError(QwenpawError):
    """Raised when qwenpaw response cannot be parsed."""
    def __init__(self, detail: str = ""):
        super().__init__(f"Failed to parse qwenpaw response: {detail}")
