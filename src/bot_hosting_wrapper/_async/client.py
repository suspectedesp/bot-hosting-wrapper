"""The asynchronous client."""

import asyncio
from collections.abc import Mapping
from types import TracebackType
from typing import Any, Self

import httpx

from .. import _common, errors
from . import resources


class AsyncClient:
    """Asynchronous client for the bot-hosting.net REST API.

    The key is taken from ``api_key`` or from the ``BOT_HOSTING_API_KEY`` environment variable.
    Every call acts on your real deployments.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = _common.BASE_URL,
        timeout: float = 30.0,
        max_retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.rate_limit_remaining: int | None = None
        self._timeout = timeout
        self._max_retries = max_retries
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {_common.resolve_api_key(api_key)}"},
            follow_redirects=False,
            transport=transport,
        )
        self.account = resources.AsyncAccount(self)
        self.backups = resources.AsyncBackups(self)
        self.databases = resources.AsyncDatabases(self)
        self.deployments = resources.AsyncDeployments(self)
        self.docs = resources.AsyncDocs(self)
        self.env = resources.AsyncEnv(self)
        self.files = resources.AsyncFiles(self)
        self.packages = resources.AsyncPackages(self)
        self.projects = resources.AsyncProjects(self)
        self.runtimes = resources.AsyncRuntimes(self)
        self.templates = resources.AsyncTemplates(self)

    def __repr__(self) -> str:
        return f"<{type(self).__name__} base_url={str(self._http.base_url)!r}>"

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the open connections. The client cannot be used afterwards."""
        await self._http.aclose()

    async def request(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, Any] | None = None,
        body: Mapping[str, Any] | None = None,
        timeout: float | None = None,
        retry: bool = True,
    ) -> Any:
        """Send one API request and return the decoded JSON.

        Entries set to ``UNSET`` are left out. A 429 is sent again after the wait the API asks for,
        up to 60 seconds. GET requests are also sent again after a 502, a 503 or a connection
        error, unless ``retry`` is False.
        """
        repeatable = retry and method == "GET"
        attempt = 0
        while True:
            try:
                return await self._send(method, path, query, body, timeout)
            except errors.BotHostingError as error:
                delay = _common.retry_delay(error, attempt=attempt, repeatable=repeatable)
                if delay is None or attempt >= self._max_retries:
                    raise
            await asyncio.sleep(delay)
            attempt += 1

    async def _send(
        self,
        method: str,
        path: str,
        query: Mapping[str, Any] | None,
        body: Mapping[str, Any] | None,
        timeout: float | None,
    ) -> Any:
        try:
            response = await self._http.request(
                method,
                path,
                params=_common.drop_unset(query),
                json=_common.drop_unset(body),
                timeout=self._timeout if timeout is None else timeout,
            )
        except httpx.TransportError as error:
            detail = str(error) or type(error).__name__
            raise errors.APIConnectionError(f"{method} {path} failed: {detail}") from error
        remaining = _common.rate_limit_remaining(response)
        if remaining is not None:
            self.rate_limit_remaining = remaining
        return _common.parse_response(response)
