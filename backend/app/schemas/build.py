"""Docker build and auto-fix request and response schemas."""

from pydantic import BaseModel, Field


class BuildRequest(BaseModel):
    session_id: str
    image_tag: str | None = Field(None, max_length=128, pattern=r"^[a-z0-9][a-z0-9._/:-]*$")
    simulate_build: bool = False


class BuildStatusResponse(BaseModel):
    build_id: str
    session_id: str
    status: str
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
