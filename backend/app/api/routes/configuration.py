"""
DockMind AI - Docker Configuration API Routes
"""

from fastapi import APIRouter, HTTPException
from backend.app.schemas.configuration import GenerateDockerConfigRequest, DockerConfigResponse
from backend.app.services.analysis_service import analyze_session_project
from backend.app.services.dockerfile_service import generate_configurations_for_session


router = APIRouter(prefix="/api", tags=["Configuration"])


@router.post("/docker/generate", response_model=DockerConfigResponse)
def generate_docker_configuration(req: GenerateDockerConfigRequest):
    try:
        # Run analysis to extract baseline specs
        analysis_data = analyze_session_project(session_id=req.session_id).model_dump()
        if analysis_data["generation_issue"]:
            raise HTTPException(422, analysis_data["generation_issue"])
        return generate_configurations_for_session(req, analysis_data)
    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(422, "Check the startup command, port and image. Credentials and unsafe overrides are rejected.")
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail="Unknown or expired project.")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unable to process project.") from e
