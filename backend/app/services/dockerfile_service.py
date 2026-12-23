"""
DockMind AI - Dockerfile Service
Generates production-grade, multi-stage, security-hardened Dockerfiles, .dockerignore and docker-compose.yml.
"""

import json
import re
from backend.app.schemas.configuration import GenerateDockerConfigRequest, DockerConfigResponse
from backend.app.services.project_service import generated_dir, get_session_dir
from backend.app.services.output_policy import validate_output
from backend.app.services.confidentiality import SENSITIVE_NAMES, EXTENSIONS, scan_project
from backend.app.services.project_service import get_project_dir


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
        "The Python template assumes a Debian-compatible base. Review its version and digest.",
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
        "CMD " + json.dumps(startup_command.split()),
    ])

    return "\n".join(lines), notes


def generate_dockerfile_node(
    framework: str,
    port: int,
    base_image: str,
    non_root: bool,
    use_multistage: bool,
    pkg_manager: str,
    has_build: bool = False,
    next_standalone: bool = False,
) -> tuple[str, list[str]]:
    notes = []

    if framework == "Next.js" and not next_standalone:
        # Standard Next builds use next start and do not contain .next/standalone.
        lines = [f"FROM {base_image} AS builder", "WORKDIR /app", "COPY package*.json ./",
                 "RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi",
                 "COPY . .", "RUN npm run build" if has_build else "RUN ./node_modules/.bin/next build"]
        if use_multistage:
            lines.extend([f"FROM {base_image} AS runner", "WORKDIR /app",
                          "COPY --from=builder --chown=node:node /app/ ./"])
        elif non_root:
            lines.append("RUN chown -R node:node .next")
        lines.extend(["ENV NODE_ENV=production", f"ENV PORT={port}"])
        if non_root:
            lines.append("USER node")
        lines.extend([f"EXPOSE {port}", 'CMD ["npm", "start"]'])
        return "\n".join(lines), ["Standard Next.js build. Verify the start command and runtime environment."]

    if not use_multistage and any(label in framework for label in ("Vite", "React")):
        notes.append("Single stage keeps build tools. Check your build and start scripts.")
        command = f"npm run preview -- --host 0.0.0.0 --port {port}"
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
COPY --from=builder /app/{"build" if framework == "Create React App" else "dist"} /usr/share/nginx/html

# Expose port
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
"""
        return dockerfile.strip(), notes

    elif "Next.js" in framework:
        notes.append("Next.js standalone output detected. Verify the build script.")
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
RUN mkdir -p public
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
        if has_build:
            notes.append("Install build tools before compiling, then prune development dependencies.")
            lines = [f"FROM {base_image}", "WORKDIR /app", "COPY package*.json ./",
                     "RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi",
                     "COPY . .", "RUN npm run build", "RUN npm prune --omit=dev",
                     "ENV NODE_ENV=production", f"ENV PORT={port}"]
            if non_root:
                lines.append("USER node")
            lines.extend([f"EXPOSE {port}", 'CMD ["npm", "start"]'])
            return "\n".join(lines), notes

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
**/.env*
**/.git
**/.docker
**/.aws
**/.ssh
**/.azure
**/.gnupg
**/.gcloud
**/.kube
**/service-account*
**/application_default_credentials*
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
""" + "".join("**/" + name + "\n" for name in sorted(SENSITIVE_NAMES)) + "".join(
        "**/*" + suffix + "\n" for suffix in EXTENSIONS
    )


def generate_docker_compose(project_name: str, port: int, env_vars: list[str]) -> str:
    clean_name = "".join(c if c.isalnum() or c in "-_" else "-" for c in project_name.lower())
    # Do not forward source environment variables or credentials into containers.
    return f"""services:
  {clean_name}:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: {clean_name}-app
    restart: "no"
    ports:
      - "127.0.0.1:{port}:{port}"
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
    # Older clients echo the detected command even when the user never edited it.
    override = req.startup_command_override
    if override == analysis_data.get("startup_command"):
        override = None
    startup_cmd = override or analysis_data.get("startup_command", "python main.py")
    entry_point = analysis_data.get("entry_point", "main.py")
    pkg_manager = analysis_data.get("package_manager", "pip")
    dep_files = analysis_data.get("dependency_files", [])

    session_dir = get_session_dir(req.session_id)
    private = (session_dir / ".private").is_file()
    if (not 1 <= port <= 65535 or not startup_cmd.strip() or len(startup_cmd) > 512
            or (language in {"Python", "JavaScript", "TypeScript"} or override)
            and not re.fullmatch(r"[a-zA-Z0-9_./:@= +,-]+", startup_cmd)):
        raise ValueError("Invalid port or command")
    if private and (not req.non_root or req.base_image_override
                    or (req.startup_command_override and req.startup_command_override != analysis_data["startup_command"])):
        raise ValueError("Only generated private templates are supported")
    if req.port_override:
        startup_cmd = re.sub(r"(--port(?:=| )|0.0.0.0:|--server.port=)\d+", lambda m: m[1] + str(port), startup_cmd)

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
            has_build=analysis_data.get("has_node_build", False),
            next_standalone=analysis_data.get("next_standalone", False),
        )
    elif base_image.startswith("nginx") and not override:
        base_image = "nginxinc/nginx-unprivileged:alpine"
        port = 8080
        dockerfile = f'FROM {base_image}\nCOPY . /usr/share/nginx/html\nUSER 101\nEXPOSE 8080\nCMD ["nginx", "-g", "daemon off;"]'
        notes = ["Generic static files only. Confirm an index page exists and review the build context."]
    else:
        # Generic fallback
        dockerfile = f"""FROM {base_image}
WORKDIR /app
COPY . .
USER 10001:10001
EXPOSE {port}
CMD {json.dumps(startup_cmd.split())}
"""
        notes = ["Generic single-stage Dockerfile generated."]

    if language in ("JavaScript", "TypeScript") and "CMD [" in dockerfile:
        if 'CMD ["npm", "start"]' in dockerfile:
            dockerfile = dockerfile.replace('CMD ["npm", "start"]', "CMD " + json.dumps(startup_cmd.split()))
        if pkg_manager != "npm":
            notes.append("This template uses npm. Adapt package installation for your lockfile before building.")
    if "FROM nginxinc/nginx-unprivileged:" in dockerfile:
        port = 8080
        base_image = "nginxinc/nginx-unprivileged:alpine"
        notes.append("The static server listens on port 8080.")
    dockerignore = generate_dockerignore()
    if private:
        redacted = json.loads((session_dir / "audit.json").read_text(encoding="utf8"))
        sensitive = any(item["rule_id"].startswith("CONF-") for item in redacted["issues"])
    else:
        sensitive = bool(scan_project(get_project_dir(req.session_id)))
    if sensitive:
        dockerignore += "\n# Sensitive input detected. Clean the project and regenerate before building.\n**\n"
        notes.append("Sensitive files or values detected. Build context blocked. Remove secrets and reimport.")
    if language == "Python" and not dep_files:
        notes.append("No dependency manifest detected. Verify imports and provide dependency pins.")
    if language in {"JavaScript", "TypeScript"} and "package-lock.json" not in dep_files:
        notes.append("No npm lockfile detected. Review and pin dependencies before building.")
    docker_compose = generate_docker_compose(
        project_name=analysis_data.get("project_name", "app"),
        port=port,
        env_vars=analysis_data.get("env_variables", []),
    ) if req.include_compose else None

    validate_output(dockerfile, dockerignore, docker_compose)
    notes.append("Static template only. Verify dependencies, startup command, image digest and port before use.")
    if private:
        notes.append("Private source removed. Startup paths are generic assumptions. Verify locally.")
    project_dir = generated_dir(req.session_id)
    project_dir.mkdir(exist_ok=True, mode=0o700)
    if project_dir.is_dir():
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
