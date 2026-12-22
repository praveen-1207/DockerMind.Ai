"""Health check response schema."""

from pydantic import BaseModel


class HealthStatus(BaseModel):
    python_version: str
    python_compatible: bool
    ollama_running: bool
    ollama_model_available: bool
    ollama_model: str
    docker_running: bool
    static_check_available: bool
    git_available: bool
    cpu_arch: str
    total_memory_mb: float
    free_memory_mb: float
