"""
DockMind AI - Dependency Detector
Extracts dependencies and determines package managers without executing untrusted code.
"""

import json
import re
from pathlib import Path
from backend.app.schemas.analysis import DependencyItem


def detect_dependencies_and_manager(project_dir: Path) -> tuple[str, list[str], list[DependencyItem]]:
    """
    Returns (package_manager, list_of_manifest_files, parsed_dependencies).
    """
    manifest_files: list[str] = []
    dependencies: list[DependencyItem] = []
    package_manager = "unknown"

    # 1. Python package managers
    has_req = (project_dir / "requirements.txt").is_file()
    has_pyproject = (project_dir / "pyproject.toml").is_file()
    has_poetry_lock = (project_dir / "poetry.lock").is_file()
    has_pipfile = (project_dir / "Pipfile").is_file()

    # 2. Node package managers
    has_pkg_json = (project_dir / "package.json").is_file()
    has_pnpm_lock = (project_dir / "pnpm-lock.yaml").is_file()
    has_yarn_lock = (project_dir / "yarn.lock").is_file()
    has_package_lock = (project_dir / "package-lock.json").is_file()
    has_bun_lock = (project_dir / "bun.lockb").is_file() or (project_dir / "bun.lock").is_file()

    # 3. Java
    has_pom = (project_dir / "pom.xml").is_file()
    has_gradle = (project_dir / "build.gradle").is_file() or (project_dir / "build.gradle.kts").is_file()

    # Node.js
    if has_pkg_json:
        manifest_files.append("package.json")
        if has_pnpm_lock:
            package_manager = "pnpm"
            manifest_files.append("pnpm-lock.yaml")
        elif has_yarn_lock:
            package_manager = "yarn"
            manifest_files.append("yarn.lock")
        elif has_bun_lock:
            package_manager = "bun"
            manifest_files.append("bun.lockb" if (project_dir / "bun.lockb").is_file() else "bun.lock")
        else:
            package_manager = "npm"
            if has_package_lock:
                manifest_files.append("package-lock.json")

        try:
            with open(project_dir / "package.json", "r", encoding="utf-8-sig") as f:
                pkg = json.load(f)
            prod_deps = pkg.get("dependencies", {})
            for name, ver in prod_deps.items():
                dependencies.append(DependencyItem(name=name, version=str(ver), dev=False))
            dev_deps = pkg.get("devDependencies", {})
            for name, ver in dev_deps.items():
                dependencies.append(DependencyItem(name=name, version=str(ver), dev=True))
        except Exception:
            pass

    # Python
    elif has_req or has_pyproject or has_pipfile:
        if has_poetry_lock or (has_pyproject and not has_req):
            package_manager = "poetry" if has_poetry_lock else "pip"
            if has_poetry_lock:
                manifest_files.append("poetry.lock")
            manifest_files.append("pyproject.toml")
        elif has_pipfile:
            package_manager = "pipenv"
            manifest_files.append("Pipfile")
        else:
            package_manager = "pip"
            manifest_files.append("requirements.txt")

        if has_req:
            try:
                with open(project_dir / "requirements.txt", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or line.startswith("-"):
                            continue
                        # Match name==1.0.0 or name>=1.0.0 etc.
                        match = re.match(r"^([a-zA-Z0-9_\-\.]+)\s*([=><~^!].*)?$", line)
                        if match:
                            pkg_name = match.group(1)
                            pkg_ver = match.group(2).strip() if match.group(2) else None
                            dependencies.append(DependencyItem(name=pkg_name, version=pkg_ver, dev=False))
            except Exception:
                pass

    elif has_pom:
        package_manager = "maven"
        manifest_files.append("pom.xml")
    elif has_gradle:
        package_manager = "gradle"
        manifest_files.append("build.gradle" if (project_dir / "build.gradle").is_file() else "build.gradle.kts")

    return package_manager, manifest_files, dependencies
