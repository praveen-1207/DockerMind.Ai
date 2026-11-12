"""
DockMind AI - GitHub Clone Service
Clones public repositories using Git CLI with depth limits, execution timeout, and size validation.
"""

import shutil
import subprocess
from pathlib import Path
import httpx
from backend.app.config import CLONE_TIMEOUT_SECONDS, MAX_REPO_SIZE_MB


async def fetch_github_metadata(owner: str, repo: str) -> dict:
    """Fetches public repo info from GitHub API without requiring a personal access token."""
    url = f"https://api.github.com/repos/{owner}/{repo}"
    headers = {"User-Agent": "DockMindAI/1.0", "Accept": "application/vnd.github.v3+json"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "accessible": True,
                    "stars": data.get("stargazers_count", 0),
                    "size_kb": data.get("size", 0),
                    "default_branch": data.get("default_branch", "main"),
                    "description": data.get("description", ""),
                }
            elif resp.status_code == 404:
                return {"accessible": False, "error": "Repository not found or is private."}
            elif resp.status_code == 403:
                # Rate limit on public API
                return {"accessible": True, "stars": 0, "size_kb": 0, "default_branch": "main"}
    except Exception as e:
        pass
    # Fallback if GitHub API is unreachable
    return {"accessible": True, "stars": 0, "size_kb": 0, "default_branch": "main"}


def clone_public_repo(repo_url: str, target_dir: Path) -> tuple[bool, str]:
    """
    Clones public GitHub repository using shallow clone.
    Returns (success, message).
    """
    try:
        # Check git is installed
        git_check = subprocess.run(["git", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if git_check.returncode != 0:
            return False, "Git command-line utility is not available on the server."

        # Perform shallow clone
        cmd = [
            "git",
            "clone",
            "--depth",
            "1",
            "--single-branch",
            repo_url,
            str(target_dir),
        ]

        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=CLONE_TIMEOUT_SECONDS,
        )

        if proc.returncode != 0:
            err_msg = proc.stderr.strip() or proc.stdout.strip()
            return False, f"Git clone failed: {err_msg}"

        # Calculate cloned size
        total_size = sum(f.stat().st_size for f in target_dir.rglob("*") if f.is_file())
        if total_size > MAX_REPO_SIZE_MB * 1024 * 1024:
            shutil.rmtree(target_dir, ignore_errors=True)
            return False, f"Cloned repository exceeds size limit of {MAX_REPO_SIZE_MB} MB."

        # Remove .git folder to save space and remove git internal history
        git_folder = target_dir / ".git"
        if git_folder.exists():
            shutil.rmtree(git_folder, ignore_errors=True)

        return True, "Repository cloned successfully."
    except subprocess.TimeoutExpired:
        shutil.rmtree(target_dir, ignore_errors=True)
        return False, f"Git clone timed out after {CLONE_TIMEOUT_SECONDS} seconds."
    except Exception as e:
        shutil.rmtree(target_dir, ignore_errors=True)
        return False, f"Error cloning repository: {str(e)}"
