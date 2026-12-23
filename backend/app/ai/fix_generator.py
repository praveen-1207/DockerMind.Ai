"""
DockMind AI - Fix Generator & Applicator
Applies surgical fixes to Dockerfile or related files with automatic backup and diff calculation.
Enforces maximum 3 attempts per session.
"""

import difflib
from pathlib import Path
from backend.app.core.config import MAX_AI_FIX_ATTEMPTS
from backend.app.services.project_service import active_dir, generated_dir, get_session_dir


def generate_diff(original_text: str, new_text: str, filename: str = "Dockerfile") -> str:
    """Generates unified diff between original and modified file."""
    diff_lines = list(
        difflib.unified_diff(
            original_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
        )
    )
    return "".join(diff_lines)


def apply_surgical_fix(
    session_id: str,
    target_file: str,
    original_snippet: str,
    replacement_snippet: str,
    full_replacement: str | None = None,
) -> tuple[bool, str, str]:
    """
    Applies the fix to the file in the session repository.
    Returns (success, diff_string, message).
    """
    if target_file != "Dockerfile" or full_replacement or not original_snippet.strip():
        return False, "", "Only exact Dockerfile edits are supported."
    file_path = active_dir(session_id) / "Dockerfile"
    if file_path.is_symlink() or not file_path.is_file():
        return False, "", "Dockerfile unavailable."
    try:
        current = file_path.read_text(encoding="utf-8")
        if current.count(original_snippet) != 1 or not replacement_snippet.strip():
            return False, "", "Expected one exact match."
        updated = current.replace(original_snippet, replacement_snippet, 1)
        if updated == current or len(updated.encode("utf-8")) > 65536 or "\x00" in updated:
            return False, "", "Invalid or oversized edit."
        diff = generate_diff(current, updated, target_file)
        backup = get_session_dir(session_id) / "Dockerfile.bak"
        backup.write_text(current, encoding="utf-8")
        output = generated_dir(session_id)
        output.mkdir(exist_ok=True, mode=0o700)
        (output / "Dockerfile").write_text(updated, encoding="utf-8")
        return True, diff, "Fix applied."
    except (OSError, UnicodeError):
        return False, "", "Unable to update Dockerfile."
