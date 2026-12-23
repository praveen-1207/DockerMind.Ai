"""
DockMind AI - Docker Security Audit Service
Performs static analysis of Dockerfiles, .dockerignore and workspace context.
Detects hardcoded secrets, root user execution, dangerous instructions, and unmasked credentials.
"""

import re
from pathlib import Path
from backend.app.schemas.security import SecurityAuditIssue, SecurityAuditResponse
from backend.app.services.project_service import active_dir, get_project_dir, get_session_dir
from backend.app.services.confidentiality import scan_project


# Secret detection patterns (Values are strictly masked in output)
SECRET_PATTERNS = [
    (
        "SEC-001",
        "AWS Access Key Detected",
        r"(?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}",
        "critical",
        "Found hardcoded AWS Access Key. Pass credentials dynamically at runtime using IAM roles or Docker secrets.",
    ),
    (
        "SEC-002",
        "Private Key Embedded in Build Context",
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
        "critical",
        "Private key file detected. Private keys must never be committed to source code or baked into container layers.",
    ),
    (
        "SEC-003",
        "Hardcoded Password or Secret Token",
        r"(?:password|passwd|api_key|apikey|secret_key|secret_token)\s*=\s*['\"][a-zA-Z0-9_\-\.\$\@\#\!\%]{6,}['\"]",
        "high",
        "Hardcoded credentials detected in configuration. Use environment variables (.env files added to .dockerignore) or runtime secrets.",
    ),
    (
        "SEC-004",
        "JWT Token Embedded",
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
        "high",
        "Hardcoded JSON Web Token detected. Authentication tokens must be supplied via runtime authorization headers.",
    ),
]


def audit_session_security(session_id: str, dockerfile_text: str = "", dockerignore_text: str = "") -> SecurityAuditResponse:
    session = get_session_dir(session_id)
    project_dir = active_dir(session_id)
    snapshot = session / "audit.json"
    if snapshot.is_file():
        original = SecurityAuditResponse.model_validate_json(snapshot.read_bytes())
        if not dockerfile_text and not (project_dir / "Dockerfile").is_file():
            return original
        issues = [issue for issue in original.issues if issue.rule_id.startswith("CONF-")]
    else:
        issues = scan_project(get_project_dir(session_id))

    # Read from workspace if not provided
    for name in ("Dockerfile", ".dockerignore"):
        path = project_dir / name
        if path.is_file() and path.stat().st_size > 65536:
            raise ValueError("File exceeds inspection limit.")
    if not dockerfile_text and (project_dir / "Dockerfile").is_file():
        dockerfile_text = (project_dir / "Dockerfile").read_text(encoding="utf-8", errors="ignore")
    if not dockerignore_text and (project_dir / ".dockerignore").is_file():
        dockerignore_text = (project_dir / ".dockerignore").read_text(encoding="utf-8", errors="ignore")

    if len(dockerfile_text) > 65536 or len(dockerignore_text) > 65536:
        raise ValueError("Dockerfile or ignore file exceeds 64 KiB.")
    if len(dockerfile_text.splitlines()) > 2000:
        raise ValueError("Too many Dockerfile lines.")

    def flag(code: str, title: str, advice: str, severity="medium", line=None):
        issues.append(SecurityAuditIssue(rule_id=code, title=title, description=title,
                                        recommendation=advice, severity=severity, file="Dockerfile", line=line))

    stages = 0
    health = False
    layers = 0
    for idx, raw in enumerate(dockerfile_text.splitlines(), 1):
        words = raw.split()
        if not words or words[0].startswith("#"):
            continue
        op = words[0].upper()
        if op == "FROM":
            image = next((w for w in words[1:] if not w.startswith("--")), "")
            if image:
                stages += 1
                health = False
                if image != "scratch" and "@sha256:" not in image:
                    flag("IMG-01", "Base image has no digest", "Review the image and pin a trusted digest.", "low", idx)
        if op == "HEALTHCHECK":
            health = len(words) > 1 and words[1].upper() != "NONE"
        if op in {"RUN", "ADD", "COPY"}:
            layers += 1
        if op in {"ENV", "ARG"} and re.search(r"(token|secret|password|passwd|api[_-]?key|private_key)\s*(=|\s|$)", raw, re.I):
            flag("SEC-010", "Potential secret variable", "Use build secret mounts or runtime secrets.", "high", idx)
        if op == "COPY" and "." in words[1:-1] and not dockerignore_text.strip():
            flag("COPY-01", "Entire context copied without exclusions", "Limit COPY sources.", "high", idx)
        if op == "RUN":
            if re.search(r"\bchmod\b.*\b0?777\b", raw):
                flag("PERM-01", "World-writable files", "Grant only the required permissions.", "high", idx)
            if "--security=insecure" in raw or "setcap " in raw:
                flag("CAP-01", "Expanded privileges", "Review capabilities and remove unnecessary privileges.", "high", idx)
            if "apt-get install" in raw and "--no-install-recommends" not in raw:
                flag("PKG-01", "Recommended packages included", "Review --no-install-recommends.", "low", idx)
    if not stages:
        flag("IMG-00", "No base image found", "Provide a Dockerfile with FROM.", "high")
    if not health:
        flag("HEALTH-01", "No final stage health check", "Configure a meaningful probe in Docker or the platform.", "low")
    if layers > 20:
        flag("LAYERS-01", "Many filesystem layers", "Review repeated installation steps.", "low")
    if stages == 1 and re.search(r"\b(gcc|build-essential|npm run build)\b", dockerfile_text):
        flag("STAGE-01", "Build tools in a single stage", "Consider a separate build stage.", "low")

    if dockerfile_text:
        lines = dockerfile_text.splitlines()

        # Check for non-root user
        has_user_instruction = False
        runs_as_root = False
        for idx, line in enumerate(lines, 1):
            parts = line.split(None, 1)
            if len(parts) < 2:
                continue
            op, args = parts[0].upper(), parts[1]
            stripped = op + " " + args
            if op == "FROM":
                has_user_instruction = runs_as_root = False
            if op == "USER":
                has_user_instruction = True
                user = args.split()[0].split(":")[0].lower()
                runs_as_root = user == "root" or not user.strip("0") or user.startswith("$")

            if op == "ADD":
                issues.append(
                    SecurityAuditIssue(
                        severity="medium",
                        rule_id="DOCK-001",
                        title="Unnecessary ADD Instruction",
                        description="Instruction 'ADD' can extract tar archives unexpectedly and fetch remote files insecurely.",
                        file="Dockerfile",
                        line=idx,
                        recommendation="Use 'COPY' instead of 'ADD' for copying local files and directories.",
                    )
                )

            # Check for unpinned latest tag
            if stripped.startswith("FROM ") and ":latest" in stripped:
                issues.append(
                    SecurityAuditIssue(
                        severity="low",
                        rule_id="DOCK-002",
                        title="Unpinned 'latest' Base Image Tag",
                        description="Base image uses the ':latest' tag, causing non-deterministic builds.",
                        file="Dockerfile",
                        line=idx,
                        recommendation="Pin base images to explicit version or digest (e.g. python:3.12-slim or node:20-alpine).",
                    )
                )

            # Check for sudo inside container
            if "sudo " in stripped:
                issues.append(
                    SecurityAuditIssue(
                        severity="high",
                        rule_id="DOCK-003",
                        title="Sudo Executed in Container Layer",
                        description="The 'sudo' command should not be used in container images. Run package managers as root in early layers, then switch to USER.",
                        file="Dockerfile",
                        line=idx,
                        recommendation="Remove sudo and execute necessary root commands before switching to the unprivileged user.",
                    )
                )

            # Check for pipe to bash: curl ... | bash
            if re.search(r"(?:curl|wget)\s+.*\|\s*(?:bash|sh)", stripped):
                issues.append(
                    SecurityAuditIssue(
                        severity="high",
                        rule_id="DOCK-004",
                        title="Unverified Script Piped to Shell",
                        description="Piping curl or wget directly into sh/bash can execute arbitrary untrusted code without checksum validation.",
                        file="Dockerfile",
                        line=idx,
                        recommendation="Download the package via package manager (apt/apk) or verify SHA256 checksums before execution.",
                    )
                )

            # Check for hardcoded secrets in ENV or ARG
            if stripped.startswith("ENV ") or stripped.startswith("ARG "):
                for rule_id, title, pattern, severity, rec in SECRET_PATTERNS:
                    if re.search(pattern, stripped, re.I):
                        issues.append(
                            SecurityAuditIssue(
                                severity=severity,
                                rule_id=rule_id,
                                title=title,
                                description="Sensitive token or secret credential detected in Dockerfile layer.",
                                file="Dockerfile",
                                line=idx,
                                recommendation=rec,
                            )
                        )

        if not has_user_instruction or runs_as_root:
            issues.append(
                SecurityAuditIssue(
                    severity="high",
                    rule_id="DOCK-005",
                    title="Final stage lacks an explicit non-root user",
                    description="The container does not switch to an unprivileged user (missing 'USER appuser'). In case of container breakout, root privileges are exposed.",
                    file="Dockerfile",
                    line=None,
                    recommendation="Add 'RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser' and 'USER appuser'.",
                )
            )

    # 2. Audit .dockerignore completeness
    if not dockerignore_text:
        issues.append(
            SecurityAuditIssue(
                severity="high",
                rule_id="SEC-101",
                title="Missing .dockerignore File",
                description="No .dockerignore file was detected. Sensitive local files (.env, .git, keys, caches) may leak into the build context.",
                file=".dockerignore",
                line=None,
                recommendation="Create a .dockerignore file excluding .git, node_modules, .env, and credentials.",
            )
        )
    else:
        ignore_lines = [l.strip() for l in dockerignore_text.splitlines() if l.strip() and not l.startswith("#")]
        critical_ignores = [".git", ".env", "node_modules", ".venv"]
        for item in critical_ignores:
            if item not in [rule.strip("/") for rule in ignore_lines] or "!" + item in ignore_lines:
                issues.append(
                    SecurityAuditIssue(
                        severity="medium",
                        rule_id=f"SEC-102-{item}",
                        title=f"'{item}' Missing from .dockerignore",
                        description=f"Rule '{item}' is omitted from .dockerignore. This increases image size and risks secret exposure.",
                        file=".dockerignore",
                        line=None,
                        recommendation=f"Add '{item}' to .dockerignore.",
                    )
                )

    # 3. Check for lingering real .env file in workspace
    if project_dir.exists():
        env_file = project_dir / ".env"
        if env_file.is_file():
            issues.append(
                SecurityAuditIssue(
                    severity="high",
                    rule_id="SEC-201",
                    title="Active .env File Present in Workspace",
                    description="An active .env file exists in the repository. Ensure it is excluded from build context via .dockerignore.",
                    file=".env",
                    line=None,
                    recommendation="Remove production secrets from local repository workspace and ensure .dockerignore includes '.env'.",
                )
            )

    # Calculate Score
    critical_count = sum(1 for i in issues if i.severity == "critical")
    high_count = sum(1 for i in issues if i.severity == "high")
    medium_count = sum(1 for i in issues if i.severity == "medium")
    low_count = sum(1 for i in issues if i.severity == "low")

    # Penalty scoring: Start at 100
    penalty = (critical_count * 30) + (high_count * 15) + (medium_count * 7) + (low_count * 2)
    score = max(0, 100 - penalty)
    passed = critical_count == 0 and high_count == 0

    return SecurityAuditResponse(
        passed=passed,
        score=score,
        critical_count=critical_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        issues=issues,
    )
