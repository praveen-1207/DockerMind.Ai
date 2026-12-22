"""
DockMind AI - Health & Hardware Diagnostics API Route
"""

import asyncio
import platform
import shutil
import sys
from fastapi import APIRouter
from backend.app.schemas.health import HealthStatus
from backend.app.ai.ollama_client import check_ollama_status
from backend.app.services.docker_build_service import is_docker_available, get_build_rejection_reason
from backend.app.core.config import OLLAMA_MODEL, REQUIRE_CLOUDFLARE_ACCESS


router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthStatus)
async def check_health():
    py_version = sys.version.split()[0]
    py_compatible = sys.version_info[:2] == (3, 12)

    if REQUIRE_CLOUDFLARE_ACCESS:
        # Hosted diagnostics must not launch subprocesses or probe local services.
        ollama_info = {"running": False, "target_model_installed": False}
        docker_running = False
    else:
        ollama_info = await check_ollama_status()
        docker_running = await asyncio.to_thread(is_docker_available)
    git_avail = shutil.which("git") is not None

    # Memory check (Linux standard or fallback)
    total_mem = 0.0
    free_mem = 0.0
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
            for l in lines:
                if l.startswith("MemTotal:"):
                    total_mem = round(int(l.split()[1]) / 1024, 1)
                elif l.startswith("MemAvailable:") or l.startswith("MemFree:"):
                    free_mem = round(int(l.split()[1]) / 1024, 1)
    except (OSError, ValueError, IndexError):
        total_mem = free_mem = 0.0

    return HealthStatus(
        python_version=py_version,
        python_compatible=py_compatible,
        ollama_running=ollama_info["running"],
        ollama_model_available=ollama_info["target_model_installed"],
        ollama_model=OLLAMA_MODEL,
        docker_running=docker_running,
        static_check_available=get_build_rejection_reason(True) is None,
        git_available=git_avail,
        cpu_arch=platform.machine(),
        total_memory_mb=total_mem,
        free_memory_mb=free_mem,
    )
