"""
DockMind AI - Docker Security Audit Service
Performs static analysis of Dockerfiles, .dockerignore and workspace context.
Detects hardcoded secrets, root user execution, dangerous instructions, and unmasked credentials.
"""

import re
from pathlib import Path
from backend.app.schemas.security import SecurityAuditIssue, SecurityAuditResponse
from backend.app.services.project_service import get_project_dir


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


def mask_secret(text: str) -> str:
    """Masks secret values for display security."""
    if len(text) <= 6:
        return "******"
    return text[:3] + "*" * (len(text) - 5) + text[-2:]


def audit_session_security(session_id: str, dockerfile_text: str = "", dockerignore_text: str = "") -> SecurityAuditResponse:
    project_dir = get_project_dir(session_id)
    issues: list[SecurityAuditIssue] = []

    # Read from workspace if not provided
    if not dockerfile_text and (project_dir / "Dockerfile").is_file():
        dockerfile_text = (project_dir / "Dockerfile").read_text(encoding="utf-8", errors="ignore")
    if not dockerignore_text and (project_dir / ".dockerignore").is_file():
        dockerignore_text = (project_dir / ".dockerignore").read_text(encoding="utf-8", errors="ignore")

    # 1. Audit Dockerfile instructions
    if dockerfile_text:
        lines = dockerfile_text.splitlines()

        # Check for non-root user
        has_user_instruction = False
        runs_as_root = False
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()

            if stripped.startswith("USER"):
                has_user_instruction = True
                if "root" in stripped.lower():
                    runs_as_root = True

            # Check for ADD instead of COPY for local files
            if stripped.startswith("ADD ") and not ("http://" in stripped or "https://" in stripped or ".tar" in stripped):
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
                        description=f"Base image in line '{stripped}' uses the ':latest' tag, causing non-deterministic builds.",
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
                    title="Container Runs as Root User",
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
            if not any(item in rule for rule in ignore_lines):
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
