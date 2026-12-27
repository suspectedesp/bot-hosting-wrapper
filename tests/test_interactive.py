import httpx
import pytest

from bot_hosting_wrapper import Client, Interactive

ROWS = [
    {"id": "dep_1", "name": "first", "state": "running", "url": None, "runtime": "python"},
    {"id": "dep_2", "name": "second", "state": "offline", "url": None, "runtime": "nodejs"},
]
# As returned by the live API: runtime is under "startup" here, but at the top level in the list.
DETAILS = {
    "id": "dep_2",
    "name": "second",
    "state": "offline",
    "status": "active",
    "resources": {"ramMB": 256, "cpuPercent": 25, "storageMB": 512},
    "startup": {"runtime": "nodejs", "runtimeVersion": "24"},
    "domains": {"url": "https://second.example"},
}


@pytest.fixture
def run(monkeypatch, capsys):
    def run(rows, answers, details=DETAILS):
        paths = []

        def handler(request):
            paths.append(request.url.path.removeprefix("/api/v1"))
            if request.url.path.endswith("/deployments"):
                return httpx.Response(200, json={"deployments": rows})
            return httpx.Response(200, json=details)

        replies = iter(answers)
        monkeypatch.setattr("builtins.input", lambda prompt="": next(replies))
        with Client("bhk_test", transport=httpx.MockTransport(handler)) as client:
            assert Interactive(client).get_info() is None
        return capsys.readouterr().out, paths

    return run


@pytest.mark.parametrize("answer", ["2", " 2 ", "dep_2"])
def test_choice(run, answer):
    output, paths = run(ROWS, [answer])
    assert paths == ["/deployments", "/deployments/dep_2"]
    assert "1. first (dep_1)" in output
    for line in [
        "Name: second",
        "ID: dep_2",
        "State: offline",
        "Status: active",
        "Runtime: nodejs 24",
        "RAM: 256 MB",
        "CPU: 25%",
        "Storage: 512 MB",
        "URL: https://second.example",
    ]:
        assert line in output.splitlines()
    assert "\033" not in output


@pytest.mark.parametrize("bad", ["0", "3", "-1", "", "nope", "²"])
def test_invalid_choice_asks_again(run, bad):
    output, paths = run(ROWS, [bad, "2"])
    assert "between 1 and 2" in output
    assert paths == ["/deployments", "/deployments/dep_2"]


def test_no_deployments(run):
    output, paths = run([], [])
    assert "no deployments" in output
    assert paths == ["/deployments"]


def test_missing_values(run):
    details = {"id": "dep_1", "name": "first", "startup": None, "domains": {"url": None}}
    output, _ = run(ROWS, ["1"], details)
    lines = output.splitlines()
    for label in ["State", "Status", "Runtime", "RAM", "CPU", "Storage", "URL"]:
        assert f"{label}: -" in lines
