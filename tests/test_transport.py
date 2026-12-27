from collections.abc import Callable, Iterable

import httpx
import pytest

from bot_hosting_wrapper import errors
from bot_hosting_wrapper._async.client import AsyncClient
from bot_hosting_wrapper._common import UNSET, build_path

pytestmark = pytest.mark.anyio

Reply = httpx.Response | Exception


def error_reply(status: int, code: str, **headers: str) -> httpx.Response:
    body = {"error": {"code": code, "message": f"about {code}"}}
    return httpx.Response(status, json=body, headers=headers)


@pytest.fixture
def make_client(
    sleeps: list[float],
) -> Callable[..., tuple[AsyncClient, list[httpx.Request]]]:
    def make(
        replies: Iterable[Reply], **options: object
    ) -> tuple[AsyncClient, list[httpx.Request]]:
        queue = iter(replies)
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            reply = next(queue)
            if isinstance(reply, Exception):
                raise reply
            return reply

        transport = httpx.MockTransport(handler)
        return AsyncClient("bhk_test", transport=transport, **options), requests

    return make


async def test_sends_bearer_key(make_client):
    client, requests = make_client([httpx.Response(200, json={"ok": True})])
    assert await client.request("GET", "/account") == {"ok": True}
    assert requests[0].headers["Authorization"] == "Bearer bhk_test"
    assert str(requests[0].url) == "https://bot-hosting.net/api/v1/account"


async def test_repr_hides_key(make_client):
    client, _ = make_client([])
    assert "bhk_test" not in repr(client)
    assert "bhk_test" not in str(vars(client))


async def test_key_from_environment(monkeypatch):
    monkeypatch.setenv("BOT_HOSTING_API_KEY", "bhk_env")
    seen = []

    def handler(request):
        seen.append(request.headers["Authorization"])
        return httpx.Response(200, json={})

    async with AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await client.request("GET", "/account")
    assert seen == ["Bearer bhk_env"]


@pytest.mark.parametrize("value", [None, ""])
async def test_missing_key(monkeypatch, value):
    monkeypatch.delenv("BOT_HOSTING_API_KEY", raising=False)
    with pytest.raises(ValueError, match="BOT_HOSTING_API_KEY"):
        AsyncClient(value)


async def test_key_is_stripped():
    def handler(request):
        assert request.headers["Authorization"] == "Bearer bhk_test"
        return httpx.Response(200, json={})

    async with AsyncClient(" bhk_test\r\n", transport=httpx.MockTransport(handler)) as client:
        await client.request("GET", "/account")


@pytest.mark.parametrize("key", ["bhk_\ntest", "bhk_ test", "bhk_\0test"])
async def test_malformed_key_is_rejected_without_showing_it(key):
    # httpx would quote the whole header, including the key, in its own error.
    with pytest.raises(ValueError) as caught:
        AsyncClient(key)
    assert "bhk_" not in str(caught.value)
    assert "test" not in str(caught.value)


@pytest.mark.parametrize(
    ("status", "code", "expected"),
    [
        (400, "invalid_input", errors.BadRequestError),
        (400, "bad_request", errors.BadRequestError),
        (400, "node_rejected", errors.BadRequestError),
        (401, "unauthorized", errors.AuthenticationError),
        (403, "insufficient_scope", errors.PermissionDeniedError),
        (403, "forbidden", errors.PermissionDeniedError),
        (404, "not_found", errors.NotFoundError),
        (409, "conflict", errors.ConflictError),
        (409, "rebuilding", errors.ConflictError),
        (429, "rate_limited", errors.RateLimitError),
        (502, "node_error", errors.ServerError),
        (503, "server_unavailable", errors.ServerError),
        (503, "node_outdated", errors.ServerError),
        (500, "internal", errors.ServerError),
        (418, "teapot", errors.APIError),
    ],
)
async def test_error_mapping(make_client, status, code, expected):
    client, _ = make_client([error_reply(status, code)])
    with pytest.raises(errors.BotHostingError) as caught:
        await client.request("POST", "/x")
    assert type(caught.value) is expected
    assert caught.value.status_code == status
    assert caught.value.code == code
    assert caught.value.message == f"about {code}"


async def test_html_403(make_client):
    page = "<html><title>Attention Required! | Cloudflare</title>" + "x" * 5000
    client, _ = make_client([httpx.Response(403, html=page)])
    with pytest.raises(errors.PermissionDeniedError) as caught:
        await client.request("GET", "/account")
    assert caught.value.code is None
    assert "Cloudflare" in caught.value.message
    assert len(caught.value.message) < 300


@pytest.mark.parametrize("body", [[], "text", {"error": "text"}, {"error": {"code": 5}}, {}])
async def test_error_with_unexpected_json(make_client, body):
    client, _ = make_client([httpx.Response(404, json=body)])
    with pytest.raises(errors.NotFoundError) as caught:
        await client.request("GET", "/account")
    assert caught.value.code is None
    assert isinstance(caught.value.message, str)


async def test_redirect_is_an_error(make_client):
    client, requests = make_client([httpx.Response(308, headers={"Location": "/elsewhere"})])
    with pytest.raises(errors.APIError) as caught:
        await client.request("DELETE", "/x")
    assert (caught.value.status_code, caught.value.code) == (308, None)
    assert len(requests) == 1


async def test_success_without_json(make_client):
    client, _ = make_client([httpx.Response(200, text="<html>"), httpx.Response(204)])
    with pytest.raises(errors.APIError) as caught:
        await client.request("GET", "/x")
    assert (caught.value.status_code, caught.value.code) == (200, None)
    assert await client.request("DELETE", "/x") is None


def test_path_encoding():
    # Encoded twice, because the server decodes path values twice.
    path = build_path("/deployments/{id}/env/{key}", id="a/b", key="X?Y")
    assert path == "/deployments/a%252Fb/env/X%253FY"
    assert build_path("/deployments/{id}", id="d7b1-4c_2.x~") == "/deployments/d7b1-4c_2.x~"


@pytest.mark.parametrize("value", ["", ".", ".."])
def test_path_rejects_values_that_change_the_path(value):
    with pytest.raises(ValueError, match="key"):
        build_path("/deployments/{id}/env/{key}", id="dep_1", key=value)


def test_path_rejects_old_numeric_ids():
    with pytest.raises(TypeError, match="id must be a string"):
        build_path("/deployments/{id}", id=12345)


async def test_encoded_path_is_sent_unchanged(make_client):
    client, requests = make_client([httpx.Response(200, json={})])
    await client.request("GET", build_path("/docs/{slug}", slug="a/b c"))
    assert requests[0].url.raw_path == b"/api/v1/docs/a%252Fb%2520c"


async def test_unset_is_dropped_and_none_is_null(make_client):
    client, requests = make_client([httpx.Response(200, json={}), httpx.Response(200, json={})])
    await client.request("GET", "/x", query={"brief": True, "name": UNSET})
    await client.request("PATCH", "/x", body={"a": None, "b": UNSET})
    assert requests[0].url.query == b"brief=true"
    assert requests[0].content == b""
    assert requests[1].content == b'{"a":null}'


async def test_rate_limit_remaining(make_client):
    client, _ = make_client(
        [
            httpx.Response(200, json={}, headers={"X-RateLimit-Remaining": "119"}),
            httpx.Response(200, json={}),
        ]
    )
    assert client.rate_limit_remaining is None
    await client.request("GET", "/x")
    assert client.rate_limit_remaining == 119
    await client.request("GET", "/x")
    assert client.rate_limit_remaining == 119


async def test_429_retries_then_succeeds(make_client, sleeps):
    client, requests = make_client(
        [
            error_reply(429, "rate_limited", **{"Retry-After": "7"}),
            httpx.Response(200, json={"ok": 1}),
        ]
    )
    assert await client.request("POST", "/x") == {"ok": 1}
    assert len(requests) == 2
    assert sleeps == [7]


async def test_429_long_wait_raises(make_client, sleeps):
    client, requests = make_client([error_reply(429, "rate_limited", **{"Retry-After": "120"})])
    with pytest.raises(errors.RateLimitError) as caught:
        await client.request("GET", "/x")
    assert caught.value.retry_after == 120
    assert len(requests) == 1
    assert sleeps == []


@pytest.mark.parametrize("headers", [{}, {"Retry-After": "soon"}, {"Retry-After": "nan"}])
async def test_429_without_usable_wait_raises(make_client, sleeps, headers):
    client, requests = make_client([error_reply(429, "rate_limited", **headers)])
    with pytest.raises(errors.RateLimitError) as caught:
        await client.request("GET", "/x")
    assert caught.value.retry_after is None
    assert len(requests) == 1


async def test_429_gives_up_after_max_retries(make_client, sleeps):
    replies = [error_reply(429, "rate_limited", **{"Retry-After": "1"}) for _ in range(3)]
    client, requests = make_client(replies)
    with pytest.raises(errors.RateLimitError):
        await client.request("GET", "/x")
    assert len(requests) == 3


async def test_post_503_not_retried(make_client):
    client, requests = make_client([error_reply(503, "server_unavailable")])
    with pytest.raises(errors.ServerError):
        await client.request("POST", "/x")
    assert len(requests) == 1


async def test_get_503_retried(make_client, sleeps):
    client, requests = make_client(
        [
            error_reply(503, "node_error"),
            error_reply(502, "node_error"),
            httpx.Response(200, json={"ok": 1}),
        ]
    )
    assert await client.request("GET", "/x") == {"ok": 1}
    assert len(requests) == 3
    assert sleeps == [1, 2]


async def test_get_500_not_retried(make_client):
    client, requests = make_client([error_reply(500, "internal")])
    with pytest.raises(errors.ServerError):
        await client.request("GET", "/x")
    assert len(requests) == 1


async def test_get_retry_can_be_turned_off(make_client):
    client, requests = make_client([error_reply(503, "node_error")])
    with pytest.raises(errors.ServerError):
        await client.request("GET", "/x", retry=False)
    assert len(requests) == 1


async def test_get_connection_error_retried(make_client, sleeps):
    client, _ = make_client([httpx.ConnectError("refused"), httpx.Response(200, json={"ok": 1})])
    assert await client.request("GET", "/x") == {"ok": 1}
    assert sleeps == [1]


async def test_post_timeout_not_retried(make_client):
    client, requests = make_client([httpx.ReadTimeout("too slow")])
    with pytest.raises(errors.APIConnectionError) as caught:
        await client.request("POST", "/x")
    assert len(requests) == 1
    assert isinstance(caught.value.__cause__, httpx.ReadTimeout)


async def test_timeouts(make_client):
    client, requests = make_client([httpx.Response(200, json={}), httpx.Response(200, json={})])
    await client.request("GET", "/x")
    await client.request("GET", "/x", timeout=75)
    assert [r.extensions["timeout"]["read"] for r in requests] == [30, 75]
