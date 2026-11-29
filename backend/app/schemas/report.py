"""Final report response schema."""

from pydantic import BaseModel, Field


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
