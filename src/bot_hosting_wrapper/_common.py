"""Request building, error mapping and retry rules shared by both clients. Does no I/O."""

import enum
import math
import os
from collections.abc import Mapping
from typing import Any, Final
from urllib.parse import quote

import httpx

from . import errors

BASE_URL: Final = "https://bot-hosting.net/api/v1"
API_KEY_VARIABLE: Final = "BOT_HOSTING_API_KEY"
MAX_RETRY_AFTER: Final = 60
EXCERPT_LENGTH: Final = 200

_ERRORS: Final[dict[int, type[errors.APIError]]] = {
    400: errors.BadRequestError,
    401: errors.AuthenticationError,
    403: errors.PermissionDeniedError,
    404: errors.NotFoundError,
    409: errors.ConflictError,
}


class Unset(enum.Enum):
    """Type of ``UNSET``, which marks an argument that was not passed."""

    UNSET = "UNSET"

    def __repr__(self) -> str:
        return self.value


UNSET: Final = Unset.UNSET


def resolve_api_key(api_key: str | None) -> str:
    key = (api_key or os.environ.get(API_KEY_VARIABLE) or "").strip()
    if not key:
        raise ValueError(f"Pass an API key or set the {API_KEY_VARIABLE} environment variable.")
    if " " in key or not key.isprintable():
        # Rejected here, because the error httpx raises for it would contain the key.
        raise ValueError("The API key contains spaces or control characters.")
    return key


def build_path(template: str, **params: str) -> str:
    """Fill a path template so that no value can change which endpoint is called.

    Values are percent-encoded twice, because the server decodes them twice: ``a%2Fb`` is routed
    as ``a/b``. Dot segments cannot be protected by encoding, so they are rejected, and so are
    empty values.
    """
    encoded = {}
    for name, value in params.items():
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a string, not {type(value).__name__}")
        if value in ("", ".", ".."):
            raise ValueError(f"{name} must not be {value!r}")
        encoded[name] = quote(quote(value, safe=""), safe="")
    return template.format(**encoded)


def drop_unset(values: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if values is None:
        return None
    return {name: value for name, value in values.items() if value is not UNSET}


def wait_timeout(wait_seconds: int | Unset, *, default: float | None = None) -> float | None:
    """Return a request timeout that outlasts the time the server itself waits."""
    return default if isinstance(wait_seconds, Unset) else wait_seconds + 30


def rate_limit_remaining(response: httpx.Response) -> int | None:
    try:
        return int(response.headers["X-RateLimit-Remaining"])
    except (KeyError, ValueError):
        return None


def parse_response(response: httpx.Response) -> Any:
    """Return the decoded JSON, or raise the matching error."""
    if not response.is_success:
        raise _build_error(response)
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        raise errors.APIError(response.status_code, None, _excerpt(response)) from None


def retry_delay(error: errors.BotHostingError, *, attempt: int, repeatable: bool) -> float | None:
    """Return how long to wait before trying again, or None if the error is final.

    A 429 was refused before anything ran, so any request may be sent again. After other failures
    the request may have been carried out, so only repeatable ones are.
    """
    if isinstance(error, errors.RateLimitError):
        wait = error.retry_after
        return wait if wait is not None and wait <= MAX_RETRY_AFTER else None
    if not repeatable:
        return None
    if isinstance(error, errors.APIConnectionError):
        return 2.0**attempt
    if isinstance(error, errors.ServerError) and error.status_code in (502, 503):
        return 2.0**attempt
    return None


def _build_error(response: httpx.Response) -> errors.APIError:
    status = response.status_code
    code, message = _error_details(response)
    if status == 429:
        return errors.RateLimitError(status, code, message, _retry_after(response))
    if status >= 500:
        return errors.ServerError(status, code, message)
    return _ERRORS.get(status, errors.APIError)(status, code, message)


def _error_details(response: httpx.Response) -> tuple[str | None, str]:
    try:
        error = response.json()["error"]
        code, message = error["code"], error["message"]
    except (ValueError, KeyError, TypeError, IndexError):
        return None, _excerpt(response)
    if isinstance(code, str) and isinstance(message, str):
        return code, message
    return None, _excerpt(response)


def _excerpt(response: httpx.Response) -> str:
    text = " ".join(response.text.split())
    if len(text) > EXCERPT_LENGTH:
        text = text[:EXCERPT_LENGTH] + "..."
    return text or response.reason_phrase


def _retry_after(response: httpx.Response) -> float | None:
    try:
        seconds = float(response.headers["Retry-After"])
    except (KeyError, ValueError):
        return None
    return max(0.0, seconds) if math.isfinite(seconds) else None
