"""Test staging with disposable personal codes and no identity service."""
import hashlib
import os
import secrets
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import main
from backend.app.services import project_service


class PersonalAccessTests(unittest.TestCase):
    def setUp(self):
        self.code = "dm1_" + secrets.token_urlsafe(32)
        self.auth = {"Authorization": "Bearer " + self.code}
        self.digest = hashlib.sha256(self.code.encode()).hexdigest()
        self.enterContext(patch.multiple(main, HOSTED_MODE=True, CLOUDFLARE_ACCESS_ENABLED=False,
                                         ACCESS_HASHES=(self.digest,)))
        self.verifier = self.enterContext(patch.object(main, "verify_access_assertion"))
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(project_service, "WORKSPACE_BASE_DIR", Path(root)))
        self.client = self.enterContext(TestClient(main.app))

    def tearDown(self):
        self.verifier.assert_not_called()

    def test_demo_starts_without_any_credentials_but_stays_locked(self):
        env = dict(os.environ, DEMO_MODE="true", RENDER="true", DEMO_BUILDS_ENABLED="false",
                   CLOUDFLARE_ACCESS_ENABLED="false", DOCKMIND_WORKSPACE_DIR=str(project_service.WORKSPACE_BASE_DIR))
        for name in ("CLOUDFLARE_ACCESS_TEAM_DOMAIN", "CLOUDFLARE_ACCESS_AUD", "DEMO_ALLOWED_EMAILS",
                     "DOCKMIND_ACCESS_HASHES", "DOCKMIND_GITHUB_APP_FILE", "GROQ_API_KEY"):
            env.pop(name, None)
        subprocess.run([sys.executable, "-c", """
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.demo_access import access_verifier
assert access_verifier is None
with TestClient(app) as client:
    assert client.get('/').json() == {'status': 'online'}
    for path in ['/api/health', '/api/github/repositories', '/docs', '/api/report/invalid/download-zip']:
        assert client.get(path).status_code == 503
    assert client.post('/api/project/upload').status_code == 503
"""], env=env, check=True, timeout=40)

    def test_local_mode_rejects_non_loopback_listener(self):
        with patch.object(main, "HOSTED_MODE", False), TestClient(
                main.app, base_url="http://192.0.2.1") as client:
            result = client.get("/api/health", headers={"Host": "localhost", "X-Forwarded-For": "127.0.0.1"})
            self.assertEqual(result.status_code, 403)

    def test_no_unverified_identity(self):
        for headers in [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "Bearer " + self.digest},
                        {"Cf-Access-Jwt-Assertion": "test", "Cf-Access-Authenticated-User-Email": "test@example.com"},
                        {"X-Forwarded-Email": "test@example.com"}, list(self.auth.items()) * 2]:
            r = self.client.get("/api/health", headers=headers)
            self.assertEqual(r.status_code, 401)
            self.assertIn("Bearer", r.headers["www-authenticate"])
            self.assertIn("no-store", r.headers["cache-control"])
        for path in ("/api/project/advice", "/api/project/upload", "/api/docker/generate",
                     "/api/github/connect", "/api/docker/build"):
            self.assertEqual(self.client.post(path).status_code, 401)

    def test_personal_code_does_not_grant_private_access(self):
        r = self.client.get("/api/health", headers={**self.auth, "Cf-Access-Jwt-Assertion": "ignored"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["private_import_available"])
        self.assertNotIn(self.code, r.text)
        self.assertNotIn(self.digest, r.text)
        self.assertEqual(self.client.get("/api/github/repositories", headers=self.auth).json(), [])
        self.assertEqual(self.client.post("/api/github/connect", headers=self.auth,
                                          json={"repository_id": 1}).status_code, 403)
        with patch.object(main, "ACCESS_HASHES", ()):
            self.assertEqual(self.client.get("/api/health", headers=self.auth).status_code, 503)
