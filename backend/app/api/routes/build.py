"""
DockMind AI - Docker Build & AI Auto-Fix API Routes
"""

from fastapi import APIRouter, HTTPException
from backend.app.schemas.build import (
    BuildRequest,
    BuildStatusResponse,
    AutoFixRequest,
    AutoFixResponse,
)
from backend.app.services.docker_build_service import (
    start_docker_build,
    get_build_status,
    cancel_build,
    BUILD_SESSIONS,
    BuildDisabledError,
    get_build_rejection_reason,
)
from backend.app.services.project_service import get_project_dir
from backend.app.ai.error_analyzer import analyze_build_error
from backend.app.ai.fix_generator import apply_surgical_fix


router = APIRouter(prefix="/api/docker/build", tags=["Build & AutoFix"])




@router.post("", response_model=dict)
async def trigger_build(req: BuildRequest):
    reason = get_build_rejection_reason(req.simulate_build)
    if reason:
        raise HTTPException(status_code=503, detail=reason)

    try:
        build_id = start_docker_build(
            session_id=req.session_id,
            image_tag=req.image_tag,
            simulate_build=req.simulate_build,
        )
    except BuildDisabledError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"build_id": build_id, "session_id": req.session_id}


@router.get("/{build_id}/logs", response_model=BuildStatusResponse)
async def fetch_build_logs(build_id: str):
    status = get_build_status(build_id)
    if not status:
        raise HTTPException(status_code=404, detail="Build session not found.")
    return status


@router.post("/{build_id}/cancel", response_model=dict)
async def request_cancel(build_id: str):
    cancelled = cancel_build(build_id)
    return {"cancelled": cancelled, "build_id": build_id}


@router.post("/{build_id}/fix", response_model=AutoFixResponse)
async def auto_fix_build_error(build_id: str, req: AutoFixRequest):
    status = get_build_status(build_id)
    if not status:
        raise HTTPException(status_code=404, detail="Build session not found.")

    if status.session_id != req.session_id or req.build_id != build_id:
        raise HTTPException(404, "Unknown project or check.")
    if status.status != "failed":
        raise HTTPException(409, "Only failed checks can be diagnosed.")
    record = BUILD_SESSIONS[build_id]
    current_attempts = record.get("attempts", 0)
    if current_attempts >= 3:
        raise HTTPException(
            status_code=400,
            detail="Maximum AI Auto-Fix limit of 3 attempts reached. Please review Dockerfile manually.",
        )

    project_dir = get_project_dir(req.session_id)
    dockerfile_path = project_dir / "Dockerfile"
    if dockerfile_path.is_file() and dockerfile_path.stat().st_size > 65536:
        raise HTTPException(413, "Dockerfile exceeds repair limit.")
    dockerfile_content = dockerfile_path.read_text(encoding="utf-8") if dockerfile_path.is_file() else ""

    cached = record.get("suggestion")
    if cached and cached[0] == dockerfile_content:
        analysis_res = cached[1]
    elif req.apply_fix:
        raise HTTPException(409, "Review a fresh suggestion before applying.")
    else:
        if record.get("diagnosing"):
            raise HTTPException(409, "Diagnosis already in progress.")
        record["diagnosing"] = True
        try:
            analysis_res = await analyze_build_error(dockerfile_content, status.log_lines, req.session_id)
            record["suggestion"] = (dockerfile_content, analysis_res)
        finally:
            record.pop("diagnosing", None)

    applied = False
    diff = ""
    affected_file = analysis_res.get("affected_file", "Dockerfile")
    orig_snippet = analysis_res.get("original_snippet", "")
    repl_snippet = analysis_res.get("replacement_snippet", "")

    if req.apply_fix and repl_snippet:
        success, diff, msg = apply_surgical_fix(
            session_id=req.session_id,
            target_file=affected_file,
            original_snippet=orig_snippet,
            replacement_snippet=repl_snippet,
        )
        if success:
            applied = True
            current_attempts += 1
            record["attempts"] = current_attempts
            record.pop("suggestion", None)
        else:
            raise HTTPException(409, msg)

    remaining = max(0, 3 - current_attempts)

    return AutoFixResponse(
        build_id=build_id,
        session_id=req.session_id,
        attempt_number=current_attempts + (1 if not applied else 0),
        max_attempts=3,
        error_summary=analysis_res.get("error_summary", "Build error detected"),
        root_cause=analysis_res.get("root_cause", "Step exited with error code"),
        suggested_fix=analysis_res["engine"] + " (unverified): " + analysis_res["suggested_fix"],
        affected_file=affected_file,
        original_snippet=orig_snippet,
        replacement_snippet=repl_snippet,
        diff=diff,
        applied=applied,
        remaining_attempts=remaining,
    )
