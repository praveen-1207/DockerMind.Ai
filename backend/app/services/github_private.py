"""Read a bounded immutable snapshot through GitHub's REST API. No Git or signed redirects."""
import asyncio
import base64
import json
import logging
import re
import time
import zipfile
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import httpx
import jwt
from starlette.concurrency import run_in_threadpool

from backend.app.core.private_access import AppSettings, Grant
from backend.app.services.verification_service import validate_and_extract_zip


API = "https://api.github.com"
OAUTH = "https://github.com/login/oauth/access_token"
MAX_BLOBS = 80
MAX_BYTES = 5 * 1024**2
MAX_BLOB = 1024**2
_private_request = ContextVar("private_request", default=False)


def _public_http_record(record):
    return not _private_request.get()


# HTTPX logs URLs at INFO. Never record private owner, branch or object identifiers.
for name in ("httpx", "httpcore.http11", "httpcore.http2", "httpcore.connection", "httpcore.proxy"):
    logging.getLogger(name).addFilter(_public_http_record)


class ImportDenied(Exception):
    """Never pass an upstream error, URL or response body to the caller."""


def require(condition):
    if not condition:
        raise ImportDenied()


def object_id(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{40}", value))
    return value


async def request(client, method, url, token=None, **kwargs):
    headers = {"Accept": "application/json" if url == OAUTH else "application/vnd.github+json", "Accept-Encoding": "identity"}
    if token:
        headers["Authorization"] = "Bearer " + token
    async with client.stream(method, url, headers=headers, **kwargs) as response:
        require(response.status_code in (200, 201, 204))
        if response.status_code == 204:
            return {}
        content = bytearray()
        async for chunk in response.aiter_bytes(65536):
            require(len(content) + len(chunk) <= 2 * MAX_BLOB)
            content.extend(chunk)
        result = json.loads(content)
        require(isinstance(result, dict))
        return result


async def revoke(client, app, user_token, installation_token):
    for token, url, params in [
        (installation_token, API + "/installation/token", {"token": installation_token}),
        (user_token, API + f"/applications/{app.client_id}/token",
         {"auth": (app.client_id, app.client_secret.get_secret_value()), "json": {"access_token": user_token}}),
    ]:
        if token:
            try:
                async with asyncio.timeout(3):
                    await request(client, "DELETE", url, **params)
            except Exception:
                logging.warning("GitHub token revocation unconfirmed. Check app access.")


async def download_tree(client, token, base, commit, destination):
    result = await request(client, "GET", f"{base}/git/commits/{commit}", token)
    require(result["sha"] == commit)
    tree = object_id(result["tree"]["sha"])
    listing = await request(client, "GET", f"{base}/git/trees/{tree}?recursive=1", token)
    require(listing["sha"] == tree and listing["truncated"] is False)
    require(0 < len(listing["tree"]) <= 500)
    files = []
    total = 0
    for entry in listing["tree"]:
        if entry["type"] == "tree" and entry["mode"] == "040000":
            continue
        require(entry["type"] == "blob" and entry["mode"] in ("100644", "100755"))
        name = entry["path"]
        require(isinstance(name, str) and len(name) <= 230 and "\\" not in name
                and not any(p.lower() in {"", ".", "..", ".git", ".gitmodules"} for p in name.split("/")))
        size = entry["size"]
        require(type(size) is int and 0 <= size <= MAX_BLOB)
        total += size
        require(total <= MAX_BYTES and len(files) < MAX_BLOBS)
        files.append((name, size, object_id(entry["sha"])))
    require(files)
    archive = destination.parent / "private-snapshot.zip"
    try:
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_STORED) as output:
            for name, size, sha in files:
                blob = await request(client, "GET", f"{base}/git/blobs/{sha}", token)
                require(blob["sha"] == sha and blob["encoding"] == "base64" and blob["size"] == size)
                data = base64.b64decode("".join(blob["content"].split()), validate=True)
                require(len(data) == size and not data.startswith(b"version https://git-lfs.github.com/spec/"))
                output.writestr("snapshot/" + name, data)
        ok, _, _, _ = await run_in_threadpool(validate_and_extract_zip, archive, destination)
        require(ok)
    finally:
        archive.unlink(missing_ok=True)


async def import_snapshot(app: AppSettings, grant: Grant, code: str, verifier: str,
                          destination: Path, *, transport=None) -> str:
    """Both user and selected installation must independently authorize the same repo."""
    marker = _private_request.set(True)
    user_token = installation_token = None
    try:
        async with httpx.AsyncClient(transport=transport, trust_env=False, follow_redirects=False,
                                     timeout=8.0) as client:
            try:
                async with asyncio.timeout(45):
                    auth = await request(client, "POST", OAUTH, data={
                        "client_id": app.client_id, "client_secret": app.client_secret.get_secret_value(),
                        "code": code, "redirect_uri": app.callback, "code_verifier": verifier,
                    })
                    user_token = auth.pop("access_token")
                    # Never use or persist a refresh token. Each import needs fresh authorization.
                    auth.pop("refresh_token", None)
                    require(isinstance(user_token, str) and user_token and 60 < auth["expires_in"] <= 28800)
                    user = await request(client, "GET", API + "/user", user_token)
                    require(user["id"] == grant.github_user_id)
                    base = API + f"/repos/{grant.owner}/{grant.repository}"
                    repo = await request(client, "GET", base, user_token)
                    require(repo["id"] == grant.repository_id and repo["private"] is True
                            and repo["owner"]["id"] == grant.organization_id
                            and repo["owner"]["type"] == "Organization"
                            and repo["full_name"].casefold() == f"{grant.owner}/{grant.repository}".casefold()
                            and 0 <= repo["size"] <= MAX_BYTES // 1024)
                    branch = repo["default_branch"]
                    require(re.fullmatch(r"[A-Za-z0-9_./-]{1,200}", branch)
                            and not any(p in {"", ".", ".."} for p in branch.split("/")))
                    ref_url = base + "/git/ref/heads/" + quote(branch, safe="/")
                    ref = await request(client, "GET", ref_url, user_token)
                    require(ref["ref"] == "refs/heads/" + branch and ref["object"]["type"] == "commit")
                    commit = object_id(ref["object"]["sha"])

                    now = int(time.time())
                    app_jwt = jwt.encode({"iat": now - 60, "exp": now + 480, "iss": app.client_id},
                                         app.private_key.get_secret_value(), algorithm="RS256")
                    installation = await request(client, "GET", base + "/installation", app_jwt)
                    require(installation["id"] == grant.installation_id and installation["app_id"] == app.app_id
                            and installation["account"]["id"] == grant.organization_id
                            and installation["target_type"] == "Organization"
                            and installation["repository_selection"] == "selected"
                            and installation["suspended_at"] is None)
                    permissions = installation["permissions"]
                    require(permissions.get("contents") == "read"
                            and all(k in {"contents", "metadata"} and v == "read" for k, v in permissions.items()))
                    issued = await request(client, "POST", API + f"/app/installations/{grant.installation_id}/access_tokens",
                                           app_jwt, json={"repository_ids": [grant.repository_id],
                                                          "permissions": {"contents": "read"}})
                    installation_token = issued["token"]
                    expires = datetime.fromisoformat(issued["expires_at"])
                    require(isinstance(installation_token, str) and installation_token
                            and expires.tzinfo and 60 < expires.timestamp() - time.time() <= 3660)
                    require(issued["permissions"].get("contents") == "read"
                            and all(k in {"contents", "metadata"} and v == "read"
                                    for k, v in issued["permissions"].items()))
                    selected = await request(client, "GET", API + "/installation/repositories", installation_token)
                    require(selected["total_count"] == 1 and len(selected["repositories"]) == 1
                            and selected["repositories"][0]["id"] == grant.repository_id)
                    await download_tree(client, installation_token, base, commit, destination)
                    # Reject a lost grant or branch movement before releasing the result.
                    current = await request(client, "GET", ref_url, user_token)
                    require(current["object"]["sha"] == commit)
                    return commit
            finally:
                await revoke(client, app, user_token, installation_token)
    except Exception:
        raise ImportDenied() from None
    finally:
        _private_request.reset(marker)
