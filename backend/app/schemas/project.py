"""Backward-compatible imports for the original schema module."""

from backend.app.schemas.analysis import AnalysisRequest, DependencyItem, ProjectAnalysisResponse
from backend.app.schemas.build import AutoFixRequest, AutoFixResponse, BuildRequest, BuildStatusResponse
from backend.app.schemas.configuration import DockerConfigResponse, GenerateDockerConfigRequest
from backend.app.schemas.health import HealthStatus
from backend.app.schemas.report import FinalReportResponse
from backend.app.schemas.repository import UploadResponse, VerifyRepoRequest, VerifyRepoResponse
from backend.app.schemas.security import SecurityAuditIssue, SecurityAuditResponse

__all__ = [
    "AnalysisRequest",
    "AutoFixRequest",
    "AutoFixResponse",
    "BuildRequest",
    "BuildStatusResponse",
    "DependencyItem",
    "DockerConfigResponse",
    "FinalReportResponse",
    "GenerateDockerConfigRequest",
    "HealthStatus",
    "ProjectAnalysisResponse",
    "SecurityAuditIssue",
    "SecurityAuditResponse",
    "UploadResponse",
    "VerifyRepoRequest",
    "VerifyRepoResponse",
]
