# Groq migration and release check

23 December 2026

**PARTIALLY WORKING for production readiness.** Local migration passed. Restricted staging can proceed after credential rotation. Hosted routing, authorization and availability still require verification.

## Architecture

Groq is the only AI provider. The React tips button calls POST /api/project/advice. FastAPI checks session ownership and excludes private snapshots. A fixed prompt containing only an allowlisted language category goes to the selected provider. These are generic suggestions, never confirmed findings. No repository files, user instructions, Dockerfiles or build logs go to Groq.

Groq uses the OpenAI-compatible chat completions endpoint over HTTPS with server-side bearer authentication, strict JSON schema, a 768-token tips budget, a 30-second overall deadline and one concurrent request per worker. The backend rejects missing fields, malformed or truncated replies and credential-like output. No automatic retries or provider switching. A 429 pauses calls for the numeric Retry-After delay or 60 seconds. This process-local guard is not an account spending cap. Quotas and costs depend on your account.

Configuration generation, validation, scanning, ZIP export and reports remain deterministic. AI-generated files are tested separately in a synthetic smoke check and never written into workspaces. Build diagnostics use static rules. Hosted build execution and repair remain disabled.

## Setup and troubleshooting

For npm run dev, use the ignored backend/.env file. Shell variables override the file. Direct Python commands require process variables. Restart after changes. Use AI_PROVIDER=static to disable AI requests.

The Groq model was confirmed through the authenticated catalog and live inference. Alternative models must support strict JSON schema. Consult [Groq models](https://console.groq.com/docs/models) and [structured outputs](https://console.groq.com/docs/structured-outputs).

| Render backend variable | Value |
|---|---|
| AI_PROVIDER | groq |
| GROQ_MODEL | openai/gpt-oss-120b |
| GROQ_API_KEY | New private Groq secret |
| PYTHON_VERSION | 3.12.12 |
| DEMO_MODE | true |
| DEMO_BUILDS_ENABLED | false |
| CLOUDFLARE_ACCESS_TEAM_DOMAIN | Existing Access team domain |
| CLOUDFLARE_ACCESS_AUD | Existing Access audience |
| DEMO_ALLOWED_EMAILS | Approved email list |

1. Rotate the key shared in chat. Update the local file and Render secret. Keep the provider key out of Vercel and Git.
2. Use render.yaml with its existing one-worker Uvicorn startup and root health probe. Render supplies PORT. Set Vercel RENDER_API_ORIGIN to the HTTPS Render service origin. The frontend rewrites /api requests to Render. Hosted CORS uses same-origin proxying and Access authentication.
3. Deploy to restricted staging. Check that unauthorized requests fail. Through the authenticated hostname check /api/health for ai_provider=groq and empty ai_error. Health indicates configuration only.
4. From another device with the laptop off, upload a synthetic ZIP, request tips, preview both files, download and scan. Check cold start and quota behavior. Confirm private imports and Docker execution remain disabled.

Missing keys leave static features available. For provider 401 or 403 check the backend secret and permissions. For quota errors wait for reset. For timeout or rejected output retry manually later. Check the configured model against the catalog if errors persist.

## Verification

| Check | Status | Evidence |
|---|---|---|
| Real Groq authentication and generation | PASS | Models endpoint 200. Real structured advice returned 200 and appeared in Edge. |
| Frontend workflow | PASS | Dashboard at 390, 768 and 1366 px, synthetic upload, analysis, advice, generation, Compose preview, ZIP download and security audit. Separate Express proxy workflow passed. |
| Application Dockerfile and Compose | PASS | Eight synthetic ZIP cases through FastAPI for Python, FastAPI, Flask, Node, React, Vite, TypeScript and single-service Express with React. Checked startup, non-root directive, port, build steps where applicable, YAML service mapping and audit response. Fixed missing Node compilation and Express with Vite detection. |
| Independent Groq file generation | PARTIALLY WORKING | All eight produced at least one accepted pair. Initial Python output failed template checks. A diagnostic sample used an incorrect command. Tightened expected commands. Seven then passed together. TypeScript failed validation once and passed on a separate request. No reliability guarantee. |
| Dockerfile analysis and security | PASS | Existing static rules, redaction, workspace controls, archive restrictions and report tests passed. No runtime vulnerability or CIS compliance guarantee. |
| Public GitHub | PASS | Real octocat/Hello-World import returned 200 and valid=true. |
| Provider failures and offline behavior | PASS | Mocked missing and rejected credentials, 429 cooldown, timeout, network error, empty, malformed and truncated responses. |
| Automated regression | PASS | 70 backend tests, 7 frontend tests, type check, Vite build, proxy integration and whitespace check. No exact provider-key matches in checked Git-visible files or frontend build. |
| Live hosting and Docker runtime | NOT TESTED | No deployments, paid fallbacks, untrusted execution or builds. |
| Multi-container databases, networks, volumes and health checks | NOT TESTED | Existing generator supports a single service. No general Compose CLI validation, complete Dockerfile syntax proof or support for arbitrary monorepos. |

Run python -m unittest discover -s tests, npm --prefix frontend test, npm --prefix frontend run lint, npm --prefix frontend run build and python scripts/check_workflow.py. The optional python -m scripts.check_groq uses live quota for eight synthetic requests. It never executes generated output.

## Files changed for this migration

- backend/.env (ignored), backend/.env.example, render.yaml and frontend/server.ts configure provider selection and backend secrets.
- backend/app/core/config.py, backend/app/ai/provider.py and backend/app/ai/error_analyzer.py handle selection, Groq and local-only log diagnosis.
- backend/app/api/routes/analysis.py, backend/app/api/routes/health.py and backend/app/schemas/health.py handle advice and diagnostics.
- backend/app/services/confidentiality.py recognizes Groq credential patterns.
- backend/app/analyzers/framework_detector.py, backend/app/schemas/analysis.py, backend/app/services/analysis_service.py and backend/app/services/dockerfile_service.py preserve Node build requirements.
- frontend/src/App.tsx, frontend/src/types/index.ts and frontend/src/components/AnalysisSection.tsx, EngineStatusModal.tsx, GuideModal.tsx, HowItWorksSection.tsx and Navbar.tsx reflect the selected provider.
- tests/test_groq.py, tests/test_phase2.py and tests/test_workflow.py cover provider behavior and regression cases. scripts/check_groq.py adds opt-in live verification. scripts/check_workflow.py excludes keys from the frontend test subprocess.
- README.md, docs/deployment.md, docs/staging.md, docs/release-review.md and docs/groq-migration.md document setup, historical findings and current evidence.
