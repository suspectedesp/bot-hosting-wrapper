# Bot Hosting Wrapper
[![PyPI Downloads](https://static.pepy.tech/badge/bot-hosting-wrapper)](https://pepy.tech/projects/bot-hosting-wrapper)

A simple yet powerful Python wrapper for bot-hosting.net's API 

# 🚀Information
Version 2.0 uses bot-hosting.net's official [REST API](https://bot-hosting.net/api), which is in public beta, so endpoints and responses may still change. It no longer has to run on bot-hosting.net's nodes.

⚠️ Important: Version 1.x no longer works, because the endpoints it used were removed and the old panel shuts down on January 1st, 2027. See [Upgrading from 1.x](#upgrading-from-1x).

This is maintained by @suspectedesp on Github

## Table of Contents
*Note: This navigation may only work on [Github](https://github.com/suspectedesp/bot-hosting-wrapper/)
- [Installation](#installation)
- [Usage](#usage)
- [Upgrading from 1.x](#upgrading-from-1x)
- [Change Log](#changelog)
- [Wiki](#wiki)
- [License](#license)
- [Contribution](#contributing)
- [Credits](#credits)

## Installation
Needs Python 3.11 or newer.
```txt
pip install bot_hosting_wrapper
```
## Usage
### Creating an API key
- Login to your account and open the [developer settings](https://bot-hosting.net/dash/developer)
- Create a key in the API keys tab and tick only the scopes you need. The examples below need `account:read` and `deployments:read`
- Copy the key right away, it is shown only once
- Set it as the environment variable `BOT_HOSTING_API_KEY`, or pass it with `Client("bhk_...")`

Treat the key like a password: never commit it or post it in public. If it leaks, revoke it at once.

### Example
```python
from bot_hosting_wrapper import BotHostingError, Client

with Client() as client:
    try:
        print(client.account.get()["username"])
        for deployment in client.deployments.list()["deployments"]:
            print(deployment["name"], deployment["state"], deployment["id"])
    except BotHostingError as error:
        print("Something went wrong:", error)
```
`AsyncClient` has the same methods for use with `async with` and `await`. Every method returns the API's JSON answer as a dictionary, and the [API reference](https://bot-hosting.net/api) lists all operations. In Python their names use underscores, so `deployments.getStartup` is `client.deployments.get_startup(id)`.

⚠️ Every call acts on your real deployments and nothing asks for confirmation. Methods that can delete or replace something start with "Destructive." in their description.

More examples are in [EXAMPLES.py](https://github.com/suspectedesp/bot-hosting-wrapper/blob/main/EXAMPLES.py).

## Upgrading from 1.x
You need an API key instead of the old Auth ID, and the new deployment IDs instead of the old server IDs. Errors are now raised as exceptions instead of being returned.

| 1.x | 2.0 |
|---|---|
| `Account.about`, `Account.id_check`, `Panel.check_account` | `client.account.get()`, a wrong key raises `AuthenticationError` |
| `Account.coins_amount` | `client.account.get()["creditsCents"]`, which are credits and not coins |
| `Account.sftp_pass` | `client.deployments.sftp(id)` shows the current password. A new one can only be created in the dashboard |
| `Server.show`, `Panel.get_serverlist` | `client.deployments.list()` |
| `Server.get_info` | `client.deployments.get(id)` |
| `Server.delete` | `client.deployments.delete(id)` |
| `Server.change_language` | `client.deployments.update_startup(id, runtime="python")`. If the change would delete your files, it also needs `wipe_files=True` |
| `Panel.get_server_uuid`, `get_server_identifier`, `get_server_name` | `client.deployments.list(name="my-bot")`, there is only one ID now |
| `Panel.get_directory` | `client.files.list(id, path="/")` |
| `Panel.get_server_resources` | `client.deployments.resources(id)` |
| `Panel.check_permissions` | the `owned` and `shared` fields of a deployment |
| `Interactive(auth_id)` | `Interactive(client)` |
| `Account.affiliate_data`, `Account.claimable`, `Panel` 2FA functions, `get_auth_id_sync`, `get_auth_id_async` | removed, the API has no equivalent |

## Changelog
📢 Stay up to date with the latest changes! Find the latest release notes under the [Releases tab](https://github.com/suspectedesp/bot-hosting-wrapper/releases).

## Wiki
Need function documentation, known issues or coding usage? Check out the wiki under the [Wiki tab](https://github.com/suspectedesp/bot-hosting-wrapper/wiki)

## License
The Unlicense

This is free and unencumbered software released into the public domain.

Anyone is free to copy, modify, publish, use, compile, sell, or
distribute this software, either in source code form or as a compiled
binary, for any purpose, commercial or non-commercial, and by any
means.

In jurisdictions that recognize copyright laws, the author or authors
of this software dedicate any and all copyright interest in the
software to the public domain. We make this dedication for the benefit
of the public at large and to the detriment of our heirs and
successors. We intend this dedication to be an overt act of
relinquishment in perpetuity of all present and future rights to this
software under copyright law.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
IN NO EVENT SHALL THE AUTHORS BE LIABLE FOR ANY CLAIM, DAMAGES OR
OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
OTHER DEALINGS IN THE SOFTWARE.

For more information, please refer to <https://unlicense.org>

## Contributing
- Follow these simple steps for contributing via [Github](https://github.com/suspectedesp/bot-hosting-wrapper)
- Fork the repository.
- Create a new branch: git checkout -b feature/my-feature.
- Commit your changes: git commit -am 'Add my feature'.
- Push to the branch: git push origin feature/my-feature.
- Submit a pull request.

## 💖Credits
Many thanks to:
- @mathiasDPX for giving me some ideas and remaking the code
- @pondwader for letting me upload this
- @Aidan-The-Dev for the useful PR

Thank you all! Your contributions mean a lot, I appreciate it <3
