import subprocess
import sys
from importlib import metadata

import pytest

import bot_hosting_wrapper


def test_exports():
    assert set(bot_hosting_wrapper.__all__) == {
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
    }
    for name in bot_hosting_wrapper.__all__:
        assert hasattr(bot_hosting_wrapper, name)
    assert bot_hosting_wrapper.__version__ == metadata.version("bot_hosting_wrapper")


@pytest.mark.parametrize(
    ("name", "replacement"),
    [
        ("Account", "Client"),
        ("Server", "client.deployments"),
        ("Panel", "client.deployments"),
        ("get_auth_id_sync", "https://bot-hosting.net/dash/developer"),
        ("get_auth_id_async", "https://bot-hosting.net/dash/developer"),
    ],
)
def test_removed_names(name, replacement):
    with pytest.raises(ImportError, match="removed in 2.0") as caught:
        exec(f"from bot_hosting_wrapper import {name}", {})
    assert name in str(caught.value)
    assert replacement in str(caught.value)


def test_unknown_name():
    assert not hasattr(bot_hosting_wrapper, "nope")
    with pytest.raises(ImportError):
        exec("from bot_hosting_wrapper import nope", {})


def test_import_does_not_need_old_dependencies():
    code = (
        "import sys, bot_hosting_wrapper; "
        "sys.exit(bool({'requests', 'aiohttp', 'colorama'} & sys.modules.keys()))"
    )
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0
