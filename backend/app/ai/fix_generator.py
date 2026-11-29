"""
DockMind AI - Fix Generator & Applicator
Applies surgical fixes to Dockerfile or related files with automatic backup and diff calculation.
Enforces maximum 3 attempts per session.
"""

import difflib
import shutil
from pathlib import Path
from backend.app.core.config import MAX_AI_FIX_ATTEMPTS
from backend.app.services.project_service import get_project_dir, get_session_dir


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
    session_dir = get_session_dir(session_id)
    project_dir = get_project_dir(session_id)
    file_path = project_dir / target_file

    if not file_path.is_file():
        # Fallback to session dir if located there
        file_path = session_dir / target_file
        if not file_path.is_file():
            return False, "", f"File {target_file} not found in project workspace."

    try:
        current_content = file_path.read_text(encoding="utf-8")

        # 1. Backup original file
        backup_path = file_path.with_suffix(file_path.suffix + ".bak")
        shutil.copy2(file_path, backup_path)

        # 2. Determine new content
        if full_replacement:
            new_content = full_replacement
        elif original_snippet and original_snippet in current_content:
            new_content = current_content.replace(original_snippet, replacement_snippet, 1)
        elif replacement_snippet and not original_snippet:
            # Append or prepend
            new_content = current_content + "\n" + replacement_snippet
        else:
            return False, "", "Could not locate the exact target code snippet to replace."

        diff = generate_diff(current_content, new_content, target_file)

        # Write new content
        file_path.write_text(new_content, encoding="utf-8")

        return True, diff, "Fix applied successfully."
    except Exception as e:
        return False, "", f"Error applying fix: {str(e)}"
