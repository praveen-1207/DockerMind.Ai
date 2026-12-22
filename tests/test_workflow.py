"""Offline integration checks, using only temporary workspaces."""
import asyncio
import io
import os
import stat
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import project_service as projects, docker_build_service as builds
from backend.app.services.verification_service import validate_github_url
from backend.app.ai import error_analyzer, ollama_client
from backend.app.ai.fix_generator import apply_surgical_fix


def archive(name="sample/main.py", body="print(1)"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, body)
    return out.getvalue()


class Workflow(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(projects, "WORKSPACE_BASE_DIR", self.root))
        self.enterContext(patch.object(builds, "BUILD_SESSIONS", {}))
        self.client = self.enterContext(TestClient(app))

    def upload(self, data):
        return self.client.post("/api/project/upload", files={"file": ("code.zip", data)})

    def test_zip_workflow(self):
        session = self.upload(archive()).json()["session_id"]
        data = {"session_id": session}
        analysis = self.client.post("/api/project/analyze", json=data)
        self.assertEqual(analysis.status_code, 200, analysis.text)
        generated = self.client.post("/api/docker/generate", json=data)
        self.assertEqual(generated.status_code, 200, generated.text)
        self.assertIn("FROM ", generated.json()["dockerfile"])
        check = self.client.post("/api/docker/security-audit", json=data)
        self.assertEqual(check.status_code, 200, check.text)
        bundle = self.client.get(f"/api/report/{session}/download-zip")
        self.assertIn("Dockerfile", zipfile.ZipFile(io.BytesIO(bundle.content)).namelist())
        with patch.object(builds, "is_docker_available") as docker:
            build = self.client.post("/api/docker/build", json=dict(data, simulate_build=True)).json()["build_id"]
            for _ in range(50):
                logs = self.client.get(f"/api/docker/build/{build}/logs").json()
                if logs["status"] != "building":
                    break
                time.sleep(.02)
            self.assertEqual(logs["status"], "success")
            self.assertNotIn(str(self.root), str(logs))
            self.assertIn("No image", self.client.get(f"/api/report/{build}").json()["markdown_summary"])
            bundle = self.client.get(f"/api/report/{session}/download-zip")
            self.assertIn("DOCKER_REPORT.md", zipfile.ZipFile(io.BytesIO(bundle.content)).namelist())
            docker.assert_not_called()

    def test_archive_entry_limit(self):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for number in range(501):
                z.writestr(str(number), "")
        self.assertEqual(self.upload(out.getvalue()).status_code, 400)
        self.assertFalse(list(self.root.iterdir()))

    def test_invalid_archives_cleanup(self):
        link = zipfile.ZipInfo("link")
        link.external_attr = stat.S_IFLNK << 16
        for data in [b"invalid", archive("../other"), archive("C:/file"), archive("a/file").replace(b"a/file", b"a\\file"),
                     archive(link), archive("large", b"x" * (5 * 1024**2 + 1))]:
            self.assertEqual(self.upload(data).status_code, 400)
            self.assertEqual(list(self.root.iterdir()), [])

    def test_upload_limit_and_body_limit(self):
        with patch("backend.app.api.routes.repository.MAX_REPO_SIZE_MB", 0):
            self.assertEqual(self.upload(archive()).status_code, 413)
        self.assertFalse(list(self.root.iterdir()))
        response = self.client.post("/api/project/analyze", json={"session_id": "x" * 1100000})
        self.assertEqual(response.status_code, 413)

    def test_session_owner_and_expiration(self):
        sid, folder = projects.create_session()
        with patch.object(projects, "principal") as principal:
            principal.get.return_value = "someone-else"
            with self.assertRaises(projects.UnknownSession):
                projects.get_project_dir(sid)
        os.utime(folder / ".dockmind-owner", (1, 1))
        self.assertEqual(projects.expire_workspaces(), 0)
        self.assertFalse(folder.exists())
        for value in ["..", "", "../" + sid, sid]:
            self.assertEqual(self.client.post("/api/project/analyze", json={"session_id": value}).status_code, 404)

    def test_local_origin(self):
        response = self.client.post("/api/project/upload", headers={"Origin": "https://example.org"})
        self.assertEqual(response.status_code, 403)

    def test_invalid_repository(self):
        for url in ["file:///local", "http://github.com/a/b", "https://localhost/a/b",
                    "https://github.com@127.0.0.1/a/b", "https://github.com/a/.."]:
            self.assertFalse(validate_github_url(url)[0])
        self.assertEqual(validate_github_url("https://github.com/a/b.git")[1:3], ("a", "b"))

    def test_static_findings_and_redaction(self):
        text = "FROM python AS build\nUSER 101\nfrom alpine\nuser 0\nARG TOKEN=samplevalue\nRUN chmod 777 /app"
        sid = self.upload(archive("Dockerfile", text)).json()["session_id"]
        result = self.client.post("/api/docker/security-audit", json={"session_id": sid})
        self.assertNotIn("samplevalue", result.text)
        codes = {issue["rule_id"] for issue in result.json()["issues"]}
        self.assertTrue({"IMG-01", "DOCK-005", "SEC-010", "PERM-01", "HEALTH-01"} <= codes, codes)
        self.assertFalse(apply_surgical_fix(sid, "../other", "a", "b")[0])
        self.assertEqual(self.client.post("/api/docker/generate", json={"session_id": sid, "port_override": 99999}).status_code, 422)

    def test_docker_timeout_and_unavailable(self):
        for error in [FileNotFoundError(), subprocess.TimeoutExpired("docker", 3)]:
            with patch.object(subprocess, "run", side_effect=error):
                self.assertFalse(builds.is_docker_available())

    def test_ai_invalid_or_offline(self):
        with patch.object(ollama_client.httpx.AsyncClient, "get", side_effect=OSError()):
            self.assertFalse(asyncio.run(ollama_client.check_ollama_status())["running"])
        status = {"running": True, "target_model_installed": True}
        for reply in ["invalid", "[]", '{"affected_file":"../other"}']:
            with patch.object(error_analyzer, "check_ollama_status", return_value=status), patch.object(
                    error_analyzer, "query_ollama", return_value=(True, reply)):
                result = asyncio.run(error_analyzer.analyze_build_error("FROM alpine", ["ERROR: bad"], "example"))
                self.assertIn("Static", result["engine"])
                self.assertFalse(result["replacement_snippet"])
