"""Docker configuration request and response schemas."""

from pydantic import BaseModel, Field


class GenerateDockerConfigRequest(BaseModel):
    session_id: str
    base_image_override: str | None = Field(None, max_length=255, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9./:@_-]*$")
    port_override: int | None = Field(None, ge=1, le=65535)
    startup_command_override: str | None = Field(None, max_length=512, pattern=r"^[^\r\n\x00]+$")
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
