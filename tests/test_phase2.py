"""Offline production-policy, resource, import and model contract tests."""
import asyncio
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app import main
from backend.app.ai import error_analyzer, provider
from backend.app.ai.fix_generator import apply_surgical_fix
from backend.app.services import github_service, project_service
from backend.app.services.verification_service import validate_and_extract_zip, validate_github_url


def zipped(name, content=b"test"):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content)
    return output.getvalue()


class PhaseTwo(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(project_service, "WORKSPACE_BASE_DIR", self.root))

    def test_hosted_configuration_fails_closed(self):
        for demo, builds in [("false", "false"), ("true", "true")]:
            result = subprocess.run(
                [sys.executable, "-c", "import backend.app.main"],
                capture_output=True, text=True, timeout=20,
                env=dict(os.environ, RENDER="true", DEMO_MODE=demo, DEMO_BUILDS_ENABLED=builds,
                         DOCKMIND_WORKSPACE_DIR=str(self.root)),
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("requires DEMO_MODE" if demo == "false" else "require DEMO_BUILDS", result.stderr)

    def test_duplicate_assertions_are_rejected(self):
        with patch.object(main, "CLOUDFLARE_ACCESS_ENABLED", True), patch.object(
            main, "verify_access_assertion"
        ) as verifier, TestClient(main.app, base_url="http://127.0.0.1") as client:
            response = client.get("/api/health", headers=[("Cf-Access-Jwt-Assertion", "fixture")] * 2)
            self.assertEqual(response.status_code, 401)
            verifier.assert_not_awaited()

    def test_busy_and_full_imports(self):
        with TestClient(main.app, base_url="http://127.0.0.1") as client:
            with patch.object(main, "imports", asyncio.Semaphore(0)):
                self.assertEqual(client.post("/api/project/upload").status_code, 429)
                self.assertEqual(client.get("/").status_code, 200)
            with patch.object(main, "expire_workspaces", return_value=8):
                self.assertEqual(client.post("/api/repository/verify").status_code, 503)

    def test_storage_failure_removes_unmarked_session(self):
        with TestClient(main.app, base_url="http://127.0.0.1") as client, patch.object(
            Path, "write_text", side_effect=OSError(28, "fixture storage full")
        ):
            result = client.post("/api/project/upload", files={"file": ("test.zip", zipped("main.py"))})
            self.assertEqual(result.status_code, 503)
            self.assertNotIn("fixture", result.text)
            self.assertFalse(list(self.root.iterdir()))

    def test_embedded_archive_and_reserved_names(self):
        cases = [("project.zip", b"test"), ("nested.bin", zipped("sample")),
                 ("NUL.txt", b""), ("folder./app", b""), ("folder/main.py ", b"")]
        for name, payload in cases:
            with self.subTest(name=name):
                with TestClient(main.app, base_url="http://127.0.0.1") as client:
                    result = client.post("/api/project/upload", files={"file": ("test.zip", zipped(name, payload))})
                    self.assertEqual(result.status_code, 400)
                    self.assertFalse(list(self.root.iterdir()))

    def test_small_expansion_budget(self):
        source = self.root / "source.zip"
        source.write_bytes(zipped("data.txt", b"x" * (1024**2 + 1)))
        with patch("backend.app.services.verification_service.MAX_REPO_SIZE_MB", 1):
            self.assertFalse(validate_and_extract_zip(source, self.root / "repo")[0])
            self.assertFalse((self.root / "repo").exists())

    def test_fixed_hosts_and_no_redirects(self):
        for url in ("https://github.com.example.org/a/b", "https://github.com:8443/a/b",
                    "https://github.com/a/b?ref=test", "https://github.com/a/b#test"):
            self.assertFalse(validate_github_url(url)[0])
        for case in ("redirect", "oversized", "snapshot_redirect"):
            hosts = []

            def respond(request):
                hosts.append(request.url.host)
                if case == "redirect" or request.url.host == "codeload.github.com":
                    return httpx.Response(302, headers={"Location": "https://127.0.0.1/"})
                return httpx.Response(200, json={"size": 999999 if case == "oversized" else 1})

            client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
            with patch.object(github_service.httpx, "AsyncClient", return_value=client) as factory:
                result = asyncio.run(github_service.import_public_repo("fixture", "repo", self.root / "target"))
                self.assertFalse(factory.call_args.kwargs["follow_redirects"])
                self.assertFalse(factory.call_args.kwargs["trust_env"])
            self.assertIn("error", result)
            expected = ["api.github.com"] + (["codeload.github.com"] if case == "snapshot_redirect" else [])
            self.assertEqual(hosts, expected)
            self.assertFalse(list(self.root.iterdir()))

    def test_import_failures_have_no_snapshot(self):
        for status, headers, expected in [
            (404, {}, "not found or private"),
            (403, {}, "denied access"),
            (403, {"x-ratelimit-remaining": "0"}, "request limit"),
            (429, {}, "request limit"),
            (503, {}, "HTTP 503"),
        ]:
            with self.subTest(status=status), TestClient(main.app, base_url="http://127.0.0.1") as client:
                def respond(request):
                    return httpx.Response(status, headers=headers, text="upstream diagnostics")

                upstream = httpx.AsyncClient(transport=httpx.MockTransport(respond))
                with patch.object(github_service.httpx, "AsyncClient", return_value=upstream):
                    data = client.post("/api/repository/verify", json={
                        "github_url": "https://github.com/fixture/repo"
                    }).json()
                self.assertIn(expected, data["message"])
                self.assertNotIn("upstream diagnostics", data["message"])
                self.assertFalse(any(data[key] for key in ("accessible", "valid", "session_id", "default_branch")))
                self.assertFalse(list(self.root.iterdir()))

    def test_single_exact_edit_only(self):
        sid, folder = project_service.create_session()
        repo = folder / "repo"
        repo.mkdir()
        file = repo / "Dockerfile"
        file.write_text("FROM example\nUSER old\n")
        for target, before in [("README", "USER old"), ("Dockerfile", "missing")]:
            self.assertFalse(apply_surgical_fix(sid, target, before, "USER new")[0])
        self.assertTrue(apply_surgical_fix(sid, "Dockerfile", "USER old", "USER new")[0])
        self.assertEqual(file.read_text(), "FROM example\nUSER old\n")
        self.assertEqual((folder / "generated" / "Dockerfile").read_text(), "FROM example\nUSER new\n")
        self.assertFalse(apply_surgical_fix(sid, "Dockerfile", "USER old", "USER new")[0])

    def test_static_diagnosis_does_not_propose_ungrounded_edits(self):
        result = asyncio.run(error_analyzer.analyze_build_error("FROM scratch", ["error: unknown"], "fixture"))
        self.assertIn("Static", result["engine"])
        self.assertFalse(result["replacement_snippet"])

    def test_busy_provider_rejects_duplicate(self):
        async def exercise():
            lock = asyncio.Lock()
            with patch.object(provider, "_lock", lock), patch.multiple(
                provider.config, AI_PROVIDER="groq", GROQ_API_KEY="synthetic", AI_ERROR=""
            ), patch.object(httpx.AsyncClient, "post") as post:
                async with lock:
                    ok, message = await provider.query_advice("test")
                self.assertFalse(ok)
                self.assertIn("busy", message)
                post.assert_not_called()

        asyncio.run(exercise())
