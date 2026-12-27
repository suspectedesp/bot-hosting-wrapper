from types import SimpleNamespace

import pytest


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replace the client's sleep, so retries do not wait. Returns the requested delays."""
    from bot_hosting_wrapper._async import client

    delays: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    monkeypatch.setattr(client, "asyncio", SimpleNamespace(sleep=fake_sleep))
    return delays
