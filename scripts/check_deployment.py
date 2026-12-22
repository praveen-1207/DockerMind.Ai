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
import jwt
import uvicorn
import yaml
from cryptography.hazmat.primitives.asymmetric import rsa


def verify(github: bool):
    service = yaml.safe_load(Path("render.yaml").read_text())["services"][0]
    env = {item["key"]: item["value"] for item in service["envVars"] if "value" in item}
    with tempfile.TemporaryDirectory() as folder, socket.socket() as sock:
        os.environ.update(env)
        os.environ.update(
            RENDER="true", DOCKMIND_WORKSPACE_DIR=folder,
            CLOUDFLARE_ACCESS_TEAM_DOMAIN="fixture.cloudflareaccess.com",
            CLOUDFLARE_ACCESS_AUD="local-audience",
            DEMO_ALLOWED_EMAILS="first@example.com,second@example.com",
        )
        from backend.app.core.demo_access import access_verifier

        # Substitute only the cached public key. Exercise the real verification path.
        private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        access_verifier._keys = {"local": private.public_key()}
        access_verifier._keys_expire_at = time.monotonic() + 180

        def identity(email="first@example.com", **overrides):
            claims = {"iss": "https://fixture.cloudflareaccess.com", "sub": email,
                      "email": email, "aud": ["local-audience"], "exp": int(time.time()) + 120}
            claims.update(overrides)
            token = jwt.encode(claims, private, algorithm="RS256", headers={"kid": "local"})
            return {"Cf-Access-Jwt-Assertion": token}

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
                                {"Cf-Access-Jwt-Assertion": "invalid"}, identity(exp=1),
                                identity(aud=["other"]), identity("other@example.com")):
                    assert client.get("/api/health", headers=headers).status_code == 401
                assert client.options("/api/health", headers={"Origin": "https://example.org",
                    "Access-Control-Request-Method": "GET"}).status_code == 401
                client.headers.update(identity())
                health = client.get("/api/health").raise_for_status().json()
                assert not health["static_check_available"] and not health["ollama_running"]
                assert client.get("/docs").status_code == 404
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as z:
                    z.writestr("requirements.txt", "fastapi")
                    z.writestr("main.py", "from fastapi import FastAPI")
                uploaded = client.post("/api/project/upload", files={"file": ("app.zip", data.getvalue())})
                sid = uploaded.raise_for_status().json()["session_id"]
                body = {"session_id": sid}
                assert client.post("/api/project/analyze", headers=identity("second@example.com"),
                                   json=body).status_code == 404
                assert client.post("/api/project/analyze", json=body).json()["language"] == "Python"
                assert "FROM" in client.post("/api/docker/generate", json=body).json()["dockerfile"]
                assert "issues" in client.post("/api/docker/security-audit", json=body).json()
                for simulated in [False, True]:
                    assert client.post("/api/docker/build", json=dict(body, simulate_build=simulated)).status_code == 503
                download = client.get(f"/api/report/{sid}/download-zip")
                assert "Dockerfile" in zipfile.ZipFile(io.BytesIO(download.content)).namelist()
                assert "no-store" in download.headers["cache-control"]
                print("PASS loopback health, signed Access, isolation, ZIP, analysis, audit, bundle and build gates")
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
    verify(parser.parse_args().github)
