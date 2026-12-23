"""
DockMind AI - Node.js / TypeScript Project Analyzer
Analyzes package.json, scripts, frameworks, ports, and multi-stage build requirements.
"""

import json
import re
from pathlib import Path


def analyze_node_project(project_dir: Path, framework: str) -> dict:
    pkg_file = project_dir / "package.json"
    port = 3000
    entry_point = "package.json"
    startup_cmd = "npm start"
    env_vars: set[str] = set()
    recommended_base = "node:22-alpine"

    if pkg_file.is_file():
        try:
            with open(pkg_file, "r", encoding="utf-8-sig") as f:
                data = json.load(f)

            scripts = data.get("scripts", {})
            main_field = data.get("main")

            if "start" in scripts:
                startup_cmd = "npm start"
            elif "preview" in scripts and "Vite" in framework:
                startup_cmd = "npm run preview -- --host 0.0.0.0 --port 3000"
            elif "dev" in scripts:
                startup_cmd = "npm run dev"

            # Entry point detection
            if (isinstance(main_field, str)
                    and re.fullmatch(r"(?:\./)?[A-Za-z0-9_-][A-Za-z0-9_./-]{0,200}", main_field)
                    and ".." not in main_field.split("/")
                    and (project_dir / main_field).is_file()):
                entry_point = main_field
            elif (project_dir / "src/main.tsx").is_file():
                entry_point = "src/main.tsx"
            elif (project_dir / "src/index.ts").is_file():
                entry_point = "src/index.ts"
            elif (project_dir / "src/index.js").is_file():
                entry_point = "src/index.js"
            elif (project_dir / "server.js").is_file():
                entry_point = "server.js"
            elif (project_dir / "app.js").is_file():
                entry_point = "app.js"

            # Determine port based on framework and start script
            if "Next.js" in framework:
                port = 3000
                startup_cmd = "npm start"
            elif "React (Vite)" in framework or "Vite" in framework:
                # Production build: served via nginx or vite preview
                port = 80
            elif "Express" in framework:
                port = 3000
                if "start" not in scripts and entry_point.endswith(".js"):
                    startup_cmd = f"node {entry_point}"
                elif entry_point.endswith(".ts"):
                    startup_cmd = "npm start"

            # Inspect code for PORT
            for file_path in list(project_dir.glob("*.js")) + list(project_dir.glob("src/**/*.ts")):
                try:
                    c = file_path.read_text(encoding="utf-8", errors="ignore")
                    m = re.search(r"process\.env\.PORT\s*\|\|\s*(\d{2,5})", c)
                    if m:
                        port = int(m.group(1))
                        break
                except Exception:
                    pass

        except Exception:
            pass

    # Check .env.example
    env_example = project_dir / ".env.example"
    if env_example.is_file():
        try:
            for line in env_example.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    v = line.split("=", 1)[0].strip()
                    if v:
                        env_vars.add(v)
        except Exception:
            pass

    return {
        "entry_point": entry_point,
        "startup_command": startup_cmd,
        "port": port,
        "env_vars": sorted(list(env_vars)),
        "recommended_base": recommended_base,
    }
