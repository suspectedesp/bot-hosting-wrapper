import inspect
import json

import httpx
import pytest
from operations import OPERATIONS, REQUIRED_KEYWORDS, Operation, assert_sent

from bot_hosting_wrapper import errors
from bot_hosting_wrapper._async.client import AsyncClient

pytestmark = pytest.mark.anyio

DESTRUCTIVE = {
    "backups.restore",
    "databases.rotate_password",
    "deployments.delete",
    "deployments.disable_ai",
    "deployments.relocate",
    "deployments.rotate_ai_key",
    "deployments.shell",
    "env.delete",
    "files.delete",
    "files.restore",
    "projects.delete",
}
each_operation = pytest.mark.parametrize("operation", OPERATIONS, ids=lambda o: o.name)


@pytest.fixture
def requests() -> list[httpx.Request]:
    return []


@pytest.fixture
def client(requests: list[httpx.Request]) -> AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"ok": True})

    return AsyncClient("bhk_test", transport=httpx.MockTransport(handler))


def method_of(client: AsyncClient, operation: Operation):
    resource, _, name = operation.name.partition(".")
    return getattr(getattr(client, resource), name)


@each_operation
async def test_all_arguments(client, requests, operation):
    result = await method_of(client, operation)(*operation.args, **operation.kwargs)
    assert result == {"ok": True}
    assert len(requests) == 1
    assert_sent(requests[0], operation, operation.required | operation.optional)


@each_operation
async def test_required_arguments_only(client, requests, operation):
    needed = REQUIRED_KEYWORDS.get(operation.name, set())
    kwargs = {name: value for name, value in operation.kwargs.items() if name in needed}
    await method_of(client, operation)(*operation.args, **kwargs)
    assert_sent(requests[0], operation, operation.required)


@each_operation
async def test_docstrings(client, operation):
    doc = inspect.getdoc(method_of(client, operation))
    assert "Scope: " in doc
    assert doc.startswith("Destructive.") == (operation.name in DESTRUCTIVE)


async def test_all_operations_covered(client):
    assert len({(o.method, o.path) for o in OPERATIONS}) == 79
    public = {
        f"{resource}.{name}"
        for resource, value in vars(client).items()
        if not resource.startswith("_") and resource != "rate_limit_remaining"
        for name, _ in inspect.getmembers(value, inspect.ismethod)
        if not name.startswith("_")
    }
    assert public == {o.name for o in OPERATIONS}


async def test_power_restart(client, requests):
    await client.deployments.power("dep_1", "restart")
    assert (requests[0].method, requests[0].url.path) == ("POST", "/api/v1/deployments/dep_1/power")
    assert json.loads(requests[0].content) == {"action": "restart"}


@pytest.mark.parametrize(
    ("call", "expected"),
    [
        (lambda c: c.deployments.logs("dep_1", wait_seconds=45), 75),
        (lambda c: c.deployments.diagnose("dep_1", wait_seconds=45), 75),
        (lambda c: c.deployments.locations("dep_1", wait_seconds=60), 90),
        (lambda c: c.deployments.power("dep_1", "start", wait_seconds=45), 75),
        (lambda c: c.deployments.apply("dep_1", wait_seconds=0), 30),
        (lambda c: c.deployments.power("dep_1", "start"), 60),
        (lambda c: c.deployments.apply("dep_1"), 60),
        (lambda c: c.deployments.shell("dep_1", "ls"), 120),
        (lambda c: c.deployments.logs("dep_1"), 30),
    ],
)
async def test_wait_extends_timeout(client, requests, call, expected):
    await call(client)
    assert requests[0].extensions["timeout"]["read"] == expected


async def test_update_startup_never_adds_wipe_files(client, requests):
    await client.deployments.update_startup("dep_1", runtime="static")
    assert json.loads(requests[0].content) == {"runtime": "static"}


async def test_start_command_null(client, requests):
    await client.deployments.update_startup("dep_1", start_command=None)
    await client.deployments.update_startup("dep_1")
    assert [json.loads(r.content) for r in requests] == [{"startCommand": None}, {}]


async def test_enable_ai_requires_accept_terms(client, requests):
    with pytest.raises(TypeError, match="accept_terms"):
        await client.deployments.enable_ai("dep_1")
    assert requests == []


@pytest.mark.parametrize(("method", "sent"), [("POST", 1), ("DELETE", 1), ("GET", 3), (None, 3)])
async def test_check_repeats_only_get(sleeps, method, sent):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(503, json={"error": {"code": "node_error", "message": "down"}})

    client = AsyncClient("bhk_test", transport=httpx.MockTransport(handler))
    options = {} if method is None else {"method": method}
    with pytest.raises(errors.ServerError):
        await client.deployments.check("dep_1", **options)
    assert len(requests) == sent
