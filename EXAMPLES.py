"""Examples for bot_hosting_wrapper. They only read, so nothing on your account changes.

Create an API key at https://bot-hosting.net/dash/developer with the scopes account:read and
deployments:read, and set it as the environment variable BOT_HOSTING_API_KEY.
"""

import asyncio

from bot_hosting_wrapper import (
    AsyncClient,
    Client,
    Interactive,
    PermissionDeniedError,
    RateLimitError,
)


def show_account(client: Client) -> None:
    account = client.account.get()
    print(f"{account['username']} has {account['creditsCents'] / 100:.2f} in credits")


def show_deployments(client: Client) -> None:
    for deployment in client.deployments.list()["deployments"]:
        print(f"{deployment['name']}: {deployment['state']} ({deployment['id']})")


def show_logs(client: Client) -> None:
    for deployment in client.deployments.list(brief=True)["deployments"]:
        logs = client.deployments.logs(deployment["id"], size=5)
        print(f"Last lines of {deployment['name']}:")
        print("\n".join(logs["lines"]))


def handle_errors(client: Client) -> None:
    try:
        client.deployments.list()
    except PermissionDeniedError as error:
        print(f"The key lacks a scope: {error.message}")
    except RateLimitError as error:
        print(f"Too many requests, try again in {error.retry_after} seconds")
    else:
        print(f"{client.rate_limit_remaining} requests left in this minute")


async def show_usage() -> None:
    async with AsyncClient() as client:
        deployments = (await client.deployments.list(brief=True))["deployments"]
        usage = await asyncio.gather(
            *(client.deployments.resources(deployment["id"]) for deployment in deployments)
        )
        for deployment, resources in zip(deployments, usage, strict=True):
            print(f"{deployment['name']}: {resources['cpu']['usedPercent']}% CPU")


if __name__ == "__main__":
    with Client() as client:
        show_account(client)
        show_deployments(client)
        show_logs(client)
        handle_errors(client)
        Interactive(client).get_info()
    asyncio.run(show_usage())
