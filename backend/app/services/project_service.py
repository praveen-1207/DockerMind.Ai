"""
DockMind AI - Project Service
Manages temporary session workspaces, structure generation, and file cleanup.
"""

import json
import os
import shutil
import stat
import uuid
from pathlib import Path
from backend.app.core.config import WORKSPACE_BASE_DIR



def create_session() -> tuple[str, Path]:
    """Generates a unique session ID and creates its isolated workspace."""
    session_id = uuid.uuid4().hex
    session_dir = WORKSPACE_BASE_DIR / session_id

    # Create only the session directory.
    # Git clone will create the repo directory itself.
    session_dir.mkdir(parents=True, exist_ok=False)

    return session_id, session_dir


def get_session_dir(session_id: str) -> Path:
    """Returns the workspace directory for a session."""
    clean_id = Path(session_id).name
    return WORKSPACE_BASE_DIR / clean_id


def get_project_dir(session_id: str) -> Path:
    """Returns the repo/code folder for a session."""
    return get_session_dir(session_id) / "repo"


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
    except Exception:
        pass
    return tree
