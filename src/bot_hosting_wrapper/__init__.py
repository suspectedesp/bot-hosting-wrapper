"""A Python wrapper for the bot-hosting.net REST API."""

from importlib.metadata import version
from typing import TYPE_CHECKING

from ._async.client import AsyncClient
from ._sync.client import Client
from .errors import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    BadRequestError,
    BotHostingError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
)
from .interactive import Interactive

__all__ = [
    "APIConnectionError",
    "APIError",
    "AsyncClient",
    "AuthenticationError",
    "BadRequestError",
    "BotHostingError",
    "Client",
    "ConflictError",
    "Interactive",
    "NotFoundError",
    "PermissionDeniedError",
    "RateLimitError",
    "ServerError",
    "__version__",
]

__version__ = version("bot_hosting_wrapper")

_API_KEYS = "Create an API key at https://bot-hosting.net/dash/developer and pass it to Client."
_REMOVED = {
    "Account": "Use Client: client.account.get() and client.deployments.sftp(id).",
    "Server": "Use Client: client.deployments has list, get, delete and update_startup.",
    "Panel": "Use Client: client.deployments and client.files.",
    "get_auth_id_sync": _API_KEYS,
    "get_auth_id_async": _API_KEYS,
}

# Hidden from type checkers, which would otherwise accept any name.
if not TYPE_CHECKING:

    def __getattr__(name: str) -> object:
        if name in _REMOVED:
            raise ImportError(f"{name} was removed in 2.0. {_REMOVED[name]}")
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
