"""
DockMind AI - Repository & Upload API Routes
"""

from starlette.concurrency import run_in_threadpool
from backend.app.core.config import MAX_REPO_SIZE_MB
from fastapi import APIRouter, File, HTTPException, UploadFile
from backend.app.schemas.repository import VerifyRepoRequest, VerifyRepoResponse, UploadResponse
from backend.app.services.verification_service import validate_github_url, validate_and_extract_zip
from backend.app.services.github_service import import_public_repo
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

    session_id, _ = create_session()
    ready = False
    try:
        meta = await import_public_repo(owner, repo, get_project_dir(session_id))
        if "error" in meta:
            return VerifyRepoResponse(valid=False, repo_name=repo, owner=owner,
                                      accessible=False, message=meta["error"])
        result = VerifyRepoResponse(valid=True, repo_name=repo, owner=owner, accessible=True,
                                    message="Public snapshot ready.", session_id=session_id, **meta)
        ready = True
        return result
    finally:
        if not ready:
            cleanup_session(session_id)


@router.post("/project/upload", response_model=UploadResponse)
async def upload_project_zip(file: UploadFile = File(...)):
    if (not file.filename or len(file.filename) > 255 or not file.filename.lower().endswith(".zip")
            or not file.filename.isprintable() or any(c in file.filename for c in "/\\:")):
        raise HTTPException(status_code=400, detail="Only .zip archive files are supported.")

    session_id, session_dir = create_session()
    project_dir = get_project_dir(session_id)
    temp_zip = session_dir / "uploaded.zip"

    ready = False
    try:
        # Write upload to temporary file
        with open(temp_zip, "wb") as f:
            while chunk := await file.read(1024 * 64):
                if f.tell() + len(chunk) > MAX_REPO_SIZE_MB * 1024**2:
                    raise HTTPException(413, "ZIP exceeds upload limit.")
                f.write(chunk)

        # Validate against Zip Slip and extract safely
        success, file_count, total_bytes, msg = await run_in_threadpool(validate_and_extract_zip, temp_zip, project_dir)
        temp_zip.unlink(missing_ok=True)

        if not success:
            raise HTTPException(status_code=400, detail=msg)

        clean_name = file.filename.rsplit(".", 1)[0]
        result = UploadResponse(
            session_id=session_id,
            project_name=clean_name,
            file_count=file_count,
            total_size_bytes=total_bytes,
            message="ZIP project uploaded and verified securely.",
        )
        ready = True
        return result
    except OSError as exc:
        raise HTTPException(503, "Temporary storage unavailable.") from exc
    finally:
        if not ready:
            cleanup_session(session_id)


@router.delete("/project/{session_id}", status_code=204)
def delete_project(session_id: str):
    cleanup_session(session_id)
