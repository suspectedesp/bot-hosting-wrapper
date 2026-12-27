"""One class per group of API operations. Each method sends one request."""

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any

from .._common import UNSET, Unset, build_path, wait_timeout

if TYPE_CHECKING:
    from .client import AsyncClient


class AsyncResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def _request(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, Any] | None = None,
        body: Mapping[str, Any] | None = None,
        timeout: float | None = None,
        retry: bool = True,
    ) -> dict[str, Any]:
        result: dict[str, Any] = await self._client.request(
            method, path, query=query, body=body, timeout=timeout, retry=retry
        )
        return result


class AsyncAccount(AsyncResource):
    async def get(self) -> dict[str, Any]:
        """Get your profile, credit balance, plan and quota. Scope: account:read."""
        return await self._request("GET", "/account")


class AsyncBackups(AsyncResource):
    async def list(self, id: str) -> dict[str, Any]:
        """List the restore points, newest first, and any running operation. Scope: backups:read."""
        return await self._request("GET", build_path("/deployments/{id}/backups", id=id))

    async def get(self, id: str, backup_id: str) -> dict[str, Any]:
        """Get one restore point. Scope: backups:read."""
        path = build_path("/deployments/{id}/backups/{backup_id}", id=id, backup_id=backup_id)
        return await self._request("GET", path)

    async def restore(
        self,
        id: str,
        backup_id: str,
        *,
        mode: str | Unset = UNSET,
        paths: Sequence[str] | Unset = UNSET,
    ) -> dict[str, Any]:
        """Destructive. Restore a restore point. Scope: backups:write.

        ``mode="replace"`` stops the deployment and puts every file back. ``mode="subfolder"``
        copies the files into ``/restored-<date>/`` instead, and only then may ``paths`` limit
        which ones. Runs in the background: follow it with ``backups.list``.
        """
        path = build_path(
            "/deployments/{id}/backups/{backup_id}/restore", id=id, backup_id=backup_id
        )
        return await self._request("POST", path, body={"mode": mode, "paths": paths})


class AsyncDatabases(AsyncResource):
    async def rotate_password(self, id: str) -> dict[str, Any]:
        """Destructive. Replace a database's password and restart it.

        The old password stops working at once. Returns the new one in full.
        Scope: deployments:read and deployments:write.
        """
        path = build_path("/deployments/{id}/database/password", id=id)
        return await self._request("POST", path)


class AsyncDeployments(AsyncResource):
    async def list(
        self, *, name: str | Unset = UNSET, brief: bool | Unset = UNSET
    ) -> dict[str, Any]:
        """List every deployment you own or that is shared with you. Scope: deployments:read.

        ``name`` keeps those whose name contains it. ``brief=True`` returns only id, name, state,
        status, url, runtime and entry file.
        """
        query = {"name": name, "brief": brief}
        return await self._request("GET", "/deployments", query=query)

    async def get(self, id: str) -> dict[str, Any]:
        """Get one deployment. Scope: deployments:read.

        ``state`` is what it is doing now, ``status`` is the billing lifecycle.
        """
        return await self._request("GET", build_path("/deployments/{id}", id=id))

    async def create(
        self,
        name: str,
        source: str,
        *,
        ram_mb: int | Unset = UNSET,
        cpu_pct: int | Unset = UNSET,
        storage_mb: int | Unset = UNSET,
        project_id: str | Unset = UNSET,
        github_repo: str | Unset = UNSET,
        branch: str | Unset = UNSET,
        template_id: str | Unset = UNSET,
        env: Mapping[str, str] | Unset = UNSET,
        runtime: str | Unset = UNSET,
        runtime_version: str | Unset = UNSET,
    ) -> dict[str, Any]:
        """Create a deployment, or a database. Scope: deployments:write.

        ``source`` is ``blank``, ``github`` or ``template``. A database engine as ``runtime``
        creates a database and needs ``blank``. Without sizes it gets a share of the free pool.

        ``env`` holds variables to set. For a template they fill the ones it declares.
        """
        body = {
            "name": name,
            "source": source,
            "ramMB": ram_mb,
            "cpuPct": cpu_pct,
            "storageMB": storage_mb,
            "projectId": project_id,
            "githubRepo": github_repo,
            "branch": branch,
            "templateId": template_id,
            "env": env if isinstance(env, Unset) else dict(env),
            "runtime": runtime,
            "runtimeVersion": runtime_version,
        }
        return await self._request("POST", "/deployments", body=body)

    async def update(self, id: str, *, name: str | Unset = UNSET) -> dict[str, Any]:
        """Rename a deployment. Scope: deployments:write."""
        path = build_path("/deployments/{id}", id=id)
        return await self._request("PATCH", path, body={"name": name})

    async def delete(self, id: str) -> dict[str, Any]:
        """Destructive. Delete a deployment at once. Scope: deployments:write."""
        return await self._request("DELETE", build_path("/deployments/{id}", id=id))

    async def apply(
        self, id: str, *, restart: bool | Unset = UNSET, wait_seconds: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Make edited files live and report whether it works. Scope: deployments:write.

        Restarts only if the runtime needs it. ``restart`` forces or forbids that.
        """
        return await self._request(
            "POST",
            build_path("/deployments/{id}/apply", id=id),
            body={"restart": restart, "waitSeconds": wait_seconds},
            timeout=wait_timeout(wait_seconds, default=60),
        )

    async def check(
        self,
        id: str,
        *,
        path: str | Unset = UNSET,
        method: str | Unset = UNSET,
        body: str | Unset = UNSET,
    ) -> dict[str, Any]:
        """Request the deployment's public URL and report the answer. Scope: deployments:read.

        ``method`` is the method used on your site, GET by default. The API also has a ``headers``
        parameter, left out here because its format is not documented.
        """
        return await self._request(
            "GET",
            build_path("/deployments/{id}/check", id=id),
            query={"path": path, "method": method, "body": body},
            # A repeated check would repeat the POST or DELETE on the user's site.
            retry=method in (UNSET, "GET"),
        )

    async def command(self, id: str, command: str) -> dict[str, Any]:
        """Write a line to the running process. It is not a shell. Scope: deployments:power."""
        path = build_path("/deployments/{id}/command", id=id)
        return await self._request("POST", path, body={"command": command})

    async def diagnose(self, id: str, *, wait_seconds: int | Unset = UNSET) -> dict[str, Any]:
        """Get state, usage, logs, startup and public URL in one call. Scope: deployments:read."""
        return await self._request(
            "GET",
            build_path("/deployments/{id}/diagnose", id=id),
            query={"waitSeconds": wait_seconds},
            timeout=wait_timeout(wait_seconds),
        )

    async def disable_ai(self, id: str) -> dict[str, Any]:
        """Destructive. Turn AI off and revoke its key. Owner only. Scope: deployments:write."""
        return await self._request("DELETE", build_path("/deployments/{id}/ai", id=id))

    async def enable_ai(
        self,
        id: str,
        *,
        accept_terms: bool,
        model: str | Unset = UNSET,
        cap_tokens: int | Unset = UNSET,
    ) -> dict[str, Any]:
        """Turn AI on, paid with the owner's AI Tokens. Owner only. Scope: deployments:write.

        ``accept_terms=True`` accepts, on behalf of the account owner, the terms of the AI provider
        and of the models used (https://kilo.ai/terms). The key is returned only this once.
        ``cap_tokens`` is the monthly budget, at least 100,000.
        """
        body = {"acceptTerms": accept_terms, "model": model, "capTokens": cap_tokens}
        path = build_path("/deployments/{id}/ai", id=id)
        return await self._request("POST", path, body=body)

    async def enable_domains(self, id: str) -> dict[str, Any]:
        """Assign a subdomain. Safe to call again. Scope: deployments:write."""
        return await self._request("POST", build_path("/deployments/{id}/domains", id=id))

    async def get_ai(self, id: str, *, days: int | Unset = UNSET) -> dict[str, Any]:
        """Get the AI settings, budget, models and usage. Scope: deployments:read."""
        path = build_path("/deployments/{id}/ai", id=id)
        return await self._request("GET", path, query={"days": days})

    async def get_git(self, id: str) -> dict[str, Any]:
        """Get the linked GitHub repository. Scope: deployments:read."""
        return await self._request("GET", build_path("/deployments/{id}/git", id=id))

    async def get_startup(self, id: str) -> dict[str, Any]:
        """Get runtime, version, entry file and start command. Scope: deployments:read."""
        return await self._request("GET", build_path("/deployments/{id}/startup", id=id))

    async def locations(self, id: str, *, wait_seconds: int | Unset = UNSET) -> dict[str, Any]:
        """Get where it runs, where it can move and any running move. Scope: deployments:read.

        ``wait_seconds`` waits up to that long for a running move to end. Owner only.
        """
        return await self._request(
            "GET",
            build_path("/deployments/{id}/locations", id=id),
            query={"waitSeconds": wait_seconds},
            timeout=wait_timeout(wait_seconds),
        )

    async def logs(
        self, id: str, *, size: int | Unset = UNSET, wait_seconds: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Read the last console lines, 100 by default and 500 at most. Scope: deployments:read.

        ``wait_seconds`` waits up to that long for a build or start to settle before reading.
        """
        return await self._request(
            "GET",
            build_path("/deployments/{id}/logs", id=id),
            query={"size": size, "waitSeconds": wait_seconds},
            timeout=wait_timeout(wait_seconds),
        )

    async def move(self, id: str, to_project_id: str) -> dict[str, Any]:
        """Move a deployment to another of your projects. Scope: deployments:write."""
        path = build_path("/deployments/{id}/move", id=id)
        return await self._request("POST", path, body={"toProjectId": to_project_id})

    async def power(
        self, id: str, action: str, *, wait_seconds: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Send ``start``, ``stop``, ``restart`` or ``kill``. Scope: deployments:power.

        A start or restart waits 20 seconds by default and returns the console output. ``ok`` only
        means that the signal was accepted, so read the output to see if the app came up.
        """
        return await self._request(
            "POST",
            build_path("/deployments/{id}/power", id=id),
            body={"action": action, "waitSeconds": wait_seconds},
            timeout=wait_timeout(wait_seconds, default=60),
        )

    async def relocate(self, id: str, location: str) -> dict[str, Any]:
        """Destructive. Move a deployment to another node. Scope: deployments:write.

        It is offline for a short time, and its IP address and SFTP host change. ``location`` is a
        ``key`` from ``deployments.locations``. Paid plans, owner only, once per hour.
        """
        path = build_path("/deployments/{id}/relocate", id=id)
        return await self._request("POST", path, body={"location": location})

    async def remove_custom_domain(self, id: str) -> dict[str, Any]:
        """Detach the custom domain. Scope: deployments:write."""
        path = build_path("/deployments/{id}/domains/custom", id=id)
        return await self._request("DELETE", path)

    async def remove_slug(self, id: str) -> dict[str, Any]:
        """Remove the subdomain alias. Scope: deployments:write."""
        path = build_path("/deployments/{id}/domains/slug", id=id)
        return await self._request("DELETE", path)

    async def resize(self, id: str, ram_mb: int, cpu_pct: int, storage_mb: int) -> dict[str, Any]:
        """Change RAM, CPU and storage. The deployment restarts. Scope: deployments:write."""
        body = {"ramMB": ram_mb, "cpuPct": cpu_pct, "storageMB": storage_mb}
        path = build_path("/deployments/{id}/resize", id=id)
        return await self._request("PATCH", path, body=body)

    async def resources(self, id: str) -> dict[str, Any]:
        """Get live CPU, memory, disk, network and uptime, in bytes. Scope: deployments:read."""
        return await self._request("GET", build_path("/deployments/{id}/resources", id=id))

    async def rotate_ai_key(self, id: str) -> dict[str, Any]:
        """Destructive. Replace the AI key. The old one stops at once. Scope: deployments:write.

        Restart the deployment afterwards. The new key is returned only this once. Owner only.
        """
        return await self._request("POST", build_path("/deployments/{id}/ai/key", id=id))

    async def search_logs(
        self, id: str, pattern: str, *, lines: int | Unset = UNSET, context: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Search older console lines for a word or regular expression. Scope: deployments:read.

        ``lines`` is how far back to look, at least 100. ``context`` is how many lines to return
        around each hit.
        """
        query = {"pattern": pattern, "lines": lines, "context": context}
        path = build_path("/deployments/{id}/logs/search", id=id)
        return await self._request("GET", path, query=query)

    async def set_auto_pull(self, id: str, auto_pull: bool) -> dict[str, Any]:
        """Pull the linked repository on every restart, or stop that. Scope: deployments:write."""
        path = build_path("/deployments/{id}/git", id=id)
        return await self._request("PATCH", path, body={"autoPull": auto_pull})

    async def set_custom_domain(self, id: str, domain: str) -> dict[str, Any]:
        """Attach a custom domain and get its DNS token. Scope: deployments:write."""
        path = build_path("/deployments/{id}/domains/custom", id=id)
        return await self._request("PATCH", path, body={"domain": domain})

    async def set_slug(self, id: str, slug: str) -> dict[str, Any]:
        """Set the subdomain alias. Scope: deployments:write."""
        path = build_path("/deployments/{id}/domains/slug", id=id)
        return await self._request("PATCH", path, body={"slug": slug})

    async def sftp(self, id: str) -> dict[str, Any]:
        """Get the SFTP host, port, username and current password in full.

        ``password`` is None if none was generated yet, which is done in the dashboard.
        Scope: deployments:read and deployments:write.
        """
        return await self._request("GET", build_path("/deployments/{id}/sftp", id=id))

    async def shell(
        self,
        id: str,
        command: str,
        *,
        cwd: str | Unset = UNSET,
        timeout: int | Unset = UNSET,
        max_chars: int | Unset = UNSET,
    ) -> dict[str, Any]:
        """Destructive. Run a shell command in the container. Scope: deployments:shell.

        Returns the exit code and output. ``timeout`` is in seconds, 90 by default, and the API
        cuts the request after about 100. ``max_chars`` is at least 500. Limited to 30 commands per
        minute.
        """
        return await self._request(
            "POST",
            build_path("/deployments/{id}/shell", id=id),
            body={"command": command, "cwd": cwd, "timeout": timeout, "maxChars": max_chars},
            timeout=120,
        )

    async def sync(
        self, id: str, *, repo: str | Unset = UNSET, branch: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Pull the latest code from GitHub. Restarts if running. Scope: deployments:write.

        ``repo`` and ``branch`` switch the deployment to another source first.
        """
        path = build_path("/deployments/{id}/sync", id=id)
        return await self._request("POST", path, body={"repo": repo, "branch": branch})

    async def update_ai(
        self, id: str, *, model: str | Unset = UNSET, cap_tokens: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Change the AI model or monthly budget. Owner only. Scope: deployments:write.

        ``cap_tokens`` is at least 100,000.
        """
        path = build_path("/deployments/{id}/ai", id=id)
        body = {"model": model, "capTokens": cap_tokens}
        return await self._request("PATCH", path, body=body)

    async def update_startup(
        self,
        id: str,
        *,
        runtime: str | Unset = UNSET,
        runtime_version: str | Unset = UNSET,
        entry_file: str | Unset = UNSET,
        start_command: str | None | Unset = UNSET,
        kind: str | Unset = UNSET,
        engine: str | Unset = UNSET,
        wipe_files: bool | Unset = UNSET,
    ) -> dict[str, Any]:
        """Change runtime, version, entry file or start command. Scope: deployments:write.

        ``start_command=None`` goes back to the runtime's default. Changing the type, for example
        from ``nodejs`` to ``static``, deletes every file, and the API then requires
        ``wipe_files=True``. This library never sets that for you.
        """
        body = {
            "runtime": runtime,
            "runtimeVersion": runtime_version,
            "entryFile": entry_file,
            "startCommand": start_command,
            "kind": kind,
            "engine": engine,
            "wipeFiles": wipe_files,
        }
        path = build_path("/deployments/{id}/startup", id=id)
        return await self._request("PATCH", path, body=body)

    async def verify_custom_domain(self, id: str) -> dict[str, Any]:
        """Check the DNS of the attached custom domain. Scope: deployments:write."""
        path = build_path("/deployments/{id}/domains/custom/verify", id=id)
        return await self._request("POST", path)


class AsyncEnv(AsyncResource):
    async def list(self, id: str) -> dict[str, Any]:
        """List the environment variables. Secret values are hidden. Scope: env:read."""
        return await self._request("GET", build_path("/deployments/{id}/env", id=id))

    async def update(
        self,
        id: str,
        key: str,
        *,
        new_key: str | Unset = UNSET,
        value: str | Unset = UNSET,
        secret: bool | Unset = UNSET,
    ) -> dict[str, Any]:
        """Rename a variable, or change its value or secret flag. Scope: env:write.

        Applies on the next restart.
        """
        path = build_path("/deployments/{id}/env/{key}", id=id, key=key)
        body = {"newKey": new_key, "value": value, "secret": secret}
        return await self._request("PATCH", path, body=body)

    async def delete(self, id: str, key: str) -> dict[str, Any]:
        """Destructive. Delete a variable. Applies on the next restart. Scope: env:write."""
        path = build_path("/deployments/{id}/env/{key}", id=id, key=key)
        return await self._request("DELETE", path)

    async def audit(self, id: str) -> dict[str, Any]:
        """Compare the variables that are set with those the code reads. Scope: env:read."""
        return await self._request("GET", build_path("/deployments/{id}/env/audit", id=id))

    async def set(
        self, id: str, key: str, value: str, *, secret: bool | Unset = UNSET
    ) -> dict[str, Any]:
        """Create or change a variable. Applies on the next restart. Scope: env:write."""
        path = build_path("/deployments/{id}/env", id=id)
        body = {"key": key, "value": value, "secret": secret}
        return await self._request("POST", path, body=body)


class AsyncFiles(AsyncResource):
    async def list(self, id: str, *, path: str | Unset = UNSET) -> dict[str, Any]:
        """List a directory. Scope: files:read."""
        url = build_path("/deployments/{id}/files", id=id)
        return await self._request("GET", url, query={"path": path})

    async def delete(
        self, id: str, files: Sequence[str], *, root: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Destructive. Delete files or folders. Scope: files:write.

        Deleted files can be restored with ``files.restore``, deleted folders cannot.
        """
        url = build_path("/deployments/{id}/files/delete", id=id)
        return await self._request("POST", url, body={"root": root, "files": files})

    async def chmod(
        self, id: str, file: str, mode: str, *, root: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Change a file's mode, for example ``"0755"``. Scope: files:write."""
        url = build_path("/deployments/{id}/files/chmod", id=id)
        body = {"root": root, "file": file, "mode": mode}
        return await self._request("POST", url, body=body)

    async def compress(
        self, id: str, files: Sequence[str], *, root: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Pack files into a new archive. Scope: files:write."""
        url = build_path("/deployments/{id}/files/compress", id=id)
        return await self._request("POST", url, body={"root": root, "files": files})

    async def copy(self, id: str, location: str) -> dict[str, Any]:
        """Duplicate a file in place, with " copy" added to its name. Scope: files:write."""
        url = build_path("/deployments/{id}/files/copy", id=id)
        return await self._request("POST", url, body={"location": location})

    async def decompress(
        self,
        id: str,
        file: str,
        *,
        root: str | Unset = UNSET,
        remove_archive: bool | Unset = UNSET,
    ) -> dict[str, Any]:
        """Unpack an archive in place, optionally deleting it after. Scope: files:write."""
        url = build_path("/deployments/{id}/files/decompress", id=id)
        body = {"root": root, "file": file, "removeArchive": remove_archive}
        return await self._request("POST", url, body=body)

    async def download_url(self, id: str, path: str) -> dict[str, Any]:
        """Get a signed URL that downloads a file once. Scope: files:read."""
        url = build_path("/deployments/{id}/files/download-url", id=id)
        return await self._request("GET", url, query={"path": path})

    async def edit(
        self,
        id: str,
        path: str,
        old_string: str,
        new_string: str,
        *,
        replace_all: bool | Unset = UNSET,
    ) -> dict[str, Any]:
        """Replace a piece of text in a file. Scope: files:write.

        ``old_string`` must occur exactly once unless ``replace_all`` is True.
        """
        url = build_path("/deployments/{id}/files/edit", id=id)
        body = {
            "path": path,
            "oldString": old_string,
            "newString": new_string,
            "replaceAll": replace_all,
        }
        return await self._request("POST", url, body=body)

    async def edit_many(
        self, id: str, path: str, edits: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any]:
        """Make several edits to one file, all or none. Scope: files:write.

        Each edit uses the API's own names: ``oldString``, ``newString`` and, if needed,
        ``replaceAll``.
        """
        url = build_path("/deployments/{id}/files/editMany", id=id)
        return await self._request("POST", url, body={"path": path, "edits": edits})

    async def history(self, id: str, path: str) -> dict[str, Any]:
        """List the saved versions of a file, newest first. Scope: files:read.

        Only changes made through the API are saved, not those made over SFTP or by the app.
        """
        url = build_path("/deployments/{id}/files/history", id=id)
        return await self._request("GET", url, query={"path": path})

    async def index(
        self,
        id: str,
        *,
        path: str | Unset = UNSET,
        ignore: Sequence[str] | Unset = UNSET,
        hash_max_bytes: int | Unset = UNSET,
        digest: str | Unset = UNSET,
    ) -> dict[str, Any]:
        """List every file with size, time and hash, for sync tools. Scope: files:read.

        ``ignore`` takes gitignore patterns. With the ``digest`` of an earlier listing, an
        unchanged tree returns ``unchanged`` and no entries.
        """
        url = build_path("/deployments/{id}/files/index", id=id)
        body = {"path": path, "ignore": ignore, "hashMaxBytes": hash_max_bytes, "digest": digest}
        return await self._request("POST", url, body=body)

    async def mkdir(self, id: str, name: str, *, root: str | Unset = UNSET) -> dict[str, Any]:
        """Create an empty folder. Scope: files:write."""
        url = build_path("/deployments/{id}/files/folder", id=id)
        return await self._request("POST", url, body={"root": root, "name": name})

    async def move(self, id: str, files: Sequence[str], to: str) -> dict[str, Any]:
        """Move files or folders into a directory. Never overwrites. Scope: files:write."""
        url = build_path("/deployments/{id}/files/move", id=id)
        return await self._request("POST", url, body={"files": files, "to": to})

    async def outline(self, id: str, *, path: str | Unset = UNSET) -> dict[str, Any]:
        """List functions, classes and routes of a file or folder. Scope: files:read."""
        url = build_path("/deployments/{id}/files/outline", id=id)
        return await self._request("GET", url, query={"path": path})

    async def read(
        self, id: str, path: str, *, offset: int | Unset = UNSET, limit: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Read a file, 400 lines by default. ``offset`` starts at 0. Scope: files:read."""
        url = build_path("/deployments/{id}/files/content", id=id)
        query = {"path": path, "offset": offset, "limit": limit}
        return await self._request("GET", url, query=query)

    async def read_many(
        self, id: str, paths: Sequence[str], *, max_bytes: int | Unset = UNSET
    ) -> dict[str, Any]:
        """Read several files. Scope: files:read.

        ``max_bytes`` is the total for all of them, at least 1000.
        """
        url = build_path("/deployments/{id}/files/read-many", id=id)
        return await self._request("POST", url, body={"paths": paths, "maxBytes": max_bytes})

    async def rename(
        self, id: str, source: str, destination: str, *, root: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Rename or move a file or folder. Both paths start at ``root``. Scope: files:write."""
        url = build_path("/deployments/{id}/files/rename", id=id)
        body = {"root": root, "from": source, "to": destination}
        return await self._request("POST", url, body=body)

    async def restore(self, id: str, path: str, version_id: str) -> dict[str, Any]:
        """Destructive. Put a file back to a version from ``files.history``. Scope: files:write."""
        url = build_path("/deployments/{id}/files/restore", id=id)
        body = {"path": path, "versionId": version_id}
        return await self._request("POST", url, body=body)

    async def search(
        self,
        id: str,
        query: str,
        *,
        regex: bool | Unset = UNSET,
        case_sensitive: bool | Unset = UNSET,
        path: str | Unset = UNSET,
        glob: str | Unset = UNSET,
        max_results: int | Unset = UNSET,
    ) -> dict[str, Any]:
        """Search the text of the files, like grep. Scope: files:read.

        With ``regex=True`` the query is a JavaScript regular expression.
        """
        url = build_path("/deployments/{id}/files/search", id=id)
        params = {
            "query": query,
            "regex": regex,
            "caseSensitive": case_sensitive,
            "path": path,
            "glob": glob,
            "maxResults": max_results,
        }
        return await self._request("GET", url, query=params)

    async def tree(
        self,
        id: str,
        *,
        path: str | Unset = UNSET,
        depth: int | Unset = UNSET,
        include_vendor: bool | Unset = UNSET,
        max_entries: int | Unset = UNSET,
    ) -> dict[str, Any]:
        """Get the folder structure with sizes. Scope: files:read.

        Folders such as ``node_modules`` stay closed unless ``include_vendor`` is True.
        """
        url = build_path("/deployments/{id}/files/tree", id=id)
        query = {
            "path": path,
            "depth": depth,
            "includeVendor": include_vendor,
            "maxEntries": max_entries,
        }
        return await self._request("GET", url, query=query)

    async def upload_url(self, id: str, *, path: str | Unset = UNSET) -> dict[str, Any]:
        """Get a signed URL that accepts one upload within 15 minutes. Scope: files:write.

        Send a multipart form with one or more ``files`` parts to it.
        """
        url = build_path("/deployments/{id}/files/upload-url", id=id)
        return await self._request("POST", url, body={"path": path})

    async def write(
        self, id: str, path: str, content: str, *, mode: str | Unset = UNSET
    ) -> dict[str, Any]:
        """Create or overwrite a text file. ``mode="append"`` adds to it. Scope: files:write."""
        url = build_path("/deployments/{id}/files/content", id=id)
        body = {"path": path, "content": content, "mode": mode}
        return await self._request("POST", url, body=body)

    async def write_many(self, id: str, files: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        """Create or overwrite several files, 5 MB in total. Scope: files:write.

        Each file has ``path``, ``content`` and optionally ``mode``. If one fails, the call stops
        and reports which were written.
        """
        url = build_path("/deployments/{id}/files/writeMany", id=id)
        return await self._request("POST", url, body={"files": files})


class AsyncPackages(AsyncResource):
    async def list(self, id: str, manager: str) -> dict[str, Any]:
        """List the packages in the ``npm`` or ``pip`` manifest. Scope: packages:read."""
        path = build_path("/deployments/{id}/packages", id=id)
        return await self._request("GET", path, query={"manager": manager})

    async def add(
        self,
        id: str,
        manager: str,
        name: str,
        *,
        spec: str | Unset = UNSET,
        dev: bool | Unset = UNSET,
    ) -> dict[str, Any]:
        """Add or update a package in the manifest. Scope: packages:write.

        ``spec`` is a version range. Without it the current version is pinned.
        """
        path = build_path("/deployments/{id}/packages", id=id)
        body = {"manager": manager, "name": name, "spec": spec, "dev": dev}
        return await self._request("POST", path, body=body)

    async def remove(self, id: str, manager: str, name: str) -> dict[str, Any]:
        """Remove a package from the manifest. Scope: packages:write."""
        path = build_path("/deployments/{id}/packages/remove", id=id)
        return await self._request("POST", path, body={"manager": manager, "name": name})


class AsyncProjects(AsyncResource):
    async def list(self) -> dict[str, Any]:
        """List the projects you own or work on. Scope: projects:read."""
        return await self._request("GET", "/projects")

    async def create(self, name: str) -> dict[str, Any]:
        """Create a project. Scope: projects:write."""
        return await self._request("POST", "/projects", body={"name": name})

    async def delete(self, id: str) -> dict[str, Any]:
        """Destructive. Delete a project and all its deployments. Scope: projects:write."""
        return await self._request("DELETE", build_path("/projects/{id}", id=id))


class AsyncRuntimes(AsyncResource):
    async def list(self) -> dict[str, Any]:
        """List runtimes, services and databases with versions. Scope: deployments:read."""
        return await self._request("GET", "/runtimes")


class AsyncDocs(AsyncResource):
    async def get(self, slug: str) -> dict[str, Any]:
        """Read a documentation page, by a slug from ``docs.search``. Scope: docs:read."""
        return await self._request("GET", build_path("/docs/{slug}", slug=slug))

    async def search(self, query: str, *, limit: int | Unset = UNSET) -> dict[str, Any]:
        """Search the bot-hosting.net documentation with a question. Scope: docs:read."""
        params = {"query": query, "limit": limit}
        return await self._request("GET", "/docs/search", query=params)


class AsyncTemplates(AsyncResource):
    async def list(
        self,
        *,
        sort: str | Unset = UNSET,
        category: str | Unset = UNSET,
        q: str | Unset = UNSET,
        official: bool | Unset = UNSET,
        page: int | Unset = UNSET,
        per_page: int | Unset = UNSET,
    ) -> dict[str, Any]:
        """Browse the public templates. Scope: templates:read.

        ``sort`` is ``trending``, ``deployed``, ``rated`` or ``newest``. ``q`` is a search text.
        """
        query = {
            "sort": sort,
            "category": category,
            "q": q,
            "official": official,
            "page": page,
            "perPage": per_page,
        }
        return await self._request("GET", "/templates", query=query)

    async def get(self, slug: str) -> dict[str, Any]:
        """Get one template by its slug. Scope: templates:read."""
        return await self._request("GET", build_path("/templates/{slug}", slug=slug))
