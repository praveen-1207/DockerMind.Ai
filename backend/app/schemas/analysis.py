"""Analysis request and response schemas."""

from typing import Any

from pydantic import BaseModel, Field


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
    private_snapshot: bool = False
    generation_issue: str = ""
    next_standalone: bool = False
    has_node_build: bool = False
    has_dockerfile: bool = False
    has_compose: bool = False
    structure_tree: list[dict[str, Any]] = Field(default_factory=list)
    recommended_base_image: str = ""
