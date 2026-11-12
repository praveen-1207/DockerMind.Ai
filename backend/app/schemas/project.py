"""
Pydantic Schemas for DockMind AI
"""

from typing import Any
from pydantic import BaseModel, Field


class VerifyRepoRequest(BaseModel):
    github_url: str = Field(..., description="Public GitHub repository URL (e.g. https://github.com/fastapi/fastapi)")


class VerifyRepoResponse(BaseModel):
    valid: bool
    repo_name: str
    owner: str
    stars: int = 0
    size_kb: int = 0
    default_branch: str = "main"
    accessible: bool = True
    message: str = ""
    session_id: str = ""


class UploadResponse(BaseModel):
    session_id: str
    project_name: str
    file_count: int
    total_size_bytes: int
    message: str


class AnalysisRequest(BaseModel):
    session_id: str


class DependencyItem(BaseModel):
    name: str
    version: str | None = None
    dev: bool = False


class ProjectAnalysisResponse(BaseModel):
    session_id: str
    project_name: str
    language: str
    framework: str
    package_manager: str
    dependency_files: list[str] = Field(default_factory=list)
    dependencies: list[DependencyItem] = Field(default_factory=list)
    entry_point: str = ""
    startup_command: str = ""
    port: int = 8000
    env_variables: list[str] = Field(default_factory=list)
    has_dockerfile: bool = False
    has_compose: bool = False
    structure_tree: list[dict[str, Any]] = Field(default_factory=list)
    recommended_base_image: str = ""


class GenerateDockerConfigRequest(BaseModel):
    session_id: str
    base_image_override: str | None = None
    port_override: int | None = None
    startup_command_override: str | None = None
    include_compose: bool = True
    use_multistage: bool = True
    non_root: bool = True


class DockerConfigResponse(BaseModel):
    session_id: str
    dockerfile: str
    dockerignore: str
    docker_compose: str | None = None
    base_image: str
    port: int
    strategy_notes: list[str] = Field(default_factory=list)


class SecurityAuditIssue(BaseModel):
    severity: str  # 'critical' | 'high' | 'medium' | 'low' | 'info'
    rule_id: str
    title: str
    description: str
    file: str
    line: int | None = None
    recommendation: str


class SecurityAuditResponse(BaseModel):
    passed: bool
    score: int  # 0 to 100
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    issues: list[SecurityAuditIssue] = Field(default_factory=list)


class BuildRequest(BaseModel):
    session_id: str
    image_tag: str | None = None
    simulate_build: bool = False


class BuildStatusResponse(BaseModel):
    build_id: str
    session_id: str
    status: str  # 'pending' | 'building' | 'success' | 'failed' | 'cancelled'
    current_stage: str = "Initializing"
    duration_seconds: float = 0.0
    image_name: str = ""
    log_lines: list[str] = Field(default_factory=list)
    exit_code: int | None = None
    error_message: str | None = None


class AutoFixRequest(BaseModel):
    build_id: str
    session_id: str
    attempt_number: int = 1
    apply_fix: bool = False


class AutoFixResponse(BaseModel):
    build_id: str
    session_id: str
    attempt_number: int
    max_attempts: int = 3
    error_summary: str
    root_cause: str
    suggested_fix: str
    affected_file: str
    original_snippet: str = ""
    replacement_snippet: str = ""
    diff: str = ""
    applied: bool = False
    remaining_attempts: int = 2


class FinalReportResponse(BaseModel):
    session_id: str
    project_name: str
    language: str
    framework: str
    build_status: str
    build_duration_seconds: float
    image_name: str
    errors_identified: list[str] = Field(default_factory=list)
    errors_fixed: list[str] = Field(default_factory=list)
    security_findings_count: int = 0
    generated_files: list[str] = Field(default_factory=list)
    docker_build_command: str = ""
    docker_run_command: str = ""
    markdown_summary: str = ""


class HealthStatus(BaseModel):
    python_version: str
    python_compatible: bool
    ollama_running: bool
    ollama_model_available: bool
    ollama_model: str
    docker_running: bool
    git_available: bool
    cpu_arch: str
    total_memory_mb: float
    free_memory_mb: float
