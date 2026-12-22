"""
DockMind AI - Docker Security Audit API Routes
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.app.schemas.security import SecurityAuditResponse
from backend.app.services.security_service import audit_session_security


class SecurityAuditRequest(BaseModel):
    session_id: str
    dockerfile: str = ""
    dockerignore: str = ""


router = APIRouter(prefix="/api", tags=["Security"])


@router.post("/docker/security-audit", response_model=SecurityAuditResponse)
def perform_security_audit(req: SecurityAuditRequest):
    try:
        return audit_session_security(req.session_id, req.dockerfile, req.dockerignore)
    except ValueError as exc:
        raise HTTPException(422, "Dockerfile or ignore file exceeds inspection limits.") from exc
