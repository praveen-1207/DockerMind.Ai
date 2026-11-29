"""Docker configuration request and response schemas."""

from pydantic import BaseModel, Field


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
