"""Offline production-policy, resource, import and model contract tests."""
import asyncio
import io
import json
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
from backend.app.ai import error_analyzer, ollama_client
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
        with patch.object(main, "REQUIRE_CLOUDFLARE_ACCESS", True), patch.object(
            main, "verify_access_assertion"
        ) as verifier, TestClient(main.app) as client:
            response = client.get("/api/health", headers=[("Cf-Access-Jwt-Assertion", "fixture")] * 2)
            self.assertEqual(response.status_code, 401)
            verifier.assert_not_awaited()

    def test_busy_and_full_imports(self):
        with TestClient(main.app) as client:
            with patch.object(main, "imports", asyncio.Semaphore(0)):
                self.assertEqual(client.post("/api/project/upload").status_code, 429)
                self.assertEqual(client.get("/").status_code, 200)
            with patch.object(main, "expire_workspaces", return_value=8):
                self.assertEqual(client.post("/api/repository/verify").status_code, 503)

    def test_storage_failure_removes_unmarked_session(self):
        with TestClient(main.app) as client, patch.object(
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
                with TestClient(main.app) as client:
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

    def test_single_exact_edit_only(self):
        sid, folder = project_service.create_session()
        repo = folder / "repo"
        repo.mkdir()
        file = repo / "Dockerfile"
        file.write_text("FROM example\nUSER old\n")
        for target, before in [("README", "USER old"), ("Dockerfile", "missing")]:
            self.assertFalse(apply_surgical_fix(sid, target, before, "USER new")[0])
        self.assertTrue(apply_surgical_fix(sid, "Dockerfile", "USER old", "USER new")[0])
        self.assertEqual(file.read_text(), "FROM example\nUSER new\n")
        self.assertFalse(apply_surgical_fix(sid, "Dockerfile", "USER old", "USER new")[0])

    def test_ungrounded_model_edit_falls_back(self):
        answer = dict(error_summary="summary", root_cause="cause", explanation="advice",
                      affected_file="Dockerfile", original_snippet="unseen", replacement_snippet="different")
        status = {"running": True, "target_model_installed": True}
        with patch.object(error_analyzer, "check_ollama_status", return_value=status), patch.object(
            error_analyzer, "query_ollama", return_value=(True, json.dumps(answer))
        ) as model:
            result = asyncio.run(error_analyzer.analyze_build_error("x" * 60000 + "unseen", ["error"], "fixture"))
            self.assertLess(len(model.call_args.args[0]), 8000)
            self.assertIn("Static", result["engine"])
            self.assertFalse(result["replacement_snippet"])

    def test_model_timeout_and_serialization(self):
        active = peak = 0

        async def answer(*args, **kwargs):
            nonlocal active, peak
            active += 1
            peak = max(active, peak)
            try:
                await asyncio.sleep(.03)
                return httpx.Response(200, json={"response": "{}"})
            finally:
                active -= 1

        async def exercise():
            with patch.object(ollama_client, "_inference", asyncio.Lock()), patch.object(
                httpx.AsyncClient, "post", side_effect=answer
            ):
                responses = await asyncio.gather(*(ollama_client.query_ollama("test") for _ in range(2)))
                self.assertTrue(all(ok for ok, _ in responses))
                self.assertEqual(peak, 1)
                with patch.object(ollama_client, "OLLAMA_REQUEST_TIMEOUT", .01):
                    ok, msg = await ollama_client.query_ollama("test")
                    self.assertFalse(ok)
                    self.assertIn("timed out", msg)

        asyncio.run(exercise())
