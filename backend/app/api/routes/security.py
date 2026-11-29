"""
DockMind AI - Docker Security Audit API Routes
"""

from fastapi import APIRouter
from pydantic import BaseModel
from backend.app.schemas.security import SecurityAuditResponse
from backend.app.services.security_service import audit_session_security


class SecurityAuditRequest(BaseModel):
    session_id: str
    dockerfile: str = ""
    dockerignore: str = ""


router = APIRouter(prefix="/api", tags=["Security"])


@router.post("/docker/security-audit", response_model=SecurityAuditResponse)
async def perform_security_audit(req: SecurityAuditRequest):
    return audit_session_security(
        session_id=req.session_id,
        dockerfile_text=req.dockerfile,
        dockerignore_text=req.dockerignore,
    )
