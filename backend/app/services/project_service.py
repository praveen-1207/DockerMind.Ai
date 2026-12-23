"""
DockMind AI - Project Service
Manages temporary session workspaces, structure generation, and file cleanup.
"""

import logging
import threading
import re
import time
from contextvars import ContextVar
from hashlib import sha256
import os
import shutil
import stat
import uuid
from pathlib import Path
from backend.app.core.config import WORKSPACE_BASE_DIR
from backend.app.core import private_access
from backend.app.services.confidentiality import sensitive_file, has_secret



principal = ContextVar("principal", default="local")


class UnknownSession(FileNotFoundError):
    pass


def owner_key() -> str:
    return sha256(principal.get().encode()).hexdigest()


_reaper_lock = threading.Lock()


def expired(folder: Path) -> bool:
    private = folder / ".private"
    if private.is_file():
        return private.stat().st_mtime < time.time() - 900
    return (folder / ".dockmind-owner").stat().st_mtime < time.time() - 3600


def bind_private(folder: Path, grant: private_access.Grant):
    (folder / ".private").write_text(sha256(grant.model_dump_json().encode()).hexdigest(), encoding="ascii")


def expire_workspaces() -> int:
    with _reaper_lock:
        return _scan_workspaces()


def _scan_workspaces() -> int:
    """Only reap marked app workspaces. Leave unrelated and legacy folders alone."""
    count = 0
    for folder in WORKSPACE_BASE_DIR.iterdir():
        if not re.fullmatch("[a-f0-9]{32}", folder.name) or folder.is_symlink():
            continue
        marker = folder / ".dockmind-owner"
        if (marker.is_file() and not marker.is_symlink() and marker.stat().st_size == 64
                and re.fullmatch(b"[a-f0-9]{64}", marker.read_bytes())):
            count += 1
            if expired(folder):
                remove_path(folder)
                count -= 1
    return count


def create_session() -> tuple[str, Path]:
    """Generates a unique session ID and creates its isolated workspace."""
    session_id = uuid.uuid4().hex
    session_dir = WORKSPACE_BASE_DIR / session_id

    session_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        (session_dir / ".dockmind-owner").write_text(owner_key(), encoding="ascii")
    except OSError:
        remove_path(session_dir)
        raise

    return session_id, session_dir


def get_session_dir(session_id: str) -> Path:
    """Returns the workspace directory for a session."""
    if not re.fullmatch("[a-f0-9]{32}", session_id):
        raise UnknownSession()
    folder = WORKSPACE_BASE_DIR / session_id
    marker = folder / ".dockmind-owner"
    if (folder.is_symlink() or marker.is_symlink() or not marker.is_file()
            or marker.read_text(encoding="ascii") != owner_key()):
        raise UnknownSession()
    if expired(folder):
        raise UnknownSession()
    private = folder / ".private"
    if private.exists():
        digest = private.read_text(encoding="ascii")
        if not any(sha256(g.model_dump_json().encode()).hexdigest() == digest for g in private_access.allowed()):
            raise UnknownSession()
    marker.touch()
    return folder


def get_project_dir(session_id: str) -> Path:
    """Returns the repo/code folder for a session."""
    return get_session_dir(session_id) / "repo"


def generated_dir(session_id: str) -> Path:
    return get_session_dir(session_id) / "generated"


def active_dir(session_id: str) -> Path:
    generated = generated_dir(session_id)
    return generated if (generated / "Dockerfile").is_file() else get_project_dir(session_id)


def remove_path(path: Path):
    """Removes an owned workspace path, including read-only files created by Git on Windows."""
    if path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path, onerror=_remove_readonly)
    elif path.exists():
        path.unlink()


def _remove_readonly(func, path, _exc_info):
    os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    func(path)


def cleanup_session(session_id: str):
    """Safely removes session files."""
    session_dir = get_session_dir(session_id)
    if session_dir.is_symlink() or session_dir.is_dir():
        remove_path(session_dir)


def build_file_tree(dir_path: Path, max_depth: int = 4, current_depth: int = 0) -> list[dict]:
    """Builds a JSON-serializable directory tree, ignoring bloated folders."""
    if current_depth > max_depth or not dir_path.exists():
        return []

    ignored_names = {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        "dist",
        "build",
        ".idea",
        ".vscode",
        ".next",
        "target",
        ".gradle",
    }

    tree = []
    try:
        entries = sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        for entry in entries:
            if sensitive_file(Path(entry.name)) or has_secret(entry.name):
                continue
            if entry.name in ignored_names or entry.name.startswith("."):
                continue

            item = {
                "name": entry.name,
                "path": str(entry.relative_to(dir_path.parent if current_depth > 0 else dir_path)).replace("\\", "/"),
                "is_dir": entry.is_dir(),
            }
            if entry.is_dir():
                item["children"] = build_file_tree(entry, max_depth, current_depth + 1)
            else:
                item["size"] = entry.stat().st_size
            tree.append(item)
    except OSError:
        logging.warning("Could not read project tree")
    return tree
