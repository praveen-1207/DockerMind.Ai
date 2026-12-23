"""Personal access codes for small, restricted deployments."""
import hashlib
import hmac
import re


def authenticate_code(headers: list[str], allowed: tuple[str, ...]) -> str | None:
    if len(headers) != 1:
        return None
    match = re.fullmatch(r"(?i:Bearer) (dm1_[A-Za-z0-9_-]{43})", headers[0])
    if not match:
        return None
    fingerprint = hashlib.sha256(match[1].encode("ascii")).hexdigest()
    if not any(hmac.compare_digest(fingerprint, entry) for entry in allowed):
        return None
    # Workspace ownership is distinct from local and verified email identities.
    return "code:" + fingerprint
