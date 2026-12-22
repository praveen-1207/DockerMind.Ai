# DockerMind.AI engineering audit

This is the Phase 1 record. See [Phase 2 verification](phase2.md) for current limits, scans, tests and release decisions.

## Verdict

Ready for local analysis. The restricted demo is a deployment candidate pending provider configuration and hosted tests. Public launch and untrusted builds remain blocked. No provider deployment was performed by the audit. GitHub deployment history returned 404 and neither hosting account was connected. During the work the remote advanced from 3d2b579 through 2abb678 to b2df4f0 independently. Check the actual deployed revision and any auto-deploy jobs before release.

| Area | Status | Evidence or outstanding work |
| --- | --- | --- |
| Frontend | READY | Clean install, type check, build and Chrome workflow |
| Backend | READY | Tested locally for single-worker static use |
| Docker | BLOCKED | Engine unavailable. There is no isolated build implementation. |
| AI | NEEDS ATTENTION | Local model returned JSON. End-to-end patch quality remains unverified. |
| Security | NEEDS ATTENTION | Require edge controls, multi-user hosted verification and resource testing |
| Configuration | NEEDS ATTENTION | Actual domain, Access settings and service origin required |
| Testing | NEEDS ATTENTION | Local suites pass. Live authentication, load, browser accessibility and runtime image tests remain. |
| Documentation | READY | See README and deployment guide |
| Deployment | BLOCKED | No verified provider access, production credentials or publication approval |

## Findings and changes

The original React/Vite app used Express to launch Python and proxy relative requests. It had no database or hosted routing. FastAPI used temporary directories, Git checkout, static generators and local Ollama. Docker builds were already gated. The former simulator printed untrusted content, claimed image operations and could indicate success without validation.

- Session lookup reduced arbitrary strings to basenames. Git checkout could bring links into file operations. The archive path check used string prefixes, lacked per-file enforcement and left failed imports behind. Workspace IDs now require a complete random identifier and owner marker. Public GitHub imports use bounded HTTPS snapshots. The ZIP checks reject traversal, unsupported compression, links, duplicates, oversized entries and excessive counts. Failed imports clean up. Idle expiry and capacity checks limit storage.
- The model previously selected a filesystem target and apply could regenerate a different suggestion. The API now checks the project and failed check, caches the preview and only accepts one exact Dockerfile match. Loopback-only inference has a deadline, response and context limits and serialized execution. Static findings come solely from rules.
- Removed dormant host build execution and fabricated layer progress. Docker info has a timeout. The retained local check only finds a FROM instruction. Neither this check nor the audit validates actual syntax, runtime permissions or image contents. The static rules cover common permission, image, user, secret, copy, ignore, package, layer, stage and health risks. They can miss multiline and inherited settings or flag safe cases.
- Removed an always-successful Compose health probe. Improved command quoting, port checks, package-lock fallback, Node templates, unprivileged static serving and loopback port publishing. Generated scripts still need human review. Do not run downloaded commands on untrusted inputs.
- Fixed conditional hooks, navigation, stale workflow state, polling errors, upload feedback and mobile overflow. Added original-file auditing and downloadable JSON. Removed unused Google AI, motion, dotenv and JSZip type packages. Updated Python dependencies in an isolated environment.
- No application files were deleted. The nested empty DockerMind.Ai/backend/app/services/project_service.py is unused. The root package forwards scripts to frontend. schemas/project.py is a compatibility export. No database or container stack was added.

## Reproducible verification

Use the exact setup and test sequence in [README](../README.md). Commands below use the Python 3.12.10 virtual environment interpreter. The updated dependencies were verified in a separate clean environment. The original .venv needs its requirements refreshed. Node was 22.14.0.

| Check | Command or method | Result |
| --- | --- | --- |
| Baseline | python -m unittest discover -s tests and npm.cmd --prefix frontend test | PASS 26 and 3 |
| Python install and consistency | python -m pip install -r backend/requirements.txt and python -m pip check | PASS. No broken requirements. This checks consistency only. |
| Syntax and imports | python -m compileall -q backend scripts tests and test startup | PASS |
| API and services | python -m unittest discover -s tests -v | PASS 36. Starlette warns about future TestClient HTTPX support. |
| Client and proxy | npm.cmd --prefix frontend test | PASS 5 |
| Live loopback integration | python -m scripts.check_workflow | PASS real TypeScript client through Express and Uvicorn for ZIP, analysis, generation and audit |
| Clean frontend | npm.cmd ci --include=dev --prefer-offline --no-audit in a temporary frontend copy | PASS 148 packages |
| TypeScript | npm.cmd run lint | PASS tsc --noEmit. No separate ESLint configured. |
| Production assets | npm.cmd run build | PASS 1,676 modules. Main JS 400.81 kB, 116.34 kB gzip. |
| Dependency tree and advisories | npm.cmd --prefix frontend ls --depth=0 and npm.cmd audit in frontend | PASS zero reported vulnerabilities. No equivalent Python advisory scan performed. |
| GitHub | Direct async import_public_repo call with octocat/Hello-World in temporary storage | PASS public metadata and archive |
| Ollama | check_health and query_ollama with a synthetic JSON prompt | PASS installed qwen2.5-coder:1.5b returned valid JSON |
| Docker | check_health using docker info | UNAVAILABLE. Missing CLI and timeout behavior tested separately. |
| Production gating | Parsed render.yaml, supplied synthetic Access settings in an isolated TestClient process | PASS root 200, unauthenticated health, docs and OpenAPI 401 |
| Vercel config | tsx import of vercel.ts with a sample RENDER_API_ORIGIN | PASS matching /api rewrite. Provider build unverified. |
| Chrome | Temporary Playwright Core script against built assets and local API on /index.html with external resources blocked | PASS ZIP through audit at 390, 768 and 1366 px. All five stage widths matched each viewport. |
| Formatting | git diff --check | PASS |

The first new archive test failed because Windows rewrote its backslash fixture. The corrected test uses preserved bytes. Browser harness failures included opening the API root instead of index.html and a text selector matching two elements. Correcting those exposed 36 px of mobile overflow. The final layout passed after the navbar change. Browser automation was temporary. The repeatable API integration check is committed in scripts/check_workflow.py.

### Individual test cases

The backend command above ran every Python case. The frontend command ran the five proxy and client cases.

- PASS test_demo_builds_are_disabled_by_default
- PASS test_actual_docker_builds_remain_blocked_until_isolation_exists
- PASS test_emergency_kill_switch_blocks_at_service_boundary
- PASS test_sentinel_file_toggles_kill_switch_without_restart
- PASS test_route_rejects_build_before_starting_service
- PASS test_route_blocks_actual_build_by_default
- PASS test_worker_boundary_honors_kill_switch_without_checking_docker
- PASS test_static_simulation_remains_available_outside_demo_mode
- PASS test_accepts_rs256_and_normalizes_invited_email
- PASS test_rejects_wrong_audience
- PASS test_rejects_wrong_issuer
- PASS test_rejects_multiple_audiences
- PASS test_rejects_expired_assertion
- PASS test_rejects_invalid_signature
- PASS test_rejects_email_not_in_allowlist
- PASS test_rejects_non_rs256_algorithm
- PASS test_jwks_fetch_is_https_verified_and_does_not_follow_redirects
- PASS test_jwks_failure_is_not_cached_or_accepted
- PASS test_cached_signing_key_avoids_repeated_jwks_fetch
- PASS test_demo_mode_fails_startup_without_access_configuration
- PASS test_production_fails_startup_without_access_configuration
- PASS test_demo_api_rejects_missing_assertion
- PASS test_demo_api_protects_health_route
- PASS test_demo_api_verifies_assertion_before_route_handling
- PASS test_local_api_does_not_require_or_verify_assertion
- PASS test_demo_api_fails_closed_when_jwks_is_unavailable
- PASS test_zip_workflow
- PASS test_archive_entry_limit
- PASS test_invalid_archives_cleanup
- PASS test_upload_limit_and_body_limit
- PASS test_session_owner_and_expiration
- PASS test_local_origin
- PASS test_invalid_repository
- PASS test_static_findings_and_redaction
- PASS test_docker_timeout_and_unavailable
- PASS test_ai_invalid_or_offline
- PASS local proxy omits an absent Cloudflare assertion and forwards the request
- PASS production proxy rejects requests without a Cloudflare assertion
- PASS production proxy forwards the assertion and POST body and preserves the response
- PASS API client reports expired access and oversized requests
- PASS API client rejects an HTML fallback on the API route

## Release sequence

Follow [the provider instructions](deployment.md) in order. Verify both providers use the reviewed files. Configure Cloudflare Access and Render before building Vercel. Test successful login, logout, a rejected user, tenant separation, body limits, timeouts and cold starts through the real hostname. Add edge quotas, review telemetry and retention, audit Python advisories and exercise concurrent imports on the target memory limit. The application is single-process and has no persistent job system. Do not open Docker or Ollama to the network.

## File inventory against 3d2b579

A denotes added files and M denotes edits. This report is also new.

- M .env.example
- M .gitignore
- M README.md
- M backend/.env.example
- M backend/app/ai/error_analyzer.py
- M backend/app/ai/fix_generator.py
- M backend/app/ai/ollama_client.py
- M backend/app/analyzers/node_analyzer.py
- M backend/app/api/routes/analysis.py
- M backend/app/api/routes/build.py
- M backend/app/api/routes/configuration.py
- M backend/app/api/routes/health.py
- M backend/app/api/routes/report.py
- M backend/app/api/routes/repository.py
- M backend/app/api/routes/security.py
- M backend/app/core/config.py
- M backend/app/main.py
- M backend/app/schemas/build.py
- M backend/app/schemas/configuration.py
- M backend/app/schemas/health.py
- M backend/app/services/docker_build_service.py
- M backend/app/services/dockerfile_service.py
- M backend/app/services/github_service.py
- M backend/app/services/project_service.py
- M backend/app/services/report_service.py
- M backend/app/services/security_service.py
- M backend/app/services/verification_service.py
- M backend/requirements.txt
- M docs/architecture.md
- A docs/deployment.md
- M frontend/api-proxy.test.ts
- M frontend/package-lock.json
- M frontend/package.json
- M frontend/src/App.tsx
- M frontend/src/components/AnalysisSection.tsx
- M frontend/src/components/AutoFixSection.tsx
- M frontend/src/components/BuildSection.tsx
- M frontend/src/components/ConfigurationSection.tsx
- M frontend/src/components/EngineStatusModal.tsx
- M frontend/src/components/FinalReportSection.tsx
- M frontend/src/components/GuideModal.tsx
- M frontend/src/components/HeroSection.tsx
- M frontend/src/components/HowItWorksSection.tsx
- M frontend/src/components/LiveTerminal.tsx
- M frontend/src/components/Navbar.tsx
- M frontend/src/components/ProgressTracker.tsx
- M frontend/src/components/SecurityAuditSection.tsx
- M frontend/src/components/VerificationSection.tsx
- M frontend/src/index.css
- M frontend/src/services/api.ts
- M frontend/src/types/index.ts
- A frontend/vercel.ts
- M frontend/vite.config.ts
- A frontend/workflow.test.ts
- A render.yaml
- A scripts/check_workflow.py
- M tests/test_demo_access.py
- A tests/test_workflow.py
