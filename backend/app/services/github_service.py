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
    except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError):
        return {"error": "Cannot import public repository. Check visibility or upload a ZIP."}
    finally:
        archive.unlink(missing_ok=True)
