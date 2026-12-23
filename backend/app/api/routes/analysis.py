"""
DockMind AI - Project Analysis API Routes
"""

import json
from starlette.concurrency import run_in_threadpool
from backend.app.ai.provider import query_advice
from fastapi import APIRouter, HTTPException
from backend.app.schemas.analysis import AnalysisRequest, ProjectAnalysisResponse
from backend.app.services.analysis_service import analyze_session_project
from backend.app.services.project_service import cleanup_session


router = APIRouter(prefix="/api", tags=["Analysis"])


@router.post("/project/analyze", response_model=ProjectAnalysisResponse)
def analyze_project(req: AnalysisRequest):
    try:
        return analyze_session_project(session_id=req.session_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail="Unknown or expired project.")
    except ValueError:
        cleanup_session(req.session_id)
        raise HTTPException(422, "Invalid project metadata. Check manifests and reimport.") from None
    except Exception:
        cleanup_session(req.session_id)
        raise HTTPException(500, "Unable to process project.") from None


@router.post("/project/advice")
async def project_advice(req: AnalysisRequest):
    project = await run_in_threadpool(analyze_project, req)
    if project.private_snapshot:
        raise HTTPException(403, "AI advice is disabled for private snapshots.")
    # No repository content or user-controlled text in the provider prompt.
    language = project.language if project.language in {
        "Python", "JavaScript", "TypeScript", "Java", "Go", "Rust"
    } else "web"
    ok, answer = await query_advice(
        f"Give two concise Docker security recommendations for a {language} application. "
        'Return only JSON with one string field named "advice".'
    )
    if not ok:
        if answer.endswith("HTTP 402"):
            raise HTTPException(503, "AI provider requires usage credits. Static analysis is available.")
        if answer.endswith("HTTP 429"):
            raise HTTPException(429, "AI rate limit or quota reached. Wait before retrying. Static analysis is available.")
        if answer.endswith(("HTTP 401", "HTTP 403")):
            raise HTTPException(503, "AI credentials rejected. Check backend configuration.")
        if not answer.startswith("HTTP "):
            raise HTTPException(503, answer)
        raise HTTPException(503, "AI unavailable. Check model and provider access. Static analysis is available.")
    try:
        result = json.loads(answer)
        advice = result.get("advice") if isinstance(result, dict) else None
    except (ValueError, RecursionError):
        advice = None
    if not isinstance(advice, str) or not advice.strip() or len(advice) > 2048:
        raise HTTPException(502, "Invalid AI advice. Static analysis is available.")
    return {"advice": advice.strip()}
