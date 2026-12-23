# Deploy a private DockMind demo

Read the [Phase 2 release checklist](phase2.md) first. All hosted steps require authorization.

The hosted demo supports repository verification, ZIP uploads, analysis, Dockerfile generation and static security checks. Both simulated and real builds are disabled in demo mode. Build logs, AI repair and reports that depend on a build are unavailable. The service does not provision Docker. Use trusted projects only.

## Setup

1. After approval, select the same reviewed revision on both hosts. Do not assume the remote branch includes uncommitted files. Choose a custom frontend hostname you control in Cloudflare. Create a Cloudflare Access self-hosted application covering the entire hostname, including /api/*, and allow only your testers. Record the application audience (AUD) and team domain.
2. In Render create a Blueprint from the repository root using [render.yaml](../render.yaml). Supply the three values below at creation. Leave the working directory at the repository root so Python can import backend.app. Check that the assigned HTTPS URL returns JSON with status online at /.
3. Import the same branch into Vercel with **Root Directory** set to **frontend**. Use Vite and Node 22.x. Set RENDER_API_ORIGIN to the exact Render origin, for example `https://dockmind-api-xxxx.onrender.com`, with no /api suffix. Set it for each deployment environment you use. Redeploy after changing it. [vercel.ts](../frontend/vercel.ts) routes /api/* to Render. The local Express server is unused.
4. Add the chosen hostname to Vercel, complete domain verification and enable Cloudflare proxying with strict TLS. Sign in through the protected hostname. Direct vercel.app visits can show the static UI but lack the Access assertion required by the API.

| Render variable | Value |
| --- | --- |
| CLOUDFLARE_ACCESS_TEAM_DOMAIN | Team hostname such as team.cloudflareaccess.com without a scheme |
| CLOUDFLARE_ACCESS_AUD | Application audience tag from Access |
| DEMO_ALLOWED_EMAILS | Comma-separated email addresses matching the Access policy |

## Verify after deployment

- Request /api/health directly on Render without credentials. Expect 401. Use / for the Render health check.
- Open /api/health on the protected frontend after signing in. Expect 200 and JSON. If it returns 401, check Access coverage, assertion forwarding, audience and email settings. Keep DEMO_MODE enabled.
- Upload a small test ZIP, run analysis, generate a Dockerfile and run the security check. Confirm that a build is blocked.
- Keep one worker and one instance. Sessions and project files are temporary. A restart, redeploy or idle shutdown can require uploading again. If the API times out on first use, wait for Render to wake up and retry.

For rollback, restore the previous working deployment on each host and repeat the checks above.

## Platform commands

Review branch auto-deploy settings first. Use the complete tested revision. Render supplies PORT. The Blueprint selects Python 3.12.12, DEMO_MODE=true and DEMO_BUILDS_ENABLED=false. Set AI_PROVIDER=groq and GROQ_MODEL=openai/gpt-oss-120b. Supply GROQ_API_KEY as a Render-only secret. Supply the three Access fields listed above.

Run these commands as the Render build and start commands from the repository root.

~~~sh
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 16 --timeout-keep-alive 5 --no-access-log
~~~

After checking https://YOUR-SERVICE.onrender.com/ set RENDER_API_ORIGIN in Vercel before building. Vercel runs these commands in frontend and serves dist.

~~~sh
npm ci --include=dev
npm run lint && npm run build
~~~

Verify /api/health on the protected hostname. Test two invited users, logout, an excluded identity, a small ZIP and one near the platform limit. Host limits may be lower than the application limits. Confirm assertion forwarding without logging tokens.

Monitor HTTP failures, cold starts and workspace capacity. Uvicorn access logging is disabled to avoid recording session IDs. Review upstream log retention and configure edge rate and request-size limits before broadening access. The hosted UI offers JSON findings and configuration downloads while hiding local checks.
