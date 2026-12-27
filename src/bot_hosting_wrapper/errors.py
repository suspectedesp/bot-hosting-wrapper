"""Exceptions raised by the clients."""


class BotHostingError(Exception):
    """Base class of every error raised by this package."""


class APIConnectionError(BotHostingError):
    """The API could not be reached, or did not answer in time."""


class APIError(BotHostingError):
    """The API answered with an error, or with something that is not JSON.

    ``code`` is the API's own error code, such as ``"insufficient_scope"``. It is ``None`` when the
    answer did not come from the API itself, for example a Cloudflare page.
    """

    def __init__(self, status_code: int, code: str | None, message: str) -> None:
        super().__init__(status_code, code, message)
        self.status_code = status_code
        self.code = code
        self.message = message

    def __str__(self) -> str:
        label = f"{self.status_code} {self.code}" if self.code else str(self.status_code)
        return f"{label}: {self.message}"


class BadRequestError(APIError):
    """400: the input is wrong. The message names the field."""


class AuthenticationError(APIError):
    """401: the API key is missing, invalid or revoked."""


class PermissionDeniedError(APIError):
    """403: the key lacks the scope, or the account has no access to the resource."""


class NotFoundError(APIError):
    """404: no such deployment, project, file or operation."""


class ConflictError(APIError):
    """409: the resource is busy, for example while it is being reinstalled."""


class RateLimitError(APIError):
    """429: too many requests. ``retry_after`` is the wait in seconds, if the API gave one."""

    def __init__(
        self, status_code: int, code: str | None, message: str, retry_after: float | None = None
    ) -> None:
        super().__init__(status_code, code, message)
        self.retry_after = retry_after


class ServerError(APIError):
    """5xx: the API or the node that hosts the deployment failed or is offline."""
