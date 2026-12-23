"""
DockMind AI - Docker Build Service
Checks for a base image declaration without running Docker.
Actual Docker builds remain blocked until that readiness gate is enabled in code.
"""

import asyncio
import subprocess
import time
import uuid
from pathlib import Path
from typing import Dict, Any
from backend.app.core.config import (
    DEMO_BUILDS_ENABLED,
    DEMO_MODE,
    REQUIRE_CLOUDFLARE_ACCESS,
    ISOLATED_BUILD_ENVIRONMENT_READY,
    is_demo_build_kill_switch_active,
)
from backend.app.schemas.build import BuildStatusResponse
from backend.app.services.project_service import active_dir, get_session_dir, owner_key


# In-memory store for active and completed builds
BUILD_SESSIONS: Dict[str, Dict[str, Any]] = {}


class BuildDisabledError(RuntimeError):
    """Raised when build execution is blocked by safety controls."""


def get_build_rejection_reason(simulate_build: bool = False) -> str | None:
    if is_demo_build_kill_switch_active():
        return "Builds are disabled by the emergency kill switch."
    if DEMO_MODE and not DEMO_BUILDS_ENABLED:
        return "Docker builds are disabled in demo mode."
    if DEMO_MODE and not ISOLATED_BUILD_ENVIRONMENT_READY:
        return "Demo builds require a verified isolated build environment."
    if REQUIRE_CLOUDFLARE_ACCESS:
        return "Hosted build checks are disabled."
    if not simulate_build and not ISOLATED_BUILD_ENVIRONMENT_READY:
        return "Actual Docker builds are disabled until build isolation is verified."
    return None


def is_docker_available() -> bool:
    """Checks if Docker CLI is installed and the Docker daemon is responding."""
    try:
        proc = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def start_docker_build(session_id: str, image_tag: str | None = None, simulate_build: bool = False) -> str:
    """
    Initializes a new build session.
    """
    reason = get_build_rejection_reason(simulate_build)
    if reason:
        raise BuildDisabledError(reason)

    build_id = f"build-{uuid.uuid4().hex}"
    project_dir = active_dir(session_id)
    image_name = image_tag or f"dockmind-{session_id[:8]}:latest"

    for key, record in list(BUILD_SESSIONS.items()):
        if record["start_time"] < time.time() - 3600:
            BUILD_SESSIONS.pop(key)
    if len(BUILD_SESSIONS) >= 64:
        raise BuildDisabledError("Static check capacity reached.")
    BUILD_SESSIONS[build_id] = {
        "owner": owner_key(),
        "build_id": build_id,
        "session_id": session_id,
        "status": "building",
        "current_stage": "Starting Build Engine",
        "start_time": time.time(),
        "duration_seconds": 0.0,
        "image_name": image_name,
        "log_lines": [],
        "exit_code": None,
        "error_message": None,
        "process": None,
        "cancelled": False,
    }

    # Start asynchronous build worker
    asyncio.create_task(_run_build_worker(build_id, session_id, project_dir, image_name, simulate_build))

    return build_id


async def _run_build_worker(build_id: str, session_id: str, project_dir: Path, image_name: str, simulate_build: bool):
    session = BUILD_SESSIONS[build_id]
    dockerfile_path = project_dir / "Dockerfile"

    def log(msg: str):
        session["log_lines"].append(msg)
        session["duration_seconds"] = round(time.time() - session["start_time"], 2)

    reason = get_build_rejection_reason(simulate_build)
    if reason:
        session["status"] = "failed"
        session["current_stage"] = "Build Disabled"
        session["error_message"] = reason
        log(f"[DockMind Build Engine] {reason}")
        return

    if not simulate_build:
        session.update(status="failed", error_message="No isolated builder configured.")
        return
    log("Static Dockerfile inspection only. No image was built or run.")
    try:
        content = await asyncio.to_thread(dockerfile_path.read_text, encoding="utf-8")
        if session["cancelled"]:
            session.update(status="cancelled", current_stage="Cancelled")
            return
        if len(content) > 65536:
            raise ValueError("Dockerfile exceeds the 64 KiB inspection limit.")
        instructions = [line.split() for line in content.splitlines() if line.strip()]
        if not any(len(parts) >= 2 and parts[0].upper() == "FROM" for parts in instructions):
            raise ValueError("Missing FROM instruction with a base image.")
        session.update(status="success", current_stage="Static check complete", exit_code=None)
        log("Found a FROM instruction. Build syntax and runtime remain unverified.")
    except (OSError, ValueError) as exc:
        reason = str(exc) if type(exc) is ValueError else "Cannot read Dockerfile."
        session.update(status="failed", current_stage="Static check failed", error_message=reason)
        log("ERROR: " + reason)


def owned_build(build_id: str) -> dict | None:
    record = BUILD_SESSIONS.get(build_id)
    if not record or record["owner"] != owner_key():
        return None
    get_session_dir(record["session_id"])
    return record


def get_build_status(build_id: str) -> BuildStatusResponse | None:
    session = owned_build(build_id)
    if not session:
        return None

    duration = round(time.time() - session["start_time"], 2) if session["status"] == "building" else session["duration_seconds"]

    return BuildStatusResponse(
        build_id=build_id,
        session_id=session["session_id"],
        status=session["status"],
        current_stage=session["current_stage"],
        duration_seconds=duration,
        image_name=session["image_name"],
        log_lines=session["log_lines"],
        exit_code=session["exit_code"],
        error_message=session["error_message"],
    )


def cancel_build(build_id: str) -> bool:
    session = owned_build(build_id)
    if not session or session["status"] != "building":
        return False

    session["cancelled"] = True
    return True
