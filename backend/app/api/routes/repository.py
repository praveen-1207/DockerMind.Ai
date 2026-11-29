"""
DockMind AI - Repository & Upload API Routes
"""

from fastapi import APIRouter, File, HTTPException, UploadFile
from backend.app.schemas.repository import VerifyRepoRequest, VerifyRepoResponse, UploadResponse
from backend.app.services.verification_service import validate_github_url, validate_and_extract_zip
from backend.app.services.github_service import fetch_github_metadata, clone_public_repo
from backend.app.services.project_service import create_session, get_project_dir, cleanup_session


router = APIRouter(prefix="/api", tags=["Repository"])


@router.post("/repository/verify", response_model=VerifyRepoResponse)
async def verify_repository(req: VerifyRepoRequest):
    is_valid, owner, repo, err_msg = validate_github_url(req.github_url)
    if not is_valid:
        return VerifyRepoResponse(
            valid=False,
            repo_name="",
            owner="",
            message=err_msg,
        )

    # Fetch repo details from GitHub public API
    meta = await fetch_github_metadata(owner, repo)
    if not meta.get("accessible", True):
        return VerifyRepoResponse(
            valid=False,
            repo_name=repo,
            owner=owner,
            accessible=False,
            message=meta.get("error", "Repository is inaccessible or private."),
        )

    # Create workspace session
    session_id, _ = create_session()
    project_dir = get_project_dir(session_id)

    # Clone repository
    cloned, clone_msg = clone_public_repo(req.github_url, project_dir)
    if not cloned:
        cleanup_session(session_id)
        return VerifyRepoResponse(
            valid=False,
            repo_name=repo,
            owner=owner,
            accessible=True,
            message=clone_msg,
            session_id=session_id,
        )

    return VerifyRepoResponse(
        valid=True,
        repo_name=repo,
        owner=owner,
        stars=meta.get("stars", 0),
        size_kb=meta.get("size_kb", 0),
        default_branch=meta.get("default_branch", "main"),
        accessible=True,
        message="Repository verified and prepared successfully.",
        session_id=session_id,
    )


@router.post("/project/upload", response_model=UploadResponse)
async def upload_project_zip(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip archive files are supported.")

    session_id, session_dir = create_session()
    project_dir = get_project_dir(session_id)
    temp_zip = session_dir / "uploaded.zip"

    try:
        # Write upload to temporary file
        with open(temp_zip, "wb") as f:
            while chunk := await file.read(1024 * 64):
                f.write(chunk)

        # Validate against Zip Slip and extract safely
        success, file_count, total_bytes, msg = validate_and_extract_zip(temp_zip, project_dir)
        temp_zip.unlink(missing_ok=True)

        if not success:
            raise HTTPException(status_code=400, detail=msg)

        clean_name = file.filename.rsplit(".", 1)[0]
        return UploadResponse(
            session_id=session_id,
            project_name=clean_name,
            file_count=file_count,
            total_size_bytes=total_bytes,
            message="ZIP project uploaded and verified securely.",
        )
    except HTTPException:
        raise
    except Exception as e:
        temp_zip.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Failed to process archive: {str(e)}")
