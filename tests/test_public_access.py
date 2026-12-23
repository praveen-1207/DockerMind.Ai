"""Public deployment contract. Use disposable workspaces and no external credentials."""
from collections import deque
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import main
from backend.app.core import limits
from backend.app.services import project_service
from scripts.check_deployment import sample_project


class PublicAccess(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(project_service, "WORKSPACE_BASE_DIR", Path(root)))
        self.enterContext(patch.object(main, "HOSTED_MODE", True))
        self.enterContext(patch.multiple(limits, _requests=deque(), _advice=deque()))
        self.client = self.enterContext(TestClient(main.app, base_url="https://example.test"))

    def test_no_login_or_private_routes(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("www-authenticate", response.headers)
        self.assertIn("no-store", response.headers["cache-control"])
        self.assertEqual(self.client.get("/api/github/repositories").status_code, 404)
        self.assertEqual(self.client.post("/api/github/connect").status_code, 404)
        self.assertEqual(self.client.get("/api/github/callback").status_code, 404)

    def test_isolation_and_removal(self):
        upload = self.client.post("/api/project/upload", files={"file": ("sample.zip", sample_project())})
        for flag in ("HttpOnly", "Secure", "SameSite=strict", "Path=/"):
            self.assertIn(flag, upload.headers["set-cookie"])
        sid = upload.json()["session_id"]
        body = {"session_id": sid}
        url = "/api/project/" + sid
        self.assertEqual(self.client.post("/api/project/analyze", json=body).status_code, 200)
        cookies = dict(self.client.cookies)
        self.client.cookies.clear()
        self.assertEqual(self.client.post("/api/project/analyze", json=body).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.client.cookies.update(cookies)
        folder = project_service.WORKSPACE_BASE_DIR / sid
        marker = folder / ".private"
        marker.touch()
        self.assertEqual(self.client.post("/api/project/analyze", json=body).status_code, 404)
        marker.unlink()
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(folder.exists())

    def test_cross_site_and_invalid_upload(self):
        self.assertEqual(self.client.post("/api/project/upload",
                         headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)
        for name, data in [("bad.zip", b"not zip"), ("../sample.zip", sample_project())]:
            result = self.client.post("/api/project/upload", files={"file": (name, data)})
            self.assertEqual(result.status_code, 400)
        self.assertFalse(list(project_service.WORKSPACE_BASE_DIR.iterdir()))

    def test_advice_rate_limit_does_not_block_static_features(self):
        for n in range(4):
            response = self.client.post("/api/project/advice", json={"session_id": "a"*32},
                                        headers={"X-Forwarded-For": f"192.0.2.{n}"})
            self.assertEqual(response.status_code, 404 if n < 3 else 429)
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_rolling_limits(self):
        with patch.object(limits, "monotonic", return_value=0) as now:
            for route, maximum in [("/api/health", 90), ("/api/project/upload", 6)]:
                for _ in range(maximum):
                    self.assertFalse(limits.rate_limited("a", route))
                self.assertTrue(limits.rate_limited("a", route))
            for minute in range(6):
                now.return_value = minute * 60
                for n in range(10):
                    self.assertFalse(limits.rate_limited(str(n), "/api/project/advice"))
                self.assertTrue(limits.rate_limited("other", "/api/project/advice"))
            now.return_value = 360
            self.assertTrue(limits.rate_limited("other", "/api/project/advice"))
            now.return_value = 3600
            self.assertFalse(limits.rate_limited("other", "/api/project/advice"))
