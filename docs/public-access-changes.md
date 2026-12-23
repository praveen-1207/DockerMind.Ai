# Public access change inventory

See [deployment](deployment.md) for Render, Vercel and Cloudflare settings. The dashboard renders immediately. Hosted project data remains scoped to an anonymous browser cookie.

## Local verification

54 Python tests and 11 frontend tests passed. TypeScript, the production build, Chrome dashboard rendering, the workflow proxy check and Render simulation passed. The public GitHub import used octocat/Hello-World. Live Groq advice returned HTTP 200 for a synthetic project. No live deployment was changed or tested.

## File inventory

Existing edits to environment examples and deployment notes were incorporated. Unrelated particle and stylesheet changes are excluded. App.tsx also contains a separate ParticleField integration.

### Updated

- `.env.example`
- `README.md`
- `backend/.env.example`
- `backend/app/api/routes/health.py`
- `backend/app/api/routes/repository.py`
- `backend/app/core/config.py`
- `backend/app/main.py`
- `backend/app/schemas/health.py`
- `backend/app/services/github_service.py`
- `backend/app/services/project_service.py`
- `backend/constraints.txt`
- `backend/requirements.txt`
- `docs/architecture.md`
- `docs/audit.md`
- `docs/deployment.md`
- `docs/groq-migration.md`
- `docs/phase2.md`
- `docs/private-repository-security.md`
- `docs/release-review.md`
- `docs/staging.md`
- `frontend/api-proxy.test.ts`
- `frontend/api-proxy.ts`
- `frontend/server.ts`
- `frontend/src/App.tsx`
- `frontend/src/components/Navbar.tsx`
- `frontend/src/main.tsx`
- `frontend/src/services/api.ts`
- `frontend/src/types/index.ts`
- `frontend/workflow.test.ts`
- `render.yaml`
- `scripts/check_deployment.py`
- `scripts/check_workflow.py`
- `tests/test_phase2.py`
- `tests/test_secure_generation.py`

### Removed

- `backend/app/api/routes/github.py`
- `backend/app/core/access_codes.py`
- `backend/app/core/demo_access.py`
- `backend/app/core/google_login.py`
- `backend/app/core/private_access.py`
- `backend/app/services/github_private.py`
- `frontend/src/components/AccessGate.tsx`
- `frontend/src/components/GoogleButton.tsx`
- `frontend/src/components/PrivateRepository.tsx`
- `scripts/create_access_code.py`
- `tests/test_demo_access.py`
- `tests/test_google_login.py`
- `tests/test_personal_access.py`
- `tests/test_private_github.py`

### Added

- `backend/app/core/limits.py`
- `docs/public-access-changes.md`
- `tests/test_public_access.py`

The three Google sign-in files were untracked additions from the earlier local implementation. Tests for personal codes, signed Access assertions and private GitHub authorization were retired with those features. Public access and isolation checks replace them.
