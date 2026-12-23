"""
DockMind AI - Verification Service
SSRF Prevention, GitHub URL Validation, and Zip Archive Traversal Protection.
"""

import re
import shutil
import stat
import zipfile
import zlib
from pathlib import Path, PureWindowsPath

from backend.app.core.config import MAX_REPO_SIZE_MB, MAX_EXTRACTED_FILES, MAX_FILE_SIZE_BYTES


def validate_github_url(url: str) -> tuple[bool, str, str, str]:
    match = re.fullmatch(
        r"https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9_.-]{1,100}?)(?:\.git)?/?",
        url.strip(),
    )
    if not match or not match[2].strip("."):
        return False, "", "", "Use https://github.com/owner/repository for a public project."
    return True, match[1], match[2], ""


def validate_and_extract_zip(zip_path: Path, target_dir: Path) -> tuple[bool, int, int, str]:
    """Extract regular files only into a fresh, private directory."""
    limit = MAX_REPO_SIZE_MB * 1024**2
    try:
        if zip_path.stat().st_size > limit:
            return False, 0, 0, "Archive exceeds upload limit."
        # Bound central-directory records before ZipFile allocates a ZipInfo per entry.
        count = 0
        tail = b""
        with zip_path.open("rb") as source:
            while chunk := source.read(65536):
                block = tail + chunk
                count += block.count(b"PK\x01\x02")
                if count > MAX_EXTRACTED_FILES:
                    return False, 0, 0, "Too many archive entries."
                tail = block[-3:]
        with zipfile.ZipFile(zip_path) as archive:
            members = archive.infolist()
            if len(members) > MAX_EXTRACTED_FILES:
                return False, 0, 0, "Too many archive entries."
            total = 0
            files = []
            seen = set()
            for item in members:
                name = item.orig_filename
                parts = name.removesuffix("/").split("/")
                kind = stat.S_IFMT(item.external_attr >> 16)
                if (len(parts) > 24 or len(name) > 240 or re.search(r'[\\:\x00-\x1f<>\"|?*]', name)
                        or any(not part or part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()
                               for part in parts)
                        or kind not in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG)
                        or item.flag_bits & 1 or name.casefold() in seen
                        or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                    return False, 0, 0, "Unsupported archive entry or unsafe path."
                if name.casefold().endswith((".zip", ".zipx", ".7z", ".rar", ".tar", ".tgz", ".tar.gz")):
                    return False, 0, 0, "Nested archives are unsupported."
                seen.add(name.casefold())
                total += item.file_size
                if total > limit or item.file_size > MAX_FILE_SIZE_BYTES:
                    return False, 0, 0, "Archive exceeds extracted size limits."
                if not item.is_dir() and parts[0] != "__MACOSX":
                    files.append((item, parts))
            if not files:
                return False, 0, 0, "Archive contains no project files."
            unwrap = int(all(len(parts) > 1 and parts[0] == files[0][1][0] for _, parts in files))
            # A second ZIP wrapper can hide the manifest. Only unwrap a shared
            # prefix, never select one app from a repository with siblings.
            first = min(parts for _, parts in files)
            last = max(parts for _, parts in files)
            for depth in range(2, min(len(first), len(last))):
                if first[:depth] != last[:depth]:
                    break
                if any(parts[depth:] == ["package.json"] for _, parts in files):
                    unwrap = depth
                    break
            target_dir.mkdir(mode=0o700)
            for item, parts in files:
                dest = target_dir.joinpath(*parts[unwrap:])
                if not dest.resolve().is_relative_to(target_dir.resolve()):
                    return False, 0, 0, "Unsafe archive path."
                dest.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as src, dest.open("xb") as out:
                    first = src.read(65536)
                    if first.startswith((b"PK\x03\x04", b"PK\x05\x06")):
                        return False, 0, 0, "Embedded ZIP archives are unsupported."
                    out.write(first)
                    shutil.copyfileobj(src, out, 65536)
                    if out.tell() != item.file_size:
                        raise zipfile.BadZipFile()
            return True, len(files), total, "Extracted project."
    except (zipfile.BadZipFile, OSError, ValueError, RuntimeError, EOFError, zlib.error):
        return False, 0, 0, "Invalid or unsupported ZIP archive."
