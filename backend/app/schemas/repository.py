"""Repository verification and upload response schemas."""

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
