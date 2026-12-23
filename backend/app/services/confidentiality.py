"""Bounded heuristics. Never return matched text, filenames or values."""
import re
from pathlib import Path

from backend.app.schemas.security import SecurityAuditIssue


SENSITIVE_NAMES = {
    ".npmrc", ".pypirc", ".netrc", ".git-credentials", "credentials", "credentials.json",
    "service-account.json", "id_rsa", "id_ecdsa", "id_ed25519", "passwords.txt",
    "passwd", "shadow", ".htpasswd", "auth.json", "kubeconfig", ".dockercfg",
}
EXTENSIONS = (".pem", ".key", ".crt", ".cer", ".pfx", ".p12", ".jks", ".kdbx", ".credentials")
CREDENTIAL = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]{1,32} )?PRIVATE KEY-----"
    rb"|(?:dm1_|gsk_|github_pat_|gh[pousr]_|sk-|xox[baprs]-)[a-z0-9_-]{12,}"
    rb"|(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{32}"
    rb"|(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|https?)://[^/\s:@]{1,128}:[^/\s@]{1,512}@"
    rb"|(?:password|passwd|api[_-]?key|access[_-]?token|auth[_-]?token|secret(?:_access_key)?|private_key)"
    rb"""["']?\s{0,16}[:=]\s{0,16}["']?[^\s"'{}$]{4,}"""
    rb"|eyJ[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}\.[a-z0-9_-]{8,}", re.I,
)


def sensitive_file(path: Path) -> bool:
    name = path.name.lower()
    return (name.startswith(".env") or name in SENSITIVE_NAMES or name.endswith(EXTENSIONS)
            or any(part.lower() in {".ssh", ".aws", ".azure", ".docker", ".kube", ".gnupg", ".gcloud"}
                   for part in path.parts)
            or name.startswith(("service-account", "application_default_credentials")))


def has_secret(text: str) -> bool:
    return CREDENTIAL.search(text.encode("utf-8", errors="replace")) is not None


def scan_project(root: Path) -> list[SecurityAuditIssue]:
    counts = {"FILE": 0, "VALUE": 0}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Links are unsupported.")
        if not path.is_file():
            continue
        if sensitive_file(path.relative_to(root)):
            counts["FILE"] += 1
        if CREDENTIAL.search(path.read_bytes()):
            counts["VALUE"] += 1
    return [
        SecurityAuditIssue(
            rule_id="CONF-" + key, severity="high", file="Project (redacted)",
            title="Sensitive file detected" if key == "FILE" else "Possible embedded credential",
            description=f"Flagged {count} file(s). Details withheld to protect confidential data.",
            recommendation="Remove confidential files and rotate exposed credentials before building.",
        )
        for key, count in counts.items() if count
    ]
