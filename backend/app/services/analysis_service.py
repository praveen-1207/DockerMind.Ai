"""
DockMind AI - Analysis Service
Orchestrates framework detection, dependency parsing, port sniffers, and structural mapping.
"""

import json
import re
from backend.app.services.confidentiality import has_secret
from backend.app.services.project_service import get_session_dir
from backend.app.schemas.analysis import ProjectAnalysisResponse, DependencyItem
from backend.app.services.project_service import get_project_dir, build_file_tree
from backend.app.analyzers.framework_detector import detect_framework
from backend.app.analyzers.dependency_detector import detect_dependencies_and_manager
from backend.app.analyzers.python_analyzer import analyze_python_project
from backend.app.analyzers.node_analyzer import analyze_node_project


def analyze_session_project(session_id: str, project_name: str = "") -> ProjectAnalysisResponse:
    session = get_session_dir(session_id)
    if (session / "analysis.json").is_file():
        return ProjectAnalysisResponse.model_validate_json((session / "analysis.json").read_bytes())
    private = (session / ".private").is_file()
    project_dir = get_project_dir(session_id)
    if not project_dir.exists():
        raise FileNotFoundError(f"Project directory for session {session_id} not found.")

    manifest = project_dir / "package.json"
    package = {}
    if manifest.exists():
        if not manifest.is_file():
            raise ValueError("Invalid manifest")
        try:
            package = json.loads(manifest.read_text(encoding="utf-8-sig"))
        except (UnicodeError, RecursionError) as exc:
            raise ValueError("Invalid manifest") from exc
        if not isinstance(package, dict) or any(
            not isinstance(package.get(field, {}), dict)
            for field in ("dependencies", "devDependencies", "scripts")
        ):
            raise ValueError("Invalid manifest")

    # 1. Detect Framework and Language
    language, framework = detect_framework(project_dir)

    # 2. Detect Dependencies & Manager
    package_manager, dependency_files, dependencies = detect_dependencies_and_manager(project_dir)

    # 3. Deep language specific analysis
    if language == "Python":
        details = analyze_python_project(project_dir, framework)
    elif language in ("JavaScript", "TypeScript") or "Vite" in framework or "Next" in framework:
        details = analyze_node_project(project_dir, framework)
    elif language == "Java":
        details = {
            "entry_point": "pom.xml" if package_manager == "maven" else "build.gradle",
            "startup_command": "java -jar target/app.jar",
            "port": 8080,
            "env_vars": ["PORT", "JAVA_OPTS"],
            "recommended_base": "eclipse-temurin:21-jre-alpine",
        }
    else:
        details = {
            "entry_point": "index.html" if (project_dir / "index.html").is_file() else "",
            "startup_command": "nginx -g 'daemon off;'",
            "port": 80,
            "env_vars": [],
            "recommended_base": "nginx:alpine",
        }

    # 4. Check for existing docker configs
    has_dockerfile = (project_dir / "Dockerfile").is_file()
    has_compose = (project_dir / "docker-compose.yml").is_file() or (project_dir / "docker-compose.yaml").is_file()

    # 5. Build structure tree
    structure_tree = [] if private else build_file_tree(project_dir, max_depth=3)
    if has_secret(details["entry_point"]) or has_secret(details["startup_command"]):
        raise ValueError("Unsafe project metadata")
    dependencies = [item for item in dependencies[:50]
                    if re.fullmatch(r"[@a-zA-Z0-9_./-]{1,128}", item.name) and not has_secret(item.name)]
    for item in dependencies:
        if item.version and (has_secret(item.version) or not re.fullmatch(r"[~^0-9*.<> =|-]{1,40}", item.version)):
            item.version = None
    if private:
        # Expose framework-level facts only. Never reflect arbitrary filenames or scripts.
        dependencies = []
        details["env_vars"] = []
        details["entry_point"] = ""
        details["startup_command"] = {
            "Python": "uvicorn main:app --host 0.0.0.0 --port " + str(details["port"])
                      if "fastapi" in framework.lower() else "python main.py",
            "JavaScript": "npm start", "TypeScript": "npm start", "Java": "java -jar target/app.jar",
        }.get(language, "nginx -g 'daemon off;'")

    final_name = project_name or project_dir.name or "dockmind-project"

    return ProjectAnalysisResponse(
        session_id=session_id,
        project_name=final_name,
        language=language,
        framework=framework,
        package_manager=package_manager,
        dependency_files=dependency_files,
        dependencies=dependencies[:50],  # Limit to top 50 for clean UI
        entry_point=details["entry_point"],
        startup_command=details["startup_command"],
        port=details["port"],
        env_variables=[v for v in details["env_vars"] if re.fullmatch(r"[A-Z_][A-Z0-9_]{0,80}", v)
                       and not has_secret(v)],
        private_snapshot=private,
        has_node_build=manifest.is_file() and bool(package.get("scripts", {}).get("build")),
        has_dockerfile=has_dockerfile,
        has_compose=has_compose,
        structure_tree=structure_tree,
        recommended_base_image=details["recommended_base"],
    )
