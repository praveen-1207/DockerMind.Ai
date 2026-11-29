"""
DockMind AI - Analysis Service
Orchestrates framework detection, dependency parsing, port sniffers, and structural mapping.
"""

from pathlib import Path
from backend.app.schemas.analysis import ProjectAnalysisResponse, DependencyItem
from backend.app.services.project_service import get_project_dir, build_file_tree
from backend.app.analyzers.framework_detector import detect_framework
from backend.app.analyzers.dependency_detector import detect_dependencies_and_manager
from backend.app.analyzers.python_analyzer import analyze_python_project
from backend.app.analyzers.node_analyzer import analyze_node_project


def analyze_session_project(session_id: str, project_name: str = "") -> ProjectAnalysisResponse:
    project_dir = get_project_dir(session_id)
    if not project_dir.exists():
        raise FileNotFoundError(f"Project directory for session {session_id} not found.")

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
    structure_tree = build_file_tree(project_dir, max_depth=3)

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
        env_variables=details["env_vars"],
        has_dockerfile=has_dockerfile,
        has_compose=has_compose,
        structure_tree=structure_tree,
        recommended_base_image=details["recommended_base"],
    )
