"""GitHub App authorization. Only server-configured grants may be selected."""
import base64
import hashlib
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict, PositiveInt
from starlette.concurrency import run_in_threadpool

from backend.app.core import private_access as access
from backend.app.services import project_service as projects
from backend.app.services.analysis_service import analyze_session_project
from backend.app.services.github_private import import_snapshot
from backend.app.services.security_service import audit_session_security

router = APIRouter(prefix="/api", tags=["Private repository access"])


@dataclass(frozen=True, repr=False)
class Connection:
    owner: str
    grant: access.Grant
    verifier: str
    deadline: float


pending: dict[str, Connection] = {}


def prune_connections():
    for key, entry in list(pending.items()):
        if entry.deadline <= time.monotonic():
            pending.pop(key, None)


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    repository_id: PositiveInt


@router.get("/github/repositories")
def repositories():
    return [{"id": grant.repository_id, "name": f"{grant.owner}/{grant.repository}"}
            for grant in access.allowed()]


@router.post("/github/connect")
async def connect(selection: Selection, request: Request):
    app = access.settings
    if not app or request.headers.get("origin") != app.origin:
        raise HTTPException(403, "Private connection unavailable.")
    grant = next((g for g in access.allowed() if g.repository_id == selection.repository_id), None)
    if not grant:
        raise HTTPException(403, "Repository unavailable.")
    prune_connections()
    owner = projects.owner_key()
    if len(pending) >= 128 or sum(item.owner == owner for item in pending.values()) >= 4:
        raise HTTPException(429, "Too many connections in progress.")
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    pending[state] = Connection(owner, grant, verifier, time.monotonic() + 300)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return {"authorize": "https://github.com/login/oauth/authorize?" + urlencode({
        "client_id": app.client_id, "redirect_uri": app.callback, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256",
    })}


def summarize(session_id, folder):
    # Cache only allowlisted metadata and redacted findings before discarding the snapshot.
    analysis = analyze_session_project(session_id)
    audit = audit_session_security(session_id)
    (folder / "analysis.json").write_text(analysis.model_dump_json(), encoding="utf8")
    (folder / "audit.json").write_text(audit.model_dump_json(), encoding="utf8")
    projects.remove_path(folder / "repo")


@router.get("/github/callback")
async def callback(request: Request):
    app = access.settings
    params = request.query_params
    prune_connections()
    entry = pending.pop(params.get("state", ""), None)
    if (not app or not entry or entry.owner != projects.owner_key() or entry.grant not in access.allowed()
            or len(params.getlist("state")) != 1 or len(params.getlist("code")) != 1
            or not 1 <= len(params["code"]) <= 512):
        return RedirectResponse("/#github-error", 303)
    sid, folder = projects.create_session()
    ready = False
    try:
        projects.bind_private(folder, entry.grant)
        await import_snapshot(app, entry.grant, params["code"], entry.verifier, folder / "repo")
        await run_in_threadpool(summarize, sid, folder)
        ready = True
        return RedirectResponse("/#github-project=" + sid, 303)
    except Exception:
        # No OAuth error details, object names, paths or response content in logs or URLs.
        return RedirectResponse("/#github-error", 303)
    finally:
        if not ready:
            await run_in_threadpool(projects.remove_path, folder)


@router.delete("/project/{session_id}", status_code=204)
def delete_project(session_id: str, request: Request):
    if access.settings and request.headers.get("origin") != access.settings.origin:
        raise HTTPException(403, "Untrusted origin.")
    projects.cleanup_session(session_id)
