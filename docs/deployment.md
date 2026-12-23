# Public DockerMind.AI deployment

The dashboard opens immediately. Anyone can use the hosted API, including through the direct Render origin. No user credentials, email list, Google OAuth client or Cloudflare JWT settings are required. Only import public repositories and sanitized ZIP files. Do not submit secrets.

## Render backend

Use the repository root and render.yaml. Use one instance and one worker because workspaces, quotas and concurrency controls are local to the process. Render provides PORT and RENDER. Use / for liveness and /api/health for application status.

| Setting | Render value |
| --- | --- |
| PYTHON_VERSION | 3.12.12 as pinned in the Blueprint |
| DEMO_MODE | true, required on Render |
| DEMO_BUILDS_ENABLED | false, hosted startup rejects true |
| AI_PROVIDER | groq by default, or static for offline analysis |
| GROQ_MODEL | openai/gpt-oss-120b by default |
| GROQ_API_KEY | Render secret required only for live AI recommendations |

Remove obsolete DOCKMIND_ACCESS_HASHES, DOCKMIND_GOOGLE_CLIENT_ID, DOCKMIND_GOOGLE_EMAILS, CLOUDFLARE_ACCESS_ENABLED, CLOUDFLARE_ACCESS_TEAM_DOMAIN, CLOUDFLARE_ACCESS_AUD, DEMO_ALLOWED_EMAILS and DOCKMIND_GITHUB_APP_FILE settings and any private GitHub secret mounts. The public app ignores them. Use fresh private temporary storage for the service. Never mount a Docker socket. No build or project code runs on the hosted service.

~~~sh
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 16 --timeout-keep-alive 5 --no-access-log
~~~

## Vercel frontend

Use frontend as root, Vite, Node 22, npm ci --include=dev, npm run lint && npm run build, and output directory dist. The explicit rewrite in frontend/vercel.json targets https://dockermind-ai.onrender.com/api/:path*. No Vercel environment variable is needed. Preview deployments share this backend unless you change the destination in the preview revision. Keep GROQ_API_KEY out of Vercel, VITE_ settings, source files and logs. Publish matching frontend and backend revisions together after approval.

Keep /api on the frontend origin over HTTPS. The first import issues a random Secure, HttpOnly, SameSite=Strict session cookie scoped to that host. The proxy must pass Set-Cookie and Cookie and must not cache API responses. Visitors need no account. An API client should keep a cookie jar for requests after import. Clearing cookies loses access to existing projects. Workspaces expire after one idle hour and may disappear on a restart. Do not log cookie values or project identifiers.

## External Cloudflare protection

Application code cannot change an upstream Access policy. No Cloudflare account or policy is needed for the default Vercel and Render URLs. If a custom hostname is protected, follow the [Cloudflare application guide](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) and [policy actions](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/).

1. In the Cloudflare dashboard open Zero Trust > Access controls > Applications. Inspect the hostname, wildcard applications and any separate /api paths for DockerMind.
2. For an application dedicated to DockerMind, edit its policies. Add a policy with action Bypass and Include selector Everyone, place it first, and save the policy and application. Repeat for any more specific protected API application. For a shared wildcard, scope a separate application to the exact DockerMind hostname first. Never bypass unrelated sites.
3. If using Cloudflare Tunnel with Protect with Access enabled, edit the DockerMind published application route in the tunnel settings, disable Protect with Access for that route and save. Keep TLS and traffic filtering enabled.
4. In a private browser with no previous cookies, open the public hostname and /api/health. Expect the dashboard and HTTP 200 JSON without an identity redirect. If the provider displays its own login, check Vercel Deployment Protection for the production domain as well.

## Public limits

Hosted archives are limited to 10 MiB compressed and expanded, 1 MiB per file and 500 entries. An additional MiB is reserved for multipart overhead. Extraction rejects unsafe paths, links, duplicate names, encrypted entries and nested archives. GitHub imports use fixed HTTPS API and codeload hosts without credentials or redirects. Private GitHub endpoints are absent. The service allows 24 hosted workspaces, one concurrent import and two active API handlers. Groq receives only a fixed prompt with a language category.

| Rolling one-minute category | Per peer | Across this worker |
| --- | ---: | ---: |
| General API | 90 | 300 |
| ZIP and GitHub imports combined | 6 | 20 |
| AI advice | 3 | 10 |

All categories together are capped at 300 per minute. Advice has a further cap of 60 attempts per hour and one concurrent provider call. Limits return HTTP 429. The liveness probe is exempt. Proxy peers may share a quota. Never trust arbitrary forwarded IP headers. Restarts reset counters. Use provider budgets and upstream throttling for sustained traffic, including direct Render traffic. See [release checks](staging.md).

## Local development

Run npm run dev on loopback. Only selected backend/.env settings are forwarded. Direct Uvicorn uses process variables. Keep the development server private.
