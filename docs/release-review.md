> Historical record. The public app has removed the previous login and private GitHub integration. Follow [current deployment instructions](deployment.md) for configuration and [release checks](staging.md) for verification.

# DockerMind release review | 23 December 2026

Historical pre-migration review. See the [Groq migration](groq-migration.md) for current provider results.

## Decision

**Not ready for production AI.** A local release build and API passed the static workflow. The previous provider declined generation with HTTP 402 and requested credits. No hosted environment was changed or tested. Do not advertise working cloud inference until a successful hosted request has been verified.

## Evidence by workflow

| Area | Result | Scope |
|---|---|---|
| Startup and dashboard | Working locally | Uvicorn and built frontend in Edge. No horizontal dashboard overflow at 390, 768 or 1366 px. |
| Public GitHub | Working locally | Real API import of octocat/Hello-World returned a valid snapshot. |
| ZIP and workspaces | Working locally | Browser upload through analysis. Tests cover invalid archives, entry and body limits, ownership, cleanup and expiry. |
| Stack detection and Dockerfile generation | Working locally | Synthetic Python client-to-API workflow plus offline generation tests. |
| Dockerfile analysis and security | Working locally | Static findings and redaction tests. No image execution. |
| Compose | Partial | Generation and YAML service assertions passed. No Compose CLI or runtime validation. |
| Reports | Partial | Simulated check, Markdown and ZIP tested. No independent CIS compliance assessment. |
| AI tips | Blocked | Successful rendering data tested at API level with mocks. Real Edge flow showed the credits message. No successful real inference. |
| Invalid input and provider failures | Working in tested cases | Invalid metadata, oversized input, provider 401, 402, 429, malformed JSON and timeout covered. |
| Private import | Synthetic only | No real private data. Advice denied for private snapshots. |

## Provider and deployment

The former cloud provider returned HTTP 402. This historical result predates the switch to Groq.

Render uses one Uvicorn worker, concurrency limit 16, root liveness and disabled builds. Vercel builds frontend and rewrites /api through frontend/vercel.json. Verify live Cloudflare Access, CORS, routing, environment values, cold starts and memory under load before launch. The protected health route can wait on the provider. Inference is serialized per process with a 60-second timeout.

## Security and limitations

- Critical exposure risk addressed locally. Removed the real key from the tracked example. No match in that file's checked Git history, frontend source or checked dist trees. No guarantee about other copies, synced files or previous external exposure. Rotate if shared.
- High privacy risk addressed. Cloud tips use a fixed language allowlist. Raw Dockerfiles and logs stay out of inference. Build diagnosis uses static guidance in cloud mode.
- Medium unresolved. Concurrency limits do not enforce a per-user usage budget. Configure request limits before broad access. Hosted identity enforcement remains unverified.
- Low unresolved. Model discovery can succeed without usable credits. Check a real generation after each provider change.
- Reviewed local origin checks, Access middleware, workspace ownership and input controls. Offline tests include GitHub validation, archive rejection, build gates and sensitive output handling. No database migration or SQL path introduced. No comprehensive penetration test, production log review, sustained load test, full keyboard or screen reader pass, or exhaustive navigation check. A temporary browser harness emitted a Windows socket shutdown warning after completing its assertions.

## Tests

64 backend tests and 7 frontend tests passed. TypeScript, Vite build, git diff whitespace check and the Express-to-FastAPI workflow passed. Frontend npm production audit and backend pip-audit reported no known vulnerabilities. Docker execution remained disabled.

## Files changed in this review

- backend/.env.example and ignored backend/.env separate the template from the local secret.
- backend/app/core/config.py configures server-side inference.
- backend/app/api/routes/health.py checks hosted model discovery. backend/app/api/routes/analysis.py adds optional language-specific tips.
- frontend/server.ts fixes Windows Python resolution and passes local backend settings to Python. frontend/src/services/api.ts requests tips. frontend/src/components/AnalysisSection.tsx displays results and failures.
- frontend/src/App.tsx and frontend/src/components/{EngineStatusModal,GuideModal,HowItWorksSection,Navbar}.tsx remove misleading local-only status and instructions.
- render.yaml declares backend settings. README.md documents activation. scripts/check_workflow.py fixes imports and excludes the secret from its client subprocess. tests/test_workflow.py covers cloud boundaries and failure handling. docs/release-review.md records this review.

## Release steps

Use the [current Groq deployment steps](groq-migration.md).
