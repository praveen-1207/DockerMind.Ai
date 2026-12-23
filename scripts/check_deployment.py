"""Local-only Blueprint check. Never connects to a hosting account."""
import argparse
import io
import os
import socket
import tempfile
import threading
import time
import zipfile
from pathlib import Path

import httpx
import secrets
from hashlib import sha256
import uvicorn
import yaml



def sample_project() -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("requirements.txt", "fastapi\nuvicorn\n")
        archive.writestr("main.py", "from fastapi import FastAPI\napp = FastAPI()\n")
        archive.writestr("Dockerfile", "FROM python:3.12-slim\nUSER root\n")
    return data.getvalue()


def oversized_project() -> bytes:
    # Ordinary stored files just over the hosted size limit. No compression or nesting.
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_STORED) as archive:
        for index in range(10):
            archive.writestr(f"sample-{index}.txt", b"x" * 1024**2)
    return data.getvalue()


def verify(github: bool):
    service = yaml.safe_load(Path("render.yaml").read_text())["services"][0]
    env = {item["key"]: item["value"] for item in service["envVars"] if "value" in item}
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        os.environ.update(env)
        for key in ("CLOUDFLARE_ACCESS_TEAM_DOMAIN", "CLOUDFLARE_ACCESS_AUD", "DEMO_ALLOWED_EMAILS"):
            os.environ.pop(key, None)
        codes = ["dm1_" + secrets.token_urlsafe(32) for _ in range(2)]
        os.environ.update(RENDER="true", DOCKMIND_WORKSPACE_DIR=folder,
                          DOCKMIND_ACCESS_HASHES=",".join(sha256(c.encode()).hexdigest() for c in codes))

        def identity(index=0):
            return {"Authorization": "Bearer " + codes[index]}

        sock.bind(("127.0.0.1", 0))
        command = service["startCommand"].split()
        assert command[:3] == ["python", "-m", "uvicorn"]
        server = uvicorn.Server(uvicorn.Config(
            command[3], access_log=False, log_level="warning",
            limit_concurrency=int(command[command.index("--limit-concurrency") + 1]),
        ))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(.05)
            assert server.started
            with httpx.Client(base_url=f"http://127.0.0.1:{sock.getsockname()[1]}",
                              trust_env=False, timeout=60) as client:
                assert client.get(service["healthCheckPath"]).status_code == 200
                for headers in ({}, {"Cf-Access-Authenticated-User-Email": "first@example.com"},
                                {"Cf-Access-Jwt-Assertion": "invalid"}, {"Authorization": "Bearer invalid"}):
                    assert client.get("/api/health", headers=headers).status_code == 401
                assert client.options("/api/health", headers={"Origin": "https://example.org",
                    "Access-Control-Request-Method": "GET"}).status_code == 401
                client.headers.update(identity())
                health = client.get("/api/health").raise_for_status().json()
                assert not health["static_check_available"] and health["ai_provider"] in {"groq", "static"}
                assert client.get("/docs").status_code == 404
                rejected = client.post("/api/project/upload", files={"file": ("large.zip", oversized_project())})
                assert rejected.status_code == 413 and "session_id" not in rejected.json()
                assert not list(Path(folder).iterdir()), "Rejected upload left workspace files"
                uploaded = client.post("/api/project/upload", files={"file": ("app.zip", sample_project())})
                sid = uploaded.raise_for_status().json()["session_id"]
                body = {"session_id": sid}
                assert client.post("/api/project/analyze", headers=identity(1),
                                   json=body).status_code == 404
                assert client.post("/api/project/analyze", json=body).json()["language"] == "Python"
                audit = client.post("/api/docker/security-audit", json=body).raise_for_status().json()
                assert any(issue["rule_id"] == "DOCK-005" for issue in audit["issues"])
                generated = client.post("/api/docker/generate", json=dict(body, include_compose=True)).raise_for_status().json()
                assert "FROM" in generated["dockerfile"] and "USER root" not in generated["dockerfile"]
                assert yaml.safe_load(generated["docker_compose"])["services"]
                assert "issues" in client.post("/api/docker/security-audit", json=body).raise_for_status().json()
                for simulated in [False, True]:
                    assert client.post("/api/docker/build", json=dict(body, simulate_build=simulated)).status_code == 503
                for path in ("/api/docker/generate", "/api/docker/security-audit", "/api/project/advice"):
                    assert client.post(path, headers=identity(1), json=body).status_code == 404
                assert client.get(f"/api/report/{sid}/download-zip", headers=identity(1)).status_code == 404
                assert client.delete(f"/api/project/{sid}", headers=identity(1)).status_code == 404
                download = client.get(f"/api/report/{sid}/download-zip")
                with zipfile.ZipFile(io.BytesIO(download.content)) as bundle:
                    for filename, field in [("Dockerfile", "dockerfile"), (".dockerignore", "dockerignore"),
                                            ("docker-compose.yml", "docker_compose")]:
                        assert bundle.read(filename).decode() == generated[field]
                assert "no-store" in download.headers["cache-control"]
                # Age only this disposable fixture. Do not touch the user's real workspaces.
                marker = Path(folder) / sid / ".dockmind-owner"
                os.utime(marker, (1, 1))
                assert client.post("/api/project/analyze", json=body).status_code == 404
                assert client.get(f"/api/report/{sid}/download-zip").status_code == 404
                print("PASS oversize rejection, cleanup, original finding, Compose, bundle contents and expiry")
                print("PASS loopback health, personal codes, isolation, ZIP, analysis, audit, bundle and build gates")
                if github:
                    repo = client.post("/api/repository/verify", json={
                        "github_url": "https://github.com/octocat/Hello-World"}).json()
                    assert repo["valid"], repo["message"]
                    client.post("/api/project/analyze", json={"session_id": repo["session_id"]}).raise_for_status()
                    print("PASS public GitHub snapshot and analysis")
        finally:
            server.should_exit = True
            thread.join(5)
            assert not thread.is_alive()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--github", action="store_true", help="Also import octocat/Hello-World")
    parser.add_argument("--fixtures", action="store_true", help="Save non-sensitive browser fixtures in a new temp folder")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run verification without Python optimization so assertions are enabled.")
    verify(args.github)
    if args.fixtures:
        destination = Path(tempfile.mkdtemp(prefix="dockmind-staging-"))
        (destination / "app.zip").write_bytes(sample_project())
        (destination / "large.zip").write_bytes(oversized_project())
        print("Browser fixtures:", destination)
