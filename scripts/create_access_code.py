"""Issue one staging credential locally without printing it or modifying the repo."""
import hashlib
import os
from pathlib import Path
import secrets


def main():
    code = "dm1_" + secrets.token_urlsafe(32)
    digest = hashlib.sha256(code.encode("ascii")).hexdigest()
    destination = Path.home() / ("dockermind-access-" + digest[:12] + ".txt")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as handle:
        handle.write(code)
    print("Private access code saved to", destination)
    print("Add this fingerprint to DOCKMIND_ACCESS_HASHES on the backend:")
    print(digest)


if __name__ == "__main__":
    main()
