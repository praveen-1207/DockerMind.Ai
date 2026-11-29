"""
DockMind AI - Project Analysis API Routes
"""

from fastapi import APIRouter, HTTPException
from backend.app.schemas.analysis import AnalysisRequest, ProjectAnalysisResponse
from backend.app.services.analysis_service import analyze_session_project


router = APIRouter(prefix="/api", tags=["Analysis"])


@router.post("/project/analyze", response_model=ProjectAnalysisResponse)
async def analyze_project(req: AnalysisRequest):
    try:
        return analyze_session_project(session_id=req.session_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
