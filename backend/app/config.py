"""
DockMind AI - Configuration & Environment Settings
Strictly Zero-Cost, Local Hardware Optimized (ASUS VivoBook 15 / Intel i5 / 8GB RAM).
"""

import os
import sys
import tempfile
from pathlib import Path

# Verify Python Version is 3.12
PYTHON_VERSION_TUPLE = sys.version_info[:2]
if PYTHON_VERSION_TUPLE != (3, 12):
    # Log warning or handle runtime verification
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
workspace_dir = os.environ.get("DOCKMIND_WORKSPACE_DIR")
WORKSPACE_BASE_DIR = (
    Path(workspace_dir).expanduser()
    if workspace_dir
    else Path(tempfile.gettempdir()) / "dockmind_workspaces"
)
WORKSPACE_BASE_DIR.mkdir(parents=True, exist_ok=True)

# Hardware & Resource Limits
MAX_REPO_SIZE_MB = 50
MAX_EXTRACTED_FILES = 500
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB per file
CLONE_TIMEOUT_SECONDS = 45
BUILD_TIMEOUT_SECONDS = 180
MAX_AI_FIX_ATTEMPTS = 3

# Local Ollama AI Settings (Zero-Cost, Local CPU Inference)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:1.5b")
OLLAMA_REQUEST_TIMEOUT = 60.0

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
