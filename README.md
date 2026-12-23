# DockerMind.AI

[Public release checks](docs/staging.md) cover Render, Vercel and end-to-end verification. Run `python -m scripts.check_deployment --fixtures` in the project environment for disposable browser inputs.

Analyze a public GitHub snapshot or ZIP, detect frameworks and dependencies, generate draft Docker files and export static security findings. Audit the original root Dockerfile before generating separate review files. Originals are never replaced.

Only public GitHub repositories and sanitized ZIPs are supported. See the [future isolated builder design](docs/isolated-builder.md).

**No image is built or run.** The local report checks for a FROM declaration and summarizes static findings. It cannot establish build success, runtime security, package safety or CIS compliance.

[Phase 2 verification](docs/phase2.md) | [Public deployment](docs/deployment.md) | [Architecture](docs/architecture.md) | [Audit and tests](docs/audit.md)

## Public hosting

Use DEMO_MODE=true and DEMO_BUILDS_ENABLED=false on Render. Visitors open the dashboard directly. Anonymous workspace cookies isolate hosted projects. See [deployment](docs/deployment.md) for rate limits and external Cloudflare settings.

GET / is the public liveness probe. GET /api/health reports public service status. Use local development mode only on loopback. See [deployment instructions](docs/deployment.md).

## Optional AI tips

Groq is the default provider. See the [migration report and setup](docs/groq-migration.md). Set AI_PROVIDER=groq, GROQ_MODEL=openai/gpt-oss-120b and GROQ_API_KEY in ignored backend/.env for npm run dev. Direct Uvicorn starts read process variables. Render needs its own secret. Never put provider keys in Vercel, Vite settings or tracked examples.

Use AI_PROVIDER=static to disable Groq. Dockerfile and Compose generation, analysis and build diagnostics run without an AI key.

## Windows setup

Use PowerShell in the repository root with Python 3.12, the Windows Python launcher and Node.js 22.14 or compatible newer Node 22 with npm. Create the root environment once and refresh dependencies after changes.

~~~powershell
py -3.12 --version
node --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm.cmd --prefix frontend ci
npm.cmd run dev
~~~

Open [the app](http://127.0.0.1:3000). Express starts Uvicorn on loopback port 8001 and proxies /api. Stop with Ctrl+C. To run only the API, stop the launcher first.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001
~~~

[Interactive API docs](http://127.0.0.1:8001/docs) and [diagnostics](http://127.0.0.1:8001/api/health) are local.

## Optional engines and environment

- Install Docker Desktop for Windows for diagnostics. Start it with Linux containers enabled and check `docker info`. Only this availability probe runs. Never expose the daemon or mount a host socket in the web service.
- Only failed local checks can request model suggestions. Generated projects generally pass the FROM check, so the usual flow never invokes AI. Review suggestions before applying. The static audit works offline.
- See [launcher settings](.env.example) and [API settings](backend/.env.example). Supply process variables such as `$env:PORT = "3000"`. The API does not load .env. Keep credentials out of browser-visible VITE_ variables.
- Use a dedicated private DOCKMIND_WORKSPACE_DIR. Default storage is dockmind_workspaces under system temp. NODE_ENV=production or DEMO_MODE=true enables hosted resource limits.

## Tests and build

Run with development settings. The integration check starts disposable loopback services.

~~~powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m compileall -q backend tests scripts
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm.cmd --prefix frontend test
npm.cmd run lint
npm.cmd run build
.\.venv\Scripts\python.exe -m scripts.check_workflow
npm.cmd --prefix frontend audit
.\.venv\Scripts\python.exe -m scripts.check_deployment
~~~

Lint runs TypeScript with no emit. Vite builds frontend/dist. Preview alone does not start the API.

## API

| Route | Input and behavior |
| --- | --- |
| GET / | Public liveness on API host |
| GET /api/health | Python, optional engines and check availability |
| POST /api/repository/verify | JSON github_url for public HTTPS github.com/owner/repo. Check valid and message. |
| DELETE /api/project/{session_id} | Remove the current visitor's temporary workspace |
| POST /api/project/upload | Multipart file containing a ZIP. Returns session_id. |
| POST /api/project/analyze | JSON session_id returns metadata |
| POST /api/docker/generate | session_id plus optional port_override, startup_command_override, base_image_override, include_compose, non_root and use_multistage |
| POST /api/docker/security-audit | session_id and optional dockerfile and dockerignore. Omit both to inspect files. |
| POST /api/docker/build | Local check requires session_id and simulate_build=true. Actual builds return 503. |
| GET /api/docker/build/{id}/logs | Poll status |
| POST /api/docker/build/{id}/cancel | Request cancellation |
| POST /api/docker/build/{id}/fix | build_id, session_id and apply_fix. Preview before approving an edit. |
| GET /api/report/{id} | Report after a successful local check |
| GET /api/report/{session_id}/download-zip | Docker files plus report when available |

## Structure and limits

- frontend/src contains the React, TypeScript and Tailwind workflow and API client. frontend/server.ts handles startup.
- backend/app contains FastAPI routes, Pydantic schemas, configuration, analyzers, services and AI integrations. tests and scripts contain checks.
- A single process manages temporary files and in-memory records. No database is required. Ordinary sessions expire after one idle hour. Restarts may remove temporary projects.
- Local limits are 50 MiB compressed and expanded and 5 MiB per file. Hosted limits are 10 MiB and 1 MiB per file. Both allow 500 entries. Only stored and deflated ZIPs are accepted. Common nested archive extensions and embedded ZIP signatures are rejected. No recursive extraction occurs. Dockerfile inspection accepts up to 64 KiB and 2,000 lines. The public importer rejects redirects and cannot authenticate to private repositories.
- Use copies without credentials. Hosted code passes through hosting providers. Review installation steps, commands, ignores, ports and base images. Templates may assume npm, Vite dist output, Next standalone output or Debian-based Python. Generic projects need manual edits.
