# Phase 2 release verification

**VERIFIED** Local development and a restricted deployment simulation passed. **BLOCKED** Public launch and live provider sign-off. An approved private staging attempt with non-sensitive fixtures is reasonable. Keep real users and confidential projects out until the hosted checks pass.

## Revision and scope

**VERIFIED** Local main and the remote refs/heads/main both resolved to b2df4f0844b405c198f528f050cebcae9b45e395. The starting workspace had 14 edits and an untracked Phase 1 report. The results apply to the working tree, including those changes. No push, deploy, public listener, account change or Docker startup was performed.

## Environments and controls

| Status | Environment | Behavior |
| --- | --- | --- |
| VERIFIED | Local | Loopback Express on 3000 proxies to Uvicorn on 8001. Use [Windows setup](../README.md). Offline static analysis, optional loopback Ollama and the Docker info probe are available. Image execution remains disabled. |
| FIXED | Private staging | The [Render Blueprint](../render.yaml) uses DEMO_MODE=true for mandatory Access and build restrictions. RENDER=true without demo mode now fails startup. Enabling DEMO_BUILDS_ENABLED in hosted mode fails startup. Hosted health skips local engine probes. |
| BLOCKED | Public production | No approved launch, live identity or capacity evidence, durable sessions, isolated build workers or comprehensive runtime security tests. The private service must retain the allowlist. |

**VERIFIED** The API uses the signed Cloudflare assertion, RS256, a team-specific issuer, a single expected audience, expiry, and a normalized allowlisted email. Arbitrary identity headers do not authenticate. The email determines workspace ownership. The root is public liveness. The remaining routes require authentication in hosted mode. API docs are disabled there. Duplicate assertion headers are rejected. Hosted clients use the same-origin rewrite. No cross-origin browser access is granted by the API.

**NOT TESTED** Current Cloudflare signing keys, provider key rotation, actual Access login, session revocation latency, DNS changes, platform header preservation, TLS termination, or hosted CORS behavior. Offline tests use generated signing keys and mock transport. They do not prove resilience to compromised DNS. The GitHub client uses fixed HTTPS hosts, default TLS validation, no environment proxy and no redirect following. Restrict outbound traffic at the hosting layer where available.

## Phase 2 changes

| Status | Files | Purpose |
| --- | --- | --- |
| FIXED | backend/app/core/config.py, core/demo_access.py, main.py, backend/.env.example | Fail-closed Render settings, validation, assertion handling, hosted CORS, body deadlines, capacity and storage responses |
| FIXED | backend/app/services/project_service.py, verification_service.py, docker_build_service.py | Cleanup after marker failure, nested archive restrictions and hosted build gate |
| FIXED | backend/app/api/routes/build.py, health.py, backend/app/ai/error_analyzer.py, fix_generator.py, ollama_client.py | Bound edits and previews, prevent duplicate diagnosis, disable hosted engine probes and organize the inference lock |
| FIXED | render.yaml, backend/requirements.txt, backend/constraints.txt | Uvicorn connection limits and pinned runtime resolution |
| FIXED | frontend/package.json, package-lock.json, src/components/HeroSection.tsx | Remove unused direct autoprefixer and esbuild declarations, show hosted ZIP limit |
| VERIFIED | frontend/vercel.ts, frontend/vite.config.ts | Existing configuration retained. The app has one page and in-memory stages. Refresh returns to input. |
| VERIFIED | tests/test_phase2.py, frontend/api-proxy.test.ts, scripts/check_deployment.py | New regressions and repeatable signed local service check |
| FIXED | README.md, docs/architecture.md, docs/audit.md, docs/deployment.md, docs/phase2.md | Current operations, limits and release decision |

## Verification evidence

Run from the repository root after installing the pinned requirements and frontend lock in a clean environment. Python below denotes that environment's interpreter.

| Status | Command or check | Observed result |
| --- | --- | --- |
| VERIFIED | python -m compileall -q backend scripts tests | Syntax passed |
| VERIFIED | python -m unittest discover -s tests | 46 passed. The storage test intentionally logs errno 28. Starlette warns that its HTTPX TestClient support is deprecated. |
| VERIFIED | npm.cmd --prefix frontend test | 6 passed. Includes production assertion forwarding, request body, client error cases and Vercel config evaluation. |
| VERIFIED | npm.cmd ci --include=dev, npm.cmd run lint, npm.cmd run build in a clean frontend copy | 138 packages installed, TypeScript passed, 1,676 modules, 116.34 kB gzip JS |
| VERIFIED | python -m scripts.check_workflow | Real TypeScript client, Express proxy and loopback FastAPI upload, analysis, generation and audit passed |
| VERIFIED | python -m scripts.check_deployment --github | Reads render.yaml, binds Uvicorn only to loopback and seeds an ephemeral public key. Signed two-user checks, spoofed email, missing, invalid, expired and wrong audience assertions, isolation, ZIP, audit, bundle, both build gates and octocat/Hello-World analysis passed. Omit --github for offline use. |
| VERIFIED | Render start command from the root with host changed to loopback and an ephemeral port | Python 3.12.10 returned 200 for / and 401 for unauthenticated /api/health |
| VERIFIED | Temporary Chrome and Playwright harness with signed test headers and locally served built assets | Reloaded index.html, uploaded ZIP, analyzed, generated, audited and parsed static-audit.json at 390, 768 and 1366 px. Two findings per run. |
| VERIFIED | Archive and failure fixtures | Traversal, links, reserved names, oversized expanded data, nested ZIP content, invalid URLs, mock redirects, oversized GitHub metadata, expiration, storage failure, full and busy admission all passed. No imported code executed. |
| VERIFIED | pip check, pip list --outdated and pip-audit on pip freeze of the clean runtime | No broken requirements or known advisories among 23 resolved runtime packages. Only pip itself appeared outdated. The scanner installation timed out once and passed on retry in a separate environment. Runtime versions are pinned without artifact hashes. |
| VERIFIED | npm.cmd audit and npm.cmd ls --all in the clean frontend copy | Zero known advisories and consistent dependency tree. The initial outdated check listed 10 updates including the subsequently removed direct autoprefixer dependency. Deferred unrelated upgrades including Express 5. |
| VERIFIED | Local Ollama | Two concurrently submitted requests returned valid JSON in 8.03 seconds combined. Ollama reported 1.2 GB loaded, CPU execution and a 4096-token context. Tests verified serialized inference, timeout, invalid output, missing model service, oversized prompt clipping, unseen snippet rejection and exact single-file edits. |
| NOT TESTED | AI repair correctness | A syntactically valid recommendation may be wrong. Human review is mandatory. No generated repair was executed. |
| BLOCKED | Docker | CLI 29.6.1 selected desktop-linux. Its named pipe was absent. Docker Desktop was offline, com.docker.service stopped and WSL 2 docker-desktop stopped. This explains missing connectivity but does not diagnose a startup fault. |

To repeat the Python scan, run these commands in PowerShell with pip-audit installed in a separate tools environment and the application environment at .venv.

~~~powershell
$inventory = New-TemporaryFile
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding ascii $inventory.FullName
pip-audit --disable-pip --no-deps -r $inventory.FullName --progress-spinner off
~~~

The inventory includes transitive packages. Advisory coverage depends on published data. There was no registry audit of hosted infrastructure.

## Resource budget

**FIXED** Hosted limits are 10 MiB compressed and expanded, 1 MiB per file, 500 entries, 11 MiB multipart body and 1 MiB for other bodies. Common nested archive extensions and embedded ZIP signatures are rejected. Nested contents are never recursively expanded. One import at a time, four workspaces, two active API handlers, one Uvicorn worker, 16 concurrent connections/tasks and a five-second keep-alive limit. Four workspaces can hold about 40 MiB of extracted input plus overhead, spool files and generated artifacts. The idle TTL is one hour with a five-minute reaper and import-time checks. Busy and full responses use 429 and 503. The 45-second body deadline and 45-second GitHub fetch deadline are separate. They do not impose a total analysis CPU deadline.

**VERIFIED** A local Windows Python process reached 65.74 MiB peak working set after the signed smoke check, and 68.73 MiB after creating and extracting a synthetic 10,448,882-byte archive. Cumulative CPU time was 1.47 seconds, including fixture generation. This was a single process on local hardware.

**NOT TESTED** The [Render Free plan](https://render.com/docs/compute-plans) has 0.1 CPU and 512 MB. [Free service limitations](https://render.com/docs/free) include ephemeral storage and idle spin-down after 15 minutes. Local measurements cannot predict hosted latency or peak load. Keep Ollama off this tier. Check provider limits for request size, proxy timeout and cold starts. Place rate limits upstream and monitor resource usage before admitting testers.

## Hosted checklist after approval

1. **BLOCKED** Record the proposed commit and rollback revision. Confirm the selected revision includes the new constraints and deployment files. Review automatic deployments before pushing anything.
2. **BLOCKED** Follow [exact platform commands and variables](deployment.md). On Cloudflare create one self-hosted application for the whole custom hostname including /api/*. Allow only invited identities. Set the matching team domain, application AUD and comma-separated emails on Render. Keep the custom hostname proxied with strict TLS. See [Cloudflare token validation](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/).
3. **NOT TESTED** In the Render root Blueprint confirm Python 3.12.12, free plan, one instance and / as the health path. Verify 200 on /, and 401 on /api/health without an assertion. Confirm missing credentials fail startup in an isolated preview.
4. **NOT TESTED** In Vercel set root frontend, Node 22, Vite, RENDER_API_ORIGIN=https://SERVICE.onrender.com without /api, install npm ci --include=dev, build npm run lint && npm run build and output dist. Verify the [programmatic config](https://vercel.com/docs/project-configuration/vercel-ts) maps /api/:path* to the same suffix on Render and sets private, no-store. Use separate preview origins. Restrict preview URLs if the static shell must be private.
5. **NOT TESTED** Sign in at the protected hostname. Refresh / and confirm assets load. Confirm /api/health returns JSON 200 and static_check_available=false. Verify logout, a denied identity, direct provider URLs and two separate allowed identities. Confirm the second cannot read the first project. Never record assertion values in logs.
6. **NOT TESTED** With disposable inputs repeat the ZIP, public GitHub, audit JSON and configuration downloads. Check build rejection, cold start, near-limit uploads, simultaneous users, workspace expiry and provider logs. Record the observed revision, timestamps, response codes and memory. Stop if any identity, caching or isolation check fails.

**BLOCKED** Rollback requires provider access. Restrict Access immediately if isolation fails. Restore the previous known-good Render revision and environment, then the paired Vercel deployment and origin. Keep builds disabled. Verify liveness, anonymous rejection and signed access again. If no safe pair exists, suspend access pending remediation. Temporary sessions may be lost.

**BLOCKED** For optional local Docker diagnostics first review any existing auto-start workloads and published ports. When safe, launch Docker Desktop from Windows Start, select the WSL 2 Linux engine and wait for it to report running. Check `wsl --list --verbose`, `docker desktop status`, `docker context ls` and `docker --context desktop-linux info`. If it still fails, collect Docker Desktop diagnostics before changing settings. Keep unauthenticated TCP access disabled. A running daemon does not authorize builds.
