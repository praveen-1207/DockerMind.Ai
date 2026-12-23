"""
DockMind AI - Framework Detector
Identifies web frameworks and project paradigms using static analysis and dependency manifests.
"""

import json
from pathlib import Path


def next_app_entry(project_dir: Path) -> str:
    """Recognize the App Router layout even when only source folders were zipped."""
    for folder in ("app", "src/app", "."):
        root = project_dir / folder
        for ext in ("tsx", "jsx", "js", "ts"):
            if (root / f"layout.{ext}").is_file() and (root / f"page.{ext}").is_file():
                return (root / f"page.{ext}").relative_to(project_dir).as_posix()
    return ""


def detect_framework(project_dir: Path) -> tuple[str, str]:
    """
    Returns (primary_language, detected_framework).
    e.g. ("Python", "FastAPI"), ("TypeScript", "Next.js"), ("JavaScript", "Express")
    """
    # 1. Check Python indicators
    py_files = list(project_dir.rglob("*.py"))
    has_requirements = (project_dir / "requirements.txt").is_file()
    has_pyproject = (project_dir / "pyproject.toml").is_file()
    has_pipfile = (project_dir / "Pipfile").is_file()
    has_manage_py = (project_dir / "manage.py").is_file()

    # 2. Check Node/JS indicators
    has_package_json = (project_dir / "package.json").is_file()

    # 3. Check Java indicators
    has_pom = (project_dir / "pom.xml").is_file()
    has_gradle = (project_dir / "build.gradle").is_file() or (project_dir / "build.gradle.kts").is_file()

    # 4. Check Go / Rust
    has_go_mod = (project_dir / "go.mod").is_file()
    has_cargo = (project_dir / "Cargo.toml").is_file()

    # Evaluate Node.js projects
    if has_package_json:
        try:
            with open(project_dir / "package.json", "r", encoding="utf-8-sig") as f:
                pkg_data = json.load(f)
            deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
            scripts = pkg_data.get("scripts", {})

            # Language: check if tsconfig exists or .ts/.tsx files exist
            has_ts = (project_dir / "tsconfig.json").is_file() or any(project_dir.rglob("*.ts")) or any(project_dir.rglob("*.tsx"))
            lang = "TypeScript" if has_ts else "JavaScript"

            if "next" in deps:
                return (lang, "Next.js")
            if "express" in deps and str(scripts.get("start", "")).startswith(("node ", "npm run server")):
                return (lang, "Express")
            if "vite" in deps or (project_dir / "vite.config.ts").is_file() or (project_dir / "vite.config.js").is_file():
                if "react" in deps:
                    return (lang, "React (Vite)")
                return (lang, "Vite")
            if "react" in deps and "react-scripts" in deps:
                return (lang, "Create React App")
            if "express" in deps:
                return (lang, "Express")
            if "nestjs" in deps or "@nestjs/core" in deps:
                return (lang, "NestJS")
            if "fastify" in deps:
                return (lang, "Fastify")
            if "react" in deps:
                return (lang, "React")
            if "vue" in deps:
                return (lang, "Vue.js")

            return (lang, "Node.js")
        except Exception:
            pass

    # Evaluate Python projects
    if py_files or has_requirements or has_pyproject or has_pipfile or has_manage_py:
        if has_manage_py:
            return ("Python", "Django")

        # Scan requirements / pyproject
        req_text = ""
        if has_requirements:
            try:
                with open(project_dir / "requirements.txt", "r", encoding="utf-8", errors="ignore") as f:
                    req_text += f.read().lower()
            except Exception:
                pass
        if has_pyproject:
            try:
                with open(project_dir / "pyproject.toml", "r", encoding="utf-8", errors="ignore") as f:
                    req_text += " " + f.read().lower()
            except Exception:
                pass

        if "fastapi" in req_text:
            return ("Python", "FastAPI")
        if "flask" in req_text:
            return ("Python", "Flask")
        if "django" in req_text:
            return ("Python", "Django")
        if "streamlit" in req_text:
            return ("Python", "Streamlit")

        # Code inspection for imports
        for py_path in py_files[:20]:
            try:
                with open(py_path, "r", encoding="utf-8", errors="ignore") as pf:
                    code = pf.read()
                    if "import fastapi" in code or "from fastapi" in code:
                        return ("Python", "FastAPI")
                    if "import flask" in code or "from flask" in code:
                        return ("Python", "Flask")
                    if "django" in code and "settings" in code:
                        return ("Python", "Django")
            except Exception:
                continue

        return ("Python", "Python Application")

    # Evaluate Java
    if has_pom:
        return ("Java", "Maven")
    if has_gradle:
        return ("Java", "Gradle")

    # Evaluate Go
    if has_go_mod:
        return ("Go", "Go Module")

    # Evaluate Rust
    if has_cargo:
        return ("Rust", "Cargo")

    entry = next_app_entry(project_dir)
    if entry:
        return ("TypeScript" if entry.endswith((".ts", ".tsx")) else "JavaScript", "Next.js (inferred)")

    # Fallback to file extensions
    ext_counts: dict[str, int] = {}
    for p in project_dir.rglob("*"):
        if p.is_file() and not any(part.startswith(".") for part in p.parts):
            ext = p.suffix.lower()
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1

    if ".html" in ext_counts and ext_counts[".html"] > 0:
        return ("HTML/CSS/JS", "Static Website")

    return ("Generic", "Unknown Framework")
