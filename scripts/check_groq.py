"""Opt-in live Groq smoke check. Only synthetic prompts, no files or builds."""
import asyncio
import json
import re

import yaml

from backend.app.ai.provider import groq_json
from backend.app.services.dockerfile_service import generate_dockerignore
from backend.app.services.output_policy import validate_output

CASES = {
    "python": "Python execute python main.py, stdlib only, listens on 8000",
    "fastapi": "FastAPI main:app requirements.txt includes uvicorn, port 8000",
    "flask": "Flask app:app requirements.txt includes gunicorn, port 8000",
    "node": "Node server.js package.json npm start port 8000",
    "react": "React CRA npm run build produces build/, serve via nginxinc/nginx-unprivileged:alpine on 8080",
    "vite": "Vite npm run build produces dist/, serve via nginxinc/nginx-unprivileged:alpine on 8080",
    "typescript": "TypeScript npm run build then npm start server on 8000",
    "fullstack": "Express serves compiled React assets, npm run build then npm start on 8000",
}


async def main():
    failed = []
    for name, spec in CASES.items():
        port = 8080 if name in {"react", "vite"} else 8000
        expected = {
            "python": ["python", "main.py"],
            "fastapi": ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
            "flask": ["gunicorn", "-b", "0.0.0.0:8000", "app:app"],
            "react": ["nginx", "-g", "daemon off;"],
            "vite": ["nginx", "-g", "daemon off;"],
        }.get(name, ["npm", "start"])
        ok, raw = await groq_json(
            f"Generate complete Dockerfile and Compose YAML for {spec}. Use JSON fields dockerfile and compose. "
            "Use pinned major version image, WORKDIR, COPY, explicit nonroot USER, EXPOSE, exec JSON CMD. "
            f"Use literal newlines in decoded fields, uppercase Dockerfile instructions, end with CMD {json.dumps(expected)}. "
            "Node projects have package.json but no lockfile. Use npm install before build. "
            "Compose must have only services.app with build mapping context '.' and dockerfile 'Dockerfile', "
            f"ports list ['127.0.0.1:{port}:{port}']. No markdown, credentials or placeholders.",
            ("dockerfile", "compose"), 1800,
        )
        if not ok:
            raise SystemExit(f"{name}: {raw}")
        data = json.loads(raw)
        dockerfile, compose = data["dockerfile"], data["compose"]
        try:
            check(dockerfile, compose, name, port, expected)
        except (ValueError, AssertionError, KeyError, IndexError, TypeError) as exc:
            print(name, "FAIL", type(exc).__name__)
            failed.append(name)
        await asyncio.sleep(3)
    if failed:
        raise SystemExit("Rejected: " + ", ".join(failed))


def check(dockerfile, compose, name, port, expected):
    validate_output(dockerfile, generate_dockerignore(), compose)
    assert yaml.safe_load(compose)["services"]["app"]["ports"] == [f"127.0.0.1:{port}:{port}"]
    assert all(re.search("^" + op + " ", dockerfile, re.M) for op in ("COPY", "WORKDIR", "USER"))
    assert re.findall(r"^USER (.+)", dockerfile, re.M)[-1] not in {"root", "0"}
    assert f"EXPOSE {port}" in dockerfile
    cmd = json.loads(re.findall(r"^CMD (.+)", dockerfile, re.M)[-1])
    assert cmd == expected
    if name in {"fastapi", "flask"}:
        assert "pip install" in dockerfile and "requirements.txt" in dockerfile
    if name in {"react", "vite", "typescript", "fullstack"}:
        assert "npm run build" in dockerfile
    print(name, "PASS")


if __name__ == "__main__":
    asyncio.run(main())
