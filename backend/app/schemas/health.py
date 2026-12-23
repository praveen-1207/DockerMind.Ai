"""Health check response schema."""

from pydantic import BaseModel


class HealthStatus(BaseModel):
    ai_provider: str
    ai_model: str
    ai_error: str
    python_version: str
    python_compatible: bool
    docker_running: bool
    static_check_available: bool
    max_upload_mib: int
    git_available: bool
    cpu_arch: str
    total_memory_mb: float
    free_memory_mb: float
