"""A small console view of your deployments."""

import sys
from typing import Any

from ._sync.client import Client


class Interactive:
    """Shows deployments in the console and asks which one to look at."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def get_info(self) -> None:
        """List your deployments, ask for one and print its details.

        Scope: deployments:read.
        """
        deployments = self._client.deployments.list(brief=True)["deployments"]
        if not deployments:
            print("There are no deployments on this account.")
            return

        print("Available deployments:")
        for number, deployment in enumerate(deployments, start=1):
            print(f"{number}. {deployment['name']} ({deployment['id']})")

        details = self._client.deployments.get(_choose([row["id"] for row in deployments]))
        _clear()
        _show(details)


def _choose(ids: list[str]) -> str:
    print("Select a number or an ID:")
    while True:
        answer = input("[>] ").strip()
        if answer in ids:
            return answer
        if answer.isdecimal() and 1 <= int(answer) <= len(ids):
            return ids[int(answer) - 1]
        print(f"Enter a number between 1 and {len(ids)}, or an ID from the list.")


def _clear() -> None:
    if sys.stdout.isatty():
        print("\033[H\033[J", end="")


def _show(deployment: dict[str, Any]) -> None:
    resources = deployment.get("resources") or {}
    startup = deployment.get("startup") or {}
    domains = deployment.get("domains") or {}
    runtime = " ".join(
        part for part in (startup.get("runtime"), startup.get("runtimeVersion")) if part
    )
    _print_line("Name", deployment.get("name"))
    _print_line("ID", deployment.get("id"))
    _print_line("State", deployment.get("state"))
    _print_line("Status", deployment.get("status"))
    _print_line("Runtime", runtime or None)
    _print_line("RAM", resources.get("ramMB"), " MB")
    _print_line("CPU", resources.get("cpuPercent"), "%")
    _print_line("Storage", resources.get("storageMB"), " MB")
    _print_line("URL", domains.get("url"))


def _print_line(label: str, value: object, unit: str = "") -> None:
    print(f"{label}: -" if value is None else f"{label}: {value}{unit}")
