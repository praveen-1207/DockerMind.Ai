"""All GitHub traffic uses a synthetic in-process transport and an ephemeral signing key."""
import base64
import io
import json
import logging
import os
import tempfile
import time
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

import httpx
import yaml
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.api.routes import github
from backend.app.core import private_access as access
from backend.app.services import github_private as private, project_service as projects

USER = "synthetic-user-token"
INSTALL = "synthetic-installation-token"
SAMPLE = "sample-confidential-value"
COMMIT, TREE, BLOB = "1" * 40, "2" * 40, "3" * 40
ORIGIN = "https://internal.example.com"


def grant(user, user_id, org, repository_id):
    return access.Grant(email=user + "@example.com", github_user_id=user_id, installation_id=org + 100,
                        organization_id=org, owner="company" + str(org),
                        repository="project", repository_id=repository_id)


A = grant("a", 1, 10, 90)
B = grant("b", 2, 10, 90)
C = grant("c", 3, 20, 99)


class PrivateImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()).decode()

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.app = access.AppSettings(app_id=7, client_id="fixture", client_secret="fixture-only",
                                      private_key=self.key, origin=ORIGIN, grants=[A, B, C])
        self.enterContext(patch.object(access, "settings", self.app))
        self.enterContext(patch.object(projects, "WORKSPACE_BASE_DIR", self.root))
        self.enterContext(patch.object(main, "HOSTED_MODE", True))
        self.enterContext(patch.object(main, "CLOUDFLARE_ACCESS_ENABLED", True))
        self.enterContext(patch.object(github, "pending", {}))
        self.mode = "valid"
        self.revoked = []
        self.requests = []
        self.content = b"from fastapi import FastAPI\npassword=" + SAMPLE.encode()
        self.transport = httpx.MockTransport(self.respond)
        self.enterContext(patch.object(github, "import_snapshot", self.import_mock))
        self.enterContext(patch.object(main, "verify_access_assertion", self.identity))
        self.client = self.enterContext(TestClient(main.app, follow_redirects=False))
        self.login(A)

    async def identity(self, assertion):
        return {"email": assertion, "sub": "subject-" + assertion}

    async def import_mock(self, *args):
        return await private.import_snapshot(*args, transport=self.transport)

    def login(self, actor):
        self.client.headers.update({"Cf-Access-Jwt-Assertion": actor.email, "Origin": ORIGIN})

    def respond(self, request):
        path = request.url.path
        self.requests.append((request.method, path))
        self.assertIn(request.url.host, ("github.com", "api.github.com"))
        if request.method == "DELETE":
            self.revoked.append(path)
            return httpx.Response(204)
        if path == "/login/oauth/access_token":
            form = parse_qs(request.content.decode())
            self.assertIn("code_verifier", form)
            self.assertEqual(form["redirect_uri"], [self.app.callback])
            result = {"access_token": USER, "expires_in": 28800}
        elif path == "/user":
            self.assertEqual(request.headers["authorization"], "Bearer " + USER)
            result = {"id": 2 if self.mode == "wrong_user" else 1}
        elif path == "/repos/company10/project":
            result = {"id": 91 if self.mode == "wrong_repo" else 90, "private": True,
                      "owner": {"type": "Organization", "id": 20 if self.mode == "wrong_org" else 10},
                      "size": 99999 if self.mode == "large" else 1, "full_name": "company10/project",
                      "default_branch": "main"}
        elif path.endswith("/git/ref/heads/main"):
            if self.mode == "revoked" and self.requests.count(("GET", path)) > 1:
                return httpx.Response(403, text=SAMPLE)
            result = {"ref": "refs/heads/main", "object": {"type": "commit", "sha": COMMIT}}
        elif path.endswith("/installation"):
            result = {"id": 111 if self.mode == "wrong_installation" else 110, "app_id": 7,
                      "account": {"id": 10}, "target_type": "Organization", "suspended_at": None,
                      "permissions": {"metadata": "read", "contents": "read"},
                      "repository_selection": "all" if self.mode == "all" else "selected"}
        elif path == "/app/installations/110/access_tokens":
            self.assertEqual(json.loads(request.content),
                             {"repository_ids": [90], "permissions": {"contents": "read"}})
            expiry = time.time() + (-60 if self.mode == "expired" else 3500)
            result = {"token": INSTALL, "permissions": {"contents": "read"},
                      "expires_at": datetime.fromtimestamp(expiry, timezone.utc).isoformat()}
        elif path == "/installation/repositories":
            self.assertEqual(request.headers["authorization"], "Bearer " + INSTALL)
            if self.mode == "invalid":
                return httpx.Response(401, text=SAMPLE)
            if self.mode == "redirect":
                return httpx.Response(302, headers={"Location": "https://example.invalid/"})
            result = {"total_count": 1, "repositories": [{"id": 90}]}
        elif path.endswith("/git/commits/" + COMMIT):
            result = {"sha": COMMIT, "tree": {"sha": TREE}}
        elif path.endswith("/git/trees/" + TREE):
            mode = {"symlink": "120000", "submodule": "160000"}.get(self.mode, "100644")
            name = "../other" if self.mode == "path" else "private-name.py"
            result = {"sha": TREE, "truncated": self.mode == "truncated",
                      "tree": [{"path": name, "type": "blob", "mode": mode, "size": len(self.content), "sha": BLOB}]}
        elif path.endswith("/git/blobs/" + BLOB):
            result = {"sha": BLOB, "size": len(self.content), "encoding": "base64",
                      "content": base64.b64encode(self.content).decode()}
        else:
            raise AssertionError("Unexpected GitHub route")
        return httpx.Response(200, json=result)

    def begin(self):
        response = self.client.post("/api/github/connect", json={"repository_id": 90})
        self.assertEqual(response.status_code, 200)
        url = urlparse(response.json()["authorize"])
        self.assertEqual(url.hostname, "github.com")
        query = parse_qs(url.query)
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertNotIn("client_secret", query)
        return "/api/github/callback?code=fixture&state=" + query["state"][0]

    def test_snapshot_isolation_and_redaction(self):
        callback = self.begin()
        with self.assertLogs(level=logging.INFO) as logs:
            response = self.client.get(callback)
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["location"].startswith("/#github-project="))
        sid = response.headers["location"].split("=")[1]
        self.assertEqual(self.client.get(callback).headers["location"], "/#github-error")
        self.assertEqual(self.revoked, ["/installation/token", "/applications/fixture/token"])
        folder = self.root / sid
        self.assertFalse((folder / "repo").exists())
        body = {"session_id": sid}
        analysis = self.client.post("/api/project/analyze", json=body).json()
        self.assertTrue(analysis["private_snapshot"])
        self.assertEqual(analysis["structure_tree"], [])
        self.assertEqual(analysis["dependencies"], [])
        generated = self.client.post("/api/docker/generate", json=body)
        self.assertEqual(generated.status_code, 200)
        self.assertTrue(yaml.safe_load(generated.json()["docker_compose"])["services"])
        audit = self.client.post("/api/docker/security-audit", json=body).json()
        self.assertIn("CONF-VALUE", {item["rule_id"] for item in audit["issues"]})
        url = f"/api/report/{sid}/download-zip"
        data = zipfile.ZipFile(io.BytesIO(self.client.get(url).content))
        self.assertEqual(set(data.namelist()), {"Dockerfile", ".dockerignore", "docker-compose.yml"})
        visible = str(analysis) + str(audit) + generated.text + str(logs.output)
        visible += "".join(data.read(n).decode() for n in data.namelist())
        visible += "".join(p.read_text() for p in folder.rglob("*") if p.is_file())
        for value in [SAMPLE, INSTALL, USER, "private-name.py", "company10/project", self.key]:
            self.assertNotIn(value, visible)
        for actor in [B, C]:
            self.login(actor)
            for route in ["project/analyze", "docker/generate", "docker/security-audit"]:
                self.assertEqual(self.client.post("/api/" + route, json=body).status_code, 404)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.delete("/api/project/" + sid).status_code, 404)
        self.login(A)
        self.app.grants = [B, C]
        self.assertEqual(self.client.get(url).status_code, 404)
        self.app.grants = [A, B, C]
        self.assertEqual(self.client.delete("/api/project/" + sid).status_code, 204)
        self.assertFalse(folder.exists())

    def test_private_expiry(self):
        sid = self.client.get(self.begin()).headers["location"].split("=")[1]
        marker = self.root / sid / ".private"
        os.utime(marker, (1, 1))
        self.assertEqual(self.client.post("/api/project/analyze", json={"session_id": sid}).status_code, 404)
        self.assertEqual(projects.expire_workspaces(), 0)

    def test_identity_and_selection_boundaries(self):
        self.assertEqual(self.client.get("/api/github/repositories").json(), [{"id": 90, "name": "company10/project"}])
        self.assertEqual(self.client.post("/api/github/connect", json={"repository_id": 99}).status_code, 403)
        self.assertEqual(self.client.post("/api/github/connect", json={"repository_id": 90, "branch": "other"}).status_code, 422)
        callback = self.begin()
        self.login(B)
        self.assertEqual(self.client.get(callback).headers["location"], "/#github-error")
        self.assertFalse(self.requests)

    def test_failed_imports_revoke_and_cleanup(self):
        for mode in ["wrong_user", "wrong_installation", "wrong_org", "wrong_repo", "all", "expired",
                     "invalid", "revoked", "redirect", "large", "truncated", "symlink", "submodule", "path", "lfs"]:
            with self.subTest(mode=mode):
                self.mode = mode
                self.revoked.clear()
                self.requests.clear()
                if mode == "lfs":
                    self.content = b"version https://git-lfs.github.com/spec/v1"
                response = self.client.get(self.begin())
                self.assertEqual(response.headers["location"], "/#github-error")
                self.assertFalse(list(self.root.iterdir()))
                self.assertIn("/applications/fixture/token", self.revoked)
                if ("POST", "/app/installations/110/access_tokens") in self.requests:
                    self.assertIn("/installation/token", self.revoked)
                self.assertNotIn(SAMPLE, response.text)

    def test_failed_analysis_discards_source(self):
        with patch.object(github, "analyze_session_project", side_effect=ValueError(SAMPLE)):
            response = self.client.get(self.begin())
            self.assertEqual(response.headers["location"], "/#github-error")
            self.assertFalse(list(self.root.iterdir()))
            self.assertIn("/installation/token", self.revoked)

    def test_expired_state_and_wrong_origin(self):
        callback = self.begin()
        with patch.object(github.time, "monotonic", return_value=time.monotonic() + 360):
            github.prune_connections()
        self.assertEqual(self.client.get(callback).headers["location"], "/#github-error")
        denied = self.client.post("/api/github/connect", json={"repository_id": 90},
                                  headers={"Origin": "https://unrelated.invalid"})
        self.assertEqual(denied.status_code, 403)
        self.assertFalse(self.requests)

    def test_dedicated_host_configuration(self):
        secret = self.root / "settings.json"
        config = self.app.model_dump()
        config.update(private_key=self.key, client_secret="fixture-only")
        secret.write_text(json.dumps(config))
        secret.chmod(0o600)
        with patch.dict(os.environ, {"DOCKMIND_GITHUB_APP_FILE": str(secret), "RENDER": "false"}), \
                patch.object(access, "CLOUDFLARE_ACCESS_ENABLED", True), patch.object(access, "DEMO_MODE", True), \
                patch.object(access, "DEMO_ALLOWED_EMAILS", {g.email for g in self.app.grants}):
            self.assertEqual(access.load_settings().grants, self.app.grants)
            with patch.dict(os.environ, {"RENDER": "true"}), self.assertRaises(RuntimeError):
                access.load_settings()
            with patch.object(access, "DEMO_MODE", False), self.assertRaises(RuntimeError):
                access.load_settings()
            secret.write_text("fixture-only")
            with self.assertRaises(RuntimeError) as error:
                access.load_settings()
            self.assertNotIn("fixture-only", str(error.exception))
