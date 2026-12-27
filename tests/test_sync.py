import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from operations import OPERATIONS, assert_sent

from bot_hosting_wrapper import errors
from bot_hosting_wrapper._sync import client as sync_client
from bot_hosting_wrapper._sync.client import Client

ROOT = Path(__file__).parent.parent


@pytest.fixture
def delays(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    recorded: list[float] = []
    monkeypatch.setattr(sync_client, "time", SimpleNamespace(sleep=recorded.append))
    return recorded


@pytest.mark.parametrize("operation", OPERATIONS, ids=lambda o: o.name)
def test_operation(operation):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"ok": True})

    resource, _, name = operation.name.partition(".")
    with Client("bhk_test", transport=httpx.MockTransport(handler)) as client:
        method = getattr(getattr(client, resource), name)
        assert method(*operation.args, **operation.kwargs) == {"ok": True}
    assert_sent(requests[0], operation, operation.required | operation.optional)


def test_retries_and_errors(delays):
    limited = {"error": {"code": "rate_limited", "message": "slow down"}}
    replies = iter(
        [
            httpx.Response(429, json=limited, headers={"Retry-After": "3"}),
            httpx.Response(503, text="down"),
            httpx.Response(401, json={"error": {"code": "unauthorized", "message": "no"}}),
        ]
    )
    client = Client("bhk_test", transport=httpx.MockTransport(lambda request: next(replies)))
    with pytest.raises(errors.AuthenticationError):
        client.account.get()
    assert delays == [3, 2]


def test_repr_and_close():
    client = Client("bhk_test", transport=httpx.MockTransport(lambda request: httpx.Response(200)))
    assert repr(client) == "<Client base_url='https://bot-hosting.net/api/v1/'>"
    client.close()
    with pytest.raises(RuntimeError):
        client.account.get()


def test_generated_code_is_current():
    script = ROOT / "scripts" / "generate_sync.py"
    result = subprocess.run([sys.executable, script, "--check"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_no_async_left():
    for path in (ROOT / "src" / "bot_hosting_wrapper" / "_sync").glob("*.py"):
        header, _, source = path.read_text(encoding="utf-8").partition("\n")
        assert "Do not edit" in header
        assert "async" not in source.lower(), path
        assert "await" not in source, path
