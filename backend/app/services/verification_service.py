"""
DockMind AI - Verification Service
SSRF Prevention, GitHub URL Validation, and Zip Archive Traversal Protection.
"""

import ipaddress
import re
import socket
import urllib.parse
import zipfile
from pathlib import Path
from backend.app.core.config import MAX_REPO_SIZE_MB, MAX_EXTRACTED_FILES, MAX_FILE_SIZE_BYTES


# Regex for public GitHub repositories
GITHUB_REPO_REGEX = re.compile(
    r"^https?://github\.com/([a-zA-Z0-9_\-\.]+)/([a-zA-Z0-9_\-\.]+?)(?:\.git)?/?$"
)

# Blocked IP ranges to prevent SSRF
PRIVATE_IP_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local / AWS metadata
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
]


def is_safe_url(url: str) -> bool:
    """Validate that the URL only points to public github.com and never to private/local destinations."""
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname or hostname.lower() != "github.com":
            return False

        # Resolve hostname to ensure no DNS rebinding to local IPs
        ip_addrs = socket.getaddrinfo(hostname, None)
        for entry in ip_addrs:
            sockaddr = entry[4]
            ip_obj = ipaddress.ip_address(sockaddr[0])
            for priv_net in PRIVATE_IP_RANGES:
                if ip_obj in priv_net:
                    return False
        return True
    except Exception:
        return False


def validate_github_url(url: str) -> tuple[bool, str, str, str]:
    """
    Returns (is_valid, owner, repo_name, error_message).
    """
    url = url.strip()
    if not url:
        return False, "", "", "GitHub repository URL cannot be empty."

    if not is_safe_url(url):
        return False, "", "", "Invalid or blocked repository URL. Only public github.com repositories are permitted."

    match = GITHUB_REPO_REGEX.match(url)
    if not match:
        return False, "", "", "Invalid GitHub URL format. Use format: https://github.com/owner/repository"

    owner = match.group(1)
    repo = match.group(2)
    return True, owner, repo, ""


def validate_and_extract_zip(zip_path: Path, target_dir: Path) -> tuple[bool, int, int, str]:
    """
    Safely unpacks ZIP archive protecting against:
    - Path traversal attacks (Zip Slip)
    - Zip bombs (file size or count explosion)
    - Absolute paths and symlinks
    Returns (success, file_count, total_bytes, message).
    """
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            file_count = 0
            total_bytes = 0
            resolved_target = target_dir.resolve()

            # First pass: dry-run validation
            for member in zf.infolist():
                file_count += 1
                if file_count > MAX_EXTRACTED_FILES:
                    return False, 0, 0, f"Archive exceeds maximum allowable file count ({MAX_EXTRACTED_FILES} files)."

                total_bytes += member.file_size
                if total_bytes > MAX_REPO_SIZE_MB * 1024 * 1024:
                    return False, 0, 0, f"Uncompressed archive exceeds size limit ({MAX_REPO_SIZE_MB} MB)."

                # Check for path traversal
                dest_path = (target_dir / member.filename).resolve()
                if not str(dest_path).startswith(str(resolved_target)):
                    return False, 0, 0, f"Security Violation: Zip entry '{member.filename}' attempts path traversal."

            # Second pass: extraction
            zf.extractall(target_dir)

            # If the zip has a single root folder, find the real contents
            entries = [p for p in target_dir.iterdir() if p.name != "__MACOSX"]
            if len(entries) == 1 and entries[0].is_dir():
                single_sub = entries[0]
                for item in single_sub.iterdir():
                    item.rename(target_dir / item.name)
                single_sub.rmdir()

            return True, file_count, total_bytes, "Archive extracted and validated securely."
    except zipfile.BadZipFile:
        return False, 0, 0, "Uploaded file is corrupted or not a valid ZIP archive."
    except Exception as e:
        return False, 0, 0, f"Error validating ZIP archive: {str(e)}"
