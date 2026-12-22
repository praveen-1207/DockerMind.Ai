"""
DockMind AI - Dockerfile Service
Generates production-grade, multi-stage, security-hardened Dockerfiles, .dockerignore and docker-compose.yml.
"""

import json
import re
from backend.app.schemas.configuration import GenerateDockerConfigRequest, DockerConfigResponse
from backend.app.services.project_service import get_project_dir, get_session_dir


def generate_dockerfile_python(
    framework: str,
    entry_point: str,
    startup_command: str,
    port: int,
    base_image: str,
    non_root: bool,
    has_requirements: bool,
    has_pyproject: bool,
) -> tuple[str, list[str]]:
    notes = [
        "Base image python:3.12-slim provides a lightweight Debian foundation with minimal CVE footprint.",
        "PYTHONDONTWRITEBYTECODE=1 and PYTHONUNBUFFERED=1 ensure clean container logging.",
    ]

    lines = [
        f"FROM {base_image}",
        "",
        "# Set environment variables for clean logging and security",
        "ENV PYTHONDONTWRITEBYTECODE=1 \\",
        "    PYTHONUNBUFFERED=1 \\",
        "    PIP_NO_CACHE_DIR=1 \\",
        "    PIP_DISABLE_PIP_VERSION_CHECK=1",
        "",
        "# Set working directory",
        "WORKDIR /app",
        "",
        "# Install system dependencies if required",
        "RUN apt-get update && apt-get install -y --no-install-recommends \\",
        "    curl \\",
        "    && rm -rf /var/lib/apt/lists/*",
        "",
    ]

    if has_requirements:
        notes.append("Leveraged layer caching: installed requirements.txt before copying source code.")
        lines.extend([
            "# Copy and install dependencies first for optimal Docker layer caching",
            "COPY requirements.txt .",
            "RUN pip install --no-cache-dir -r requirements.txt",
            "",
        ])
    elif has_pyproject:
        notes.append("Configured Poetry/flit package installation with layer caching.")
        lines.extend([
            "COPY . .",
            "RUN pip install --no-cache-dir .",
            "",
        ])

    lines.extend([
        "# Copy application source code",
        "COPY . .",
        "",
    ])

    if non_root:
        notes.append("Created unprivileged 'appuser' to adhere to Docker CIS security benchmarks.")
        lines.extend([
            "# Create a non-privileged system user for container security",
            "RUN addgroup --system --gid 1001 appgroup && \\",
            "    adduser --system --uid 1001 --gid 1001 --no-create-home appuser && \\",
            "    chown -R appuser:appgroup /app",
            "",
            "USER appuser",
            "",
        ])

    lines.extend([
        f"# Expose container port",
        f"EXPOSE {port}",
        "",
        f"# Container startup command",
        "CMD " + json.dumps(["sh", "-c", startup_command]),
    ])

    return "\n".join(lines), notes


def generate_dockerfile_node(
    framework: str,
    port: int,
    base_image: str,
    non_root: bool,
    use_multistage: bool,
    pkg_manager: str,
) -> tuple[str, list[str]]:
    notes = []

    if not use_multistage and any(label in framework for label in ("Vite", "React", "Next.js")):
        notes.append("Single stage keeps build tools. Check your build and start scripts.")
        command = "npm start" if "Next.js" in framework else f"npm run preview -- --host 0.0.0.0 --port {port}"
        lines = [f"FROM {base_image}", "WORKDIR /app", "COPY . .",
                 "RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi",
                 "RUN npm run build", f"ENV PORT={port}"]
        if non_root:
            lines.append("USER node")
        lines.extend([f"EXPOSE {port}", "CMD " + json.dumps(["sh", "-c", command])])
        return "\n".join(lines), notes

    if "React" in framework or "Vite" in framework:
        notes.append("Multi-stage build: Stage 1 builds static assets on Node; Stage 2 serves via high-performance Nginx Alpine.")
        dockerfile = f"""# Stage 1: Build static assets
FROM node:22-alpine AS builder

WORKDIR /app

# Copy dependency manifests
COPY package*.json ./


# Install dependencies
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Copy project source
COPY . .

# Build production bundle
RUN npm run build

# Stage 2: Production Nginx Server
FROM nginxinc/nginx-unprivileged:alpine
USER 101

# Copy built artifacts from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Expose port
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
"""
        return dockerfile.strip(), notes

    elif "Next.js" in framework:
        notes.append("Next.js standalone multi-stage build: minifies runtime footprint from ~1GB to <120MB.")
        dockerfile = f"""# Stage 1: Dependencies
FROM node:22-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Stage 2: Builder
FROM node:22-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# Stage 3: Runner
FROM node:22-alpine AS runner
WORKDIR /app

ENV NODE_ENV=production
ENV PORT={port}
ENV HOSTNAME="0.0.0.0"

RUN addgroup --system --gid 1001 nodejs && \\
    adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE {port}

CMD ["node", "server.js"]
"""
        return dockerfile.strip(), notes

    else:
        # Standard Node / Express
        notes.append("Single-stage lightweight Node Alpine build with non-root node user.")
        dockerfile = f"""FROM {base_image}

WORKDIR /app

ENV NODE_ENV=production

COPY package*.json ./
RUN if [ -f package-lock.json ]; then npm ci --omit=dev; else npm install --omit=dev; fi

COPY . .

{'''# Run as default unprivileged node user
USER node
''' if non_root else ''}
EXPOSE {port}

CMD ["npm", "start"]
"""
        return dockerfile.strip(), notes


def generate_dockerignore() -> str:
    return """# Version control
.git
.gitignore

# Package dependencies
node_modules/
.venv/
venv/
env/
__pycache__/
*.py[cod]
*$py.class

# Build artifacts
dist/
build/
.next/
out/
target/
*.egg-info/

# Environment files and credentials (CRITICAL SECURITY)
.env
.env.*
!.env.example
*.pem
*.key
*.id_rsa
*.credentials

# Logs and temporary files
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.DS_Store
Thumbs.db
.idea/
.vscode/
"""


def generate_docker_compose(project_name: str, port: int, env_vars: list[str]) -> str:
    clean_name = "".join(c if c.isalnum() or c in "-_" else "-" for c in project_name.lower())
    env_section = ""
    if env_vars:
        env_lines = [f"      - {var}=${{{var}:-}}" for var in env_vars[:10] if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var)]
        env_section = "\n    environment:\n" + "\n".join(env_lines)

    return f"""version: '3.8'

services:
  {clean_name}:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: {clean_name}-app
    restart: unless-stopped
    ports:
      - "127.0.0.1:{port}:{port}"{env_section}
    deploy:
      resources:
        limits:
          cpus: '1.5'
          memory: 1024M
"""


def generate_configurations_for_session(
    req: GenerateDockerConfigRequest,
    analysis_data: dict,
) -> DockerConfigResponse:
    framework = analysis_data.get("framework", "Python Application")
    language = analysis_data.get("language", "Python")
    port = req.port_override or analysis_data.get("port", 8000)
    base_image = req.base_image_override or analysis_data.get("recommended_base_image", "python:3.12-slim")
    startup_cmd = req.startup_command_override or analysis_data.get("startup_command", "python main.py")
    entry_point = analysis_data.get("entry_point", "main.py")
    pkg_manager = analysis_data.get("package_manager", "pip")
    dep_files = analysis_data.get("dependency_files", [])

    if language == "Python":
        dockerfile, notes = generate_dockerfile_python(
            framework=framework,
            entry_point=entry_point,
            startup_command=startup_cmd,
            port=port,
            base_image=base_image,
            non_root=req.non_root,
            has_requirements="requirements.txt" in dep_files,
            has_pyproject="pyproject.toml" in dep_files,
        )
    elif language in ("JavaScript", "TypeScript"):
        dockerfile, notes = generate_dockerfile_node(
            framework=framework,
            port=port,
            base_image=base_image,
            non_root=req.non_root,
            use_multistage=req.use_multistage,
            pkg_manager=pkg_manager,
        )
    else:
        # Generic fallback
        dockerfile = f"""FROM {base_image}
WORKDIR /app
COPY . .
EXPOSE {port}
CMD {json.dumps(["sh", "-c", startup_cmd])}
"""
        notes = ["Generic single-stage Dockerfile generated."]

    if language in ("JavaScript", "TypeScript") and "CMD [" in dockerfile:
        if 'CMD ["npm", "start"]' in dockerfile:
            dockerfile = dockerfile.replace('CMD ["npm", "start"]', "CMD " + json.dumps(["sh", "-c", startup_cmd]))
        if pkg_manager != "npm":
            notes.append("This template uses npm. Adapt package installation for your lockfile before building.")
    if "FROM nginxinc/nginx-unprivileged:" in dockerfile:
        port = 8080
        base_image = "nginxinc/nginx-unprivileged:alpine"
        notes.append("The static server listens on port 8080.")
    dockerignore = generate_dockerignore()
    docker_compose = generate_docker_compose(
        project_name=analysis_data.get("project_name", "app"),
        port=port,
        env_vars=analysis_data.get("env_variables", []),
    ) if req.include_compose else None

    # Write files into session repo directory for immediate build or editing
    project_dir = get_project_dir(req.session_id)
    if project_dir.exists():
        session_dir = get_session_dir(req.session_id)
        (session_dir / "report.md").unlink(missing_ok=True)
        (session_dir / "generated-compose").write_text("yes" if docker_compose else "no", encoding="ascii")
        (project_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8")
        (project_dir / ".dockerignore").write_text(dockerignore, encoding="utf-8")
        if docker_compose:
            (project_dir / "docker-compose.yml").write_text(docker_compose, encoding="utf-8")

    return DockerConfigResponse(
        session_id=req.session_id,
        dockerfile=dockerfile,
        dockerignore=dockerignore,
        docker_compose=docker_compose,
        base_image=base_image,
        port=port,
        strategy_notes=notes,
    )
