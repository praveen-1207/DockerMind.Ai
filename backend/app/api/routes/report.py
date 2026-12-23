"""
DockMind AI - Report Generation & Download API Routes
"""

from fastapi import APIRouter, HTTPException, Response
from backend.app.schemas.report import FinalReportResponse
from backend.app.services.docker_build_service import owned_build
from backend.app.services.analysis_service import analyze_session_project
from backend.app.services.security_service import audit_session_security
from backend.app.services.report_service import generate_final_report, create_docker_bundle_zip


router = APIRouter(prefix="/api/report", tags=["Report"])


@router.get("/{build_id}", response_model=FinalReportResponse)
def fetch_report(build_id: str):
    session = owned_build(build_id)
    if not session:
        raise HTTPException(status_code=404, detail="Build session not found.")

    session_id = session["session_id"]
    if session["status"] != "success":
        raise HTTPException(409, "Static check has not passed.")
    analysis = analyze_session_project(session_id)
    security = audit_session_security(session_id)

    report = generate_final_report(
        session_id=session_id,
        project_name=analysis.project_name,
        language=analysis.language,
        framework=analysis.framework,
        port=analysis.port,
        build_status=session["status"],
        build_duration=session.get("duration_seconds", 0.0),
        image_name=session.get("image_name", f"dockmind-{session_id[:8]}"),
        errors_fixed=[],
        security_findings_count=len(security.issues),
    )
    return report


@router.get("/{session_id}/download-zip")
def download_docker_bundle(session_id: str):
    try:
        zip_bytes = create_docker_bundle_zip(session_id)
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename=dockmind-docker-config-{session_id}.zip"},
        )
    except ValueError:
        raise HTTPException(422, "Configuration requires review before download.")
    except FileNotFoundError:
        raise HTTPException(404, "Unknown or expired project.")
    except Exception as e:
        raise HTTPException(status_code=500, detail="Unable to process project.") from e
