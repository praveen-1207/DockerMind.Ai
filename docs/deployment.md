# Restricted DockerMind deployment

The default Render Blueprint uses individual access codes. No Cloudflare setup, custom domain or email list is required. The code protects the API. The sign-in page, compiled frontend and minimal GET / liveness response are public. Use only synthetic or public projects on shared staging.

## 1. Issue access

On a trusted workstation in the project root, run the following once for each invited person.

~~~powershell
python -m scripts.create_access_code
~~~

The helper creates a random 256-bit personal code in a new text file in your home directory. It prints the path and SHA-256 fingerprint. Protect the file, move the code into a password manager and remove the plaintext copy when you have stored it safely. Give the code only to its intended user using a secure channel. Never commit it, send it in chat, or use your Groq key to log in. Only the fingerprint belongs in Render.

Use one code per person. Each fingerprint names a separate workspace owner. Anyone holding a code can act as that owner. Keep an offline record of who received each fingerprint. Add up to 100 fingerprints separated by commas. Removing a fingerprint and restarting all backend instances revokes that credential. Rotation creates a new workspace identity. Sign-out only clears this browser tab. Codes have no automatic expiration or MFA.

## 2. Render backend

Use the repository root, render.yaml, Python 3.12 and a single worker. Keep credentials out of build arguments and logs.

| Setting | Value |
| --- | --- |
| PYTHON_VERSION | 3.12.12 |
| DEMO_MODE | true |
| DEMO_BUILDS_ENABLED | false |
| CLOUDFLARE_ACCESS_ENABLED | false |
| DOCKMIND_ACCESS_HASHES | Private backend setting with one or more fingerprints |
| AI_PROVIDER | groq |
| GROQ_MODEL | openai/gpt-oss-120b |
| GROQ_API_KEY | Backend secret for AI tips |

Render provides PORT and RENDER. Leave DOCKMIND_GITHUB_APP_FILE and the three legacy Access variables unset. Missing access fingerprints lock hosted endpoints with 503. An invalid fingerprint list fails startup. Missing Groq credentials disable AI tips while authenticated static features continue working. The backend never runs Docker images.

~~~sh
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 16 --timeout-keep-alive 5 --no-access-log
~~~

Use / as the public health check. Authenticated /api/health returns application diagnostics. The public probe only confirms the process responds. An unconfigured server can pass that probe.

## 3. Vercel frontend

Use frontend as root, Vite, Node 22, npm ci --include=dev, npm run lint && npm run build, and output directory dist. Set RENDER_API_ORIGIN to the assigned HTTPS Render origin without a path. Do not put API keys, user codes or fingerprints in Vercel or VITE_ variables.

The browser uses same-origin /api routes. Confirm the Vercel rewrite preserves Authorization and WWW-Authenticate. The app keeps a personal code in memory for the current tab. HTTP clients send a single Authorization header with the Bearer scheme. Never put a code in a query parameter. Use HTTPS throughout and redact Authorization from telemetry. Refreshing signs out. A credential grants no private GitHub access.

## 4. Verify the release

Follow the [staging checks](staging.md). Confirm anonymous and invalid requests fail on both the Vercel route and direct Render origin. Test two users, revocation, ZIP import, public GitHub, configuration, downloads and Groq. Apply upstream request limits and usage budgets. In-process concurrency limits alone cannot stop abuse. Verify the new backend, sign-in UI and configuration are included in the same revision before deploying.

## Deployment modes

- Local development without auth settings is for a trusted loopback host only. Never tunnel or expose that process. npm run dev forwards selected backend/.env settings to the Python process. Direct Uvicorn uses process variables.
- DEMO_MODE=true or NODE_ENV=production enables hosted restrictions. Configuring personal fingerprints also selects these restrictions. A Render host rejects DEMO_MODE=false. Never turn authentication off by changing the deployment type.
- Existing dedicated Access installations can explicitly set CLOUDFLARE_ACCESS_ENABLED=true and supply CLOUDFLARE_ACCESS_TEAM_DOMAIN, CLOUDFLARE_ACCESS_AUD and DEMO_ALLOWED_EMAILS. This mode verifies signed assertions and the email allowlist. It rejects incomplete configuration and never falls back to personal codes. The [private GitHub integration](private-repository-security.md) still requires this mode, a dedicated host and separate GitHub grants. It remains disabled on Render.
