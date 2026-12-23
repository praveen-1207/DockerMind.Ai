"""Import public snapshots without executing Git checkout filters or following links."""
import asyncio
from pathlib import Path

import httpx
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import CLONE_TIMEOUT_SECONDS, MAX_REPO_SIZE_MB
from backend.app.services.verification_service import validate_and_extract_zip


async def import_public_repo(owner: str, repo: str, target: Path) -> dict:
    archive = target.parent / "snapshot.zip"
    try:
        async with asyncio.timeout(CLONE_TIMEOUT_SECONDS), httpx.AsyncClient(
            timeout=12, trust_env=False, follow_redirects=False
        ) as client:
            response = await client.get(f"https://api.github.com/repos/{owner}/{repo}")
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or data.get("private") is not False or data.get("visibility", "public") != "public":
                return {"error": "Only public GitHub repositories are supported."}
            if data["size"] > MAX_REPO_SIZE_MB * 1024:
                return {"error": "Repository exceeds size limit. Upload a smaller project ZIP."}
            async with client.stream("GET", f"https://codeload.github.com/{owner}/{repo}/zip/HEAD") as stream:
                stream.raise_for_status()
                with archive.open("xb") as out:
                    async for chunk in stream.aiter_raw(65536):
                        if out.tell() + len(chunk) > MAX_REPO_SIZE_MB * 1024**2:
                            return {"error": "GitHub snapshot exceeds download limit."}
                        out.write(chunk)
        ok, _, _, message = await run_in_threadpool(validate_and_extract_zip, archive, target)
        if not ok:
            return {"error": message}
        return dict(stars=data["stargazers_count"], size_kb=data["size"], default_branch=data["default_branch"])
    except (TimeoutError, httpx.TimeoutException):
        return {"error": "GitHub timed out. Retry or upload a ZIP."}
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        headers = exc.response.headers
        if status == 429 or (status == 403 and (
                headers.get("x-ratelimit-remaining") == "0" or "retry-after" in headers)):
            return {"error": "GitHub request limit reached. Try again later or upload a ZIP."}
        if status in {401, 403, 451}:
            return {"error": "GitHub denied access. Check that the repository is public and accessible."}
        if status == 404:
            if exc.request.url.host == "codeload.github.com":
                return {"error": "No snapshot found. Check that the default branch contains a commit."}
            return {"error": "Repository not found or private. Check the public GitHub URL."}
        if 300 <= status < 400:
            return {"error": "GitHub redirected this request. Use the current repository URL or upload a ZIP."}
        return {"error": f"GitHub returned HTTP {status}. Retry later or upload a ZIP."}
    except httpx.HTTPError:
        return {"error": "The server could not reach GitHub. Retry or upload a ZIP."}
    except (ValueError, KeyError, TypeError):
        return {"error": "GitHub returned incomplete repository details. Retry or upload a ZIP."}
    except OSError:
        return {"error": "Could not save the snapshot. Check server workspace storage and permissions."}
    finally:
        archive.unlink(missing_ok=True)
