"""
DockMind AI - Python Project Analyzer
Static code analyzer for entry points, ASGI/WSGI applications, ports, and environment variables.
"""

import ast
import os
import re
from pathlib import Path


def analyze_python_project(project_dir: Path, framework: str) -> dict:
    """
    Returns dictionary with:
    - entry_point: str (e.g. "app.main:app" or "main.py")
    - startup_command: str (e.g. "uvicorn app.main:app --host 0.0.0.0 --port 8000")
    - port: int
    - env_vars: list[str]
    - recommended_base: str
    """
    entry_point = ""
    port = 8000 if framework == "FastAPI" else (5000 if framework == "Flask" else 8000)
    env_vars: set[str] = set()

    # Search common candidate files
    candidates = [
        "main.py",
        "app.py",
        "server.py",
        "run.py",
        "wsgi.py",
        "app/main.py",
        "src/main.py",
        "app/app.py",
        "src/app.py",
        "manage.py",
    ]

    found_entry: Path | None = None
    for cand in candidates:
        cand_path = project_dir / cand
        if cand_path.is_file():
            found_entry = cand_path
            entry_point = cand
            break

    # If no candidate matched, find first .py with FastAPI/Flask/run
    if not found_entry:
        for py_path in project_dir.rglob("*.py"):
            if not any(p.startswith(".") for p in py_path.parts) and "venv" not in py_path.parts:
                found_entry = py_path
                entry_point = str(py_path.relative_to(project_dir)).replace("\\", "/")
                break

    app_var_name = "app"
    if found_entry:
        try:
            content = found_entry.read_text(encoding="utf-8", errors="ignore")

            # Look for port in code: e.g. port=8000 or PORT = 5000 or os.getenv("PORT", 8000)
            port_match = re.search(r"port\s*=\s*int\(.*?(\d{3,5})\s*\)", content, re.I)
            if not port_match:
                port_match = re.search(r"port\s*=\s*(\d{3,5})", content, re.I)
            if port_match:
                try:
                    port = int(port_match.group(1))
                except ValueError:
                    pass

            # Detect app var name in FastAPI/Flask
            app_match = re.search(r"^([a-zA-Z0-9_]+)\s*=\s*(?:FastAPI|Flask)\(", content, re.M)
            if app_match:
                app_var_name = app_match.group(1)

            # Env vars
            for env_match in re.finditer(r"os\.(?:environ\.get|getenv)\s*\(\s*['\"]([A-Z0-9_]+)['\"]", content):
                env_vars.add(env_match.group(1))
            for env_match in re.finditer(r"os\.environ\[\s*['\"]([A-Z0-9_]+)['\"]\s*\]", content):
                env_vars.add(env_match.group(1))

        except Exception:
            pass

    # Also scan .env.example if available
    env_example = project_dir / ".env.example"
    if env_example.is_file():
        try:
            for line in env_example.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    var_name = line.split("=", 1)[0].strip()
                    if var_name:
                        env_vars.add(var_name)
        except Exception:
            pass

    # Formulate startup command
    module_path = entry_point.replace("/", ".").replace("\\", ".")
    if module_path.endswith(".py"):
        module_path = module_path[:-3]

    if framework == "FastAPI":
        startup_cmd = f"uvicorn {module_path}:{app_var_name} --host 0.0.0.0 --port {port}"
    elif framework == "Flask":
        startup_cmd = f"python -m flask --app {entry_point} run --host 0.0.0.0 --port {port}"
    elif framework == "Django":
        startup_cmd = f"python manage.py runserver 0.0.0.0:{port}"
    elif framework == "Streamlit":
        port = 8501
        startup_cmd = f"streamlit run {entry_point} --server.port=8501 --server.address=0.0.0.0"
    else:
        startup_cmd = f"python {entry_point or 'main.py'}"

    # Recommended base image: Python 3.12 slim is the modern, secure, lightweight standard
    recommended_base = "python:3.12-slim"

    return {
        "entry_point": entry_point or "main.py",
        "startup_command": startup_cmd,
        "port": port,
        "env_vars": sorted(list(env_vars)),
        "recommended_base": recommended_base,
    }
