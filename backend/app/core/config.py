"""
DockMind AI - Configuration & Environment Settings
Strictly Zero-Cost, Local Hardware Optimized (ASUS VivoBook 15 / Intel i5 / 8GB RAM).
"""

import os
import re
import sys
import tempfile
from pathlib import Path

# Verify Python Version is 3.12
PYTHON_VERSION_TUPLE = sys.version_info[:2]
if PYTHON_VERSION_TUPLE != (3, 12):
    # Log warning or handle runtime verification
    pass

BASE_DIR = Path(__file__).resolve().parents[2]
workspace_dir = os.environ.get("DOCKMIND_WORKSPACE_DIR")
WORKSPACE_BASE_DIR = (
    Path(workspace_dir).expanduser()
    if workspace_dir
    else Path(tempfile.gettempdir()) / "dockmind_workspaces"
)
if WORKSPACE_BASE_DIR.is_symlink():
    raise RuntimeError("Workspace root must be a private directory.")
WORKSPACE_BASE_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
if os.name == "posix" and (WORKSPACE_BASE_DIR.stat().st_uid != os.getuid()
                           or WORKSPACE_BASE_DIR.stat().st_mode & 0o022):
    raise RuntimeError("Workspace must be owned by the service and private to it.")

# Hardware & Resource Limits
MAX_REPO_SIZE_MB = 50
MAX_EXTRACTED_FILES = 500
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB per file
CLONE_TIMEOUT_SECONDS = 45
BUILD_TIMEOUT_SECONDS = 180
MAX_AI_FIX_ATTEMPTS = 3

# Hosted resource and build controls
def _read_bool_env(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default

    normalized = value.strip().casefold()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean value.")


DEMO_MODE = _read_bool_env("DEMO_MODE", False)
HOSTED_MODE = DEMO_MODE or os.environ.get("NODE_ENV", "").strip().casefold() == "production"
DEMO_BUILDS_ENABLED = _read_bool_env("DEMO_BUILDS_ENABLED", False)
ISOLATED_BUILD_ENVIRONMENT_READY = False

# Render sets RENDER=true for hosted services. Missing Blueprint settings must fail closed.
if _read_bool_env("RENDER", False) and not DEMO_MODE:
    raise RuntimeError("Render requires DEMO_MODE=true.")
if HOSTED_MODE and DEMO_BUILDS_ENABLED:
    raise RuntimeError("Hosted deployments require DEMO_BUILDS_ENABLED=false.")
if HOSTED_MODE:
    MAX_REPO_SIZE_MB = 10
    MAX_FILE_SIZE_BYTES = 1024 * 1024


_kill_switch_path = os.environ.get("DEMO_BUILD_KILL_SWITCH_FILE", "").strip()
DEMO_BUILD_KILL_SWITCH_FILE = (
    Path(_kill_switch_path).expanduser().resolve()
    if _kill_switch_path
    else WORKSPACE_BASE_DIR / ".dockmind-builds-disabled"
)


def is_demo_build_kill_switch_active() -> bool:
    try:
        DEMO_BUILD_KILL_SWITCH_FILE.stat()
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
    return True


AI_PROVIDER = os.getenv("AI_PROVIDER", "groq").strip().lower()
if AI_PROVIDER not in {"groq", "static"}:
    raise RuntimeError("AI_PROVIDER must be groq or static.")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip() if AI_PROVIDER == "groq" else ""
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
AI_ERROR = ""
if AI_PROVIDER == "groq":
    if not GROQ_API_KEY:
        AI_ERROR = "Missing GROQ_API_KEY. Static analysis is available."
    elif not GROQ_API_KEY.isascii() or not GROQ_API_KEY.isprintable() or " " in GROQ_API_KEY:
        AI_ERROR = "Invalid GROQ_API_KEY. Static analysis is available."
    elif not re.fullmatch(r"[a-zA-Z0-9./_-]{1,100}", GROQ_MODEL) or GROQ_MODEL.startswith("gsk_") or GROQ_API_KEY in GROQ_MODEL:
        AI_ERROR = "Invalid GROQ_MODEL. Static analysis is available."
elif AI_PROVIDER == "static":
    AI_ERROR = "AI is disabled. Static analysis is available."

# Docker Daemon Settings
DOCKER_SOCKET_PATH = "/var/run/docker.sock"

# Supported Web Frameworks
SUPPORTED_FRAMEWORKS = [
    "FastAPI",
    "Flask",
    "Django",
    "Express",
    "React",
    "Vite",
    "Next.js",
    "Node.js",
    "Maven",
    "Gradle",
]
