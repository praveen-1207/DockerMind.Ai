"""Synthetic input only. Nothing in a fixture is executed."""
import asyncio
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import httpx
import yaml
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import github_service, project_service
from backend.app.services.confidentiality import scan_project


def project(files):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, value in files.items():
            archive.writestr(name, value)
    return data.getvalue()


class Generation(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(project_service, "WORKSPACE_BASE_DIR", self.root))
        self.client = self.enterContext(TestClient(app, base_url="http://127.0.0.1"))

    def upload(self, files):
        response = self.client.post("/api/project/upload", files={"file": ("project.zip", project(files))})
        self.assertEqual(response.status_code, 200)
        return response.json()["session_id"]

    def generate(self, files):
        sid = self.upload(files)
        response = self.client.post("/api/docker/generate", json={"session_id": sid})
        self.assertEqual(response.status_code, 200, response.text)
        output = response.json()
        self.assertIn("USER ", output["dockerfile"])
        service = next(iter(yaml.safe_load(output["docker_compose"])["services"].values()))
        self.assertEqual(service["ports"], [f"127.0.0.1:{output['port']}:{output['port']}"])
        self.assertFalse(set(service) & {"privileged", "volumes", "environment", "cap_add"})
        self.assertNotIn("docker.sock", str(output))
        return sid, output

    def test_next_app_upload(self):
        package = {"dependencies": {"next": "15", "react": "19"},
                   "scripts": {"build": "next build", "start": "next start"}}
        for standalone in (False, True):
            files = {"outer/project/package.json": "\ufeff" + json.dumps(package),
                     "outer/project/app/layout.tsx": "", "outer/project/app/page.tsx": "",
                     "outer/project/app/(admin)/page.tsx": "", "outer/project/components/types.ts": ""}
            if standalone:
                files["outer/project/next.config.ts"] = "export default { output: 'standalone' }"
            sid, output = self.generate(files)
            info = self.client.post("/api/project/analyze", json={"session_id": sid}).json()
            self.assertEqual((info["language"], info["framework"], info["port"]), ("TypeScript", "Next.js", 3000))
            self.assertEqual(info["entry_point"], "app/page.tsx")
            self.assertEqual(len(info["dependencies"]), 2)
            self.assertIn("RUN npm run build", output["dockerfile"])
            self.assertEqual(".next/standalone" in output["dockerfile"], standalone)
            self.assertIn('CMD ["node", "server.js"]' if standalone else 'CMD ["npm", "start"]', output["dockerfile"])

    def test_partial_next_upload_explains_missing_manifest(self):
        sid = self.upload({"app/layout.tsx": "", "app/page.tsx": "", "components/types.ts": ""})
        body = {"session_id": sid}
        data = self.client.post("/api/project/analyze", json=body).json()
        self.assertEqual(data["framework"], "Next.js (inferred)")
        self.assertIn("package.json", data["generation_issue"])
        self.assertNotIn("nginx", data["startup_command"])
        response = self.client.post("/api/docker/generate", json=body)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"], data["generation_issue"])

    def test_echoed_static_defaults_and_unsafe_override(self):
        sid = self.upload({"index.html": "hello"})
        data = self.client.post("/api/project/analyze", json={"session_id": sid}).json()
        body = dict(session_id=sid, port_override=data["port"], startup_command_override=data["startup_command"])
        response = self.client.post("/api/docker/generate", json=body)
        self.assertEqual(response.status_code, 200)
        self.assertIn('CMD ["nginx", "-g", "daemon off;"]', response.json()["dockerfile"])
        body["startup_command_override"] += "; unexpected"
        self.assertEqual(self.client.post("/api/docker/generate", json=body).status_code, 422)

    def test_python_without_manifest(self):
        _, output = self.generate({"main.py": "print(1)"})
        self.assertIn('CMD ["python", "main.py"]', output["dockerfile"])
        self.assertNotIn("pip install", output["dockerfile"])
        self.assertIn("No dependency manifest", str(output["strategy_notes"]))

    def test_fastapi_and_original_unchanged(self):
        files = {"main.py": "from fastapi import FastAPI\napp = FastAPI()",
                 "requirements.txt": "fastapi\nuvicorn", "Dockerfile": "FROM python\nUSER root",
                 ".dockerignore": "original", "docker-compose.yml": "services: {}"}
        sid, output = self.generate(files)
        self.assertIn('"uvicorn"', output["dockerfile"])
        self.assertIn(str(output["port"]), output["dockerfile"])
        for name, value in files.items():
            self.assertEqual((self.root / sid / "repo" / name).read_text(), value)
        self.assertNotEqual(output["dockerfile"], files["Dockerfile"])

    def test_node_start_and_lock(self):
        package = {"dependencies": {"express": "4"}, "scripts": {"start": "node server.js"}}
        _, output = self.generate({"package.json": json.dumps(package), "server.js": "", "package-lock.json": "{}"})
        self.assertIn("FROM node:22-alpine", output["dockerfile"])
        self.assertIn("npm ci", output["dockerfile"])
        self.assertIn('CMD ["npm", "start"]', output["dockerfile"])

    def test_react_build_directory(self):
        for tool, directory in [("vite", "dist"), ("react-scripts", "build")]:
            package = {"dependencies": {"react": "19", tool: "1"}, "scripts": {"build": "fixture"}}
            _, output = self.generate({"package.json": json.dumps(package)})
            self.assertIn("npm run build", output["dockerfile"])
            self.assertIn("COPY --from=builder /app/" + directory, output["dockerfile"])
            self.assertEqual(output["port"], 8080)

    def test_invalid_structure_cleans_workspace(self):
        sid = self.upload({"package.json": "[]"})
        response = self.client.post("/api/project/analyze", json={"session_id": sid})
        self.assertEqual(response.status_code, 422)
        self.assertFalse((self.root / sid).exists())

    def test_input_secrets_redacted(self):
        value = "synthetic-example-value"
        fake = "gh" + "p_" + "Z" * 34
        key = "-----BEGIN " + "PRIVATE KEY-----"
        files = {".env": "PASSWORD=" + value, ".docker/config.json": value,
                 ".ssh/id_rsa": key, "main.py": "token = " + fake,
                 "requirements.txt": "fastapi", "Dockerfile": "FROM python\nENV PASSWORD=" + value}
        sid = self.upload(files)
        url = f"/api/report/{sid}/download-zip"
        self.assertEqual(self.client.get(url).status_code, 404)
        body = {"session_id": sid}
        results = [self.client.post("/api/" + route, json=body) for route in
                   ("project/analyze", "docker/security-audit", "docker/generate")]
        for result in results:
            self.assertEqual(result.status_code, 200)
        self.assertIn("CONF-FILE", results[1].text)
        self.assertIn("CONF-VALUE", results[1].text)
        self.assertTrue(results[2].json()["dockerignore"].endswith("\n**\n"))
        with zipfile.ZipFile(io.BytesIO(self.client.get(url).content)) as bundle:
            text = "".join(bundle.read(name).decode() for name in bundle.namelist())
        for secret in [key, value, fake]:
            self.assertNotIn(secret, text + "".join(result.text for result in results))
        bad = self.client.post("/api/docker/generate", json=dict(body, startup_command_override="python " + fake))
        self.assertEqual(bad.status_code, 422)
        self.assertNotIn(fake, bad.text)

    def test_credential_categories(self):
        target = self.root / "fixture"
        for text in ["AK" + "IA" + "X" * 16, "postgresql://sample:synthetic@db.invalid/db",
                     "api_key=synthetic-value", "-----BEGIN " + "RSA PRIVATE KEY-----"]:
            target.write_text(text)
            self.assertEqual(scan_project(self.root)[0].rule_id, "CONF-VALUE")

    def test_bundle_revalidation(self):
        sid, _ = self.generate({"main.py": "print(1)"})
        (self.root / sid / "generated" / "docker-compose.yml").write_text("services:\n  app:\n    privileged: true")
        self.assertEqual(self.client.get(f"/api/report/{sid}/download-zip").status_code, 422)

    def test_public_snapshot_without_auth(self):
        requests = []
        def respond(request):
            self.assertNotIn("authorization", request.headers)
            requests.append(request.url.host)
            if request.url.host == "api.github.com":
                return httpx.Response(200, json={"private": False, "size": 1, "stargazers_count": 0, "default_branch": "main"})
            return httpx.Response(200, stream=httpx.ByteStream(project({"repo/main.py": "pass"})))

        client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        with patch.object(github_service.httpx, "AsyncClient", return_value=client):
            result = asyncio.run(github_service.import_public_repo("example", "demo", self.root / "repo"))
        self.assertNotIn("error", result)
        self.assertEqual(requests, ["api.github.com", "codeload.github.com"])
        self.assertTrue((self.root / "repo/main.py").exists())
