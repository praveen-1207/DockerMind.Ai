# Private staging release runbook

**Decision: prepare only.** The local gate passed on the working tree based on 06e4add. No live environment has been accepted. Before publishing or changing any provider setting, obtain approval for that specific action. Use dedicated staging resources, disposable inputs, and two invited test accounts. Keep Docker execution disabled.

## 1. Decide what may be exposed

This design protects application data with Cloudflare Access and backend token validation. A Render **web service** has an internet-routable address, including an anonymous liveness response at /. The default Vercel domain may expose the static shell. Neither address should grant anonymous API access. If even a public network endpoint or visible shell is forbidden, **stop before provisioning**. A private network design or additional provider-level protection is required. A static rewrite cannot directly reach a Render private service.

Only proceed with explicit acceptance of that topology. Keep the Vercel project and Render service separate from production. Review existing Git integrations for auto-deploy hooks before any push. Restrict staging previews and direct provider URLs as required. Do not treat obscure URLs as protection.

## 2. Source gate and commit allowlist

At review time local main, origin/main and GitHub HEAD were 06e4add711a358dee302cd23905f6ef23c2c46a3. Phase 2 is already committed. The starting index and working tree were clean. The only intended Phase 3 paths are:

- README.md
- docs/staging.md
- scripts/check_deployment.py

From the repository root use PowerShell. Review the complete new document separately because plain git diff omits untracked files.

~~~powershell
git status --short --branch
git branch --show-current
git rev-parse HEAD
git ls-remote origin HEAD refs/heads/main
git diff --cached --name-status
git diff --check
git diff -- README.md scripts/check_deployment.py
Get-Content -Raw docs/staging.md
git ls-files --others --exclude-standard
~~~

Stop if main differs from the reviewed remote, the index contains unrelated edits or another file appears. Never stage real env files, provider state, exported logs, browser cookies, ZIP fixtures, dependencies or build directories. Only the two example env files are tracked. A pattern scan is limited to recognizable formats and the current snapshot.

**Only after explicit approval for staging and committing**, use these commands. The three changes cover documentation and local verification. The hosted runtime is unchanged.

~~~powershell
git add -- README.md docs/staging.md scripts/check_deployment.py
git diff --cached --check
git diff --cached --name-status
git diff --cached
git commit -m "Document private staging and verify upload, bundle and expiry behavior"
git rev-parse HEAD
~~~

**Only after separate approval to push**, confirm automatic deployment effects first. Stop if the remote has moved. Record the release SHA and verify that both providers use it.

~~~powershell
git ls-remote origin refs/heads/main
git push origin HEAD:refs/heads/main
git ls-remote origin refs/heads/main
git status --short --branch
~~~

## 3. Repeat the local gate

Use a clean Python 3.12 virtual environment and Node 22.x. The commands below assume the approved environment is at .venv. Run npm ci in a fresh checkout if preserving an existing frontend/node_modules is important. The simulator reads render.yaml, uses temporary signing keys and a loopback server, and never contacts Cloudflare. The optional --github check reads a public snapshot. The --fixtures switch writes two synthetic ZIPs to a fresh system temp folder and prints the location. No Git repository content is included in them.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests
npm.cmd --prefix frontend ci --include=dev
npm.cmd --prefix frontend test
npm.cmd run lint
npm.cmd run build
.\.venv\Scripts\python.exe -m scripts.check_workflow
.\.venv\Scripts\python.exe -m scripts.check_deployment --github --fixtures
~~~

Use app.zip for a tiny FastAPI project with a deliberately explicit root user in the original Dockerfile. large.zip contains ten ordinary stored files and is just over 10 MiB. Do not build either fixture.

## 4. Cloudflare Access setup after approval

1. Choose a staging subdomain in a Cloudflare-managed zone, such as stage.example.com. Reserve it for one Access application. Do not publish a DNS record before creating the policy.
2. Open **Zero Trust → Settings** and note the existing team domain. Use only the hostname ending in .cloudflareaccess.com. Do not rename the team. [Team domain guide](https://developers.cloudflare.com/cloudflare-one/faq/getting-started-faq/)
3. Configure an approved identity provider or one-time PIN login for the invited email addresses. In **Zero Trust → Access controls → Applications**, choose **Add an application → Self-hosted**. Give it a staging name and a short session duration. Add the exact public hostname. Leave path empty to cover the entire site, including /api/*. Check for more-specific conflicting policies.
4. Attach an **Allow** policy with **Include → Emails** and individual tester addresses. Require MFA through the identity provider if available. Avoid Everyone, domain-wide grants, Bypass rules and service-token-only identities. The API expects email. Save and check effective policy evaluation for both invited identities and an excluded account. [Self-hosted applications](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/)
5. Open the saved application and its **Additional settings**. Copy the **Application Audience (AUD) Tag** directly into Render. It is distinct from the application ID and any API token. Set the same individual email addresses on Render. Keep personal values in provider settings.
6. After adding the custom domain on Vercel, follow its exact verification and DNS instructions. Enable proxying for the protected hostname, require Full (strict) TLS and confirm certificate issuance and renewal. Bypass caching for /api/*, preserve the request path and assertion header, and keep login pages and API errors out of caches. Do not switch the protected hostname to DNS-only as a troubleshooting shortcut. Vercel warns that upstream proxies can obscure client IPs and affect platform protections. [Reverse proxy guidance](https://vercel.com/docs/security/reverse-proxy)
7. Verify through the protected browser session. Cloudflare adds Cf-Access-Jwt-Assertion on the origin hop. Browser developer tools need not show that header. FastAPI verifies the RS256 signature against the team certificate endpoint, issuer, expiry, exact single audience and normalized allowlisted email. Correlate Access events with successful API responses and the two-identity test below. Do not copy cookies or tokens into chat, logs, command history or web decoders. [JWT and audience instructions](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/)

## 5. Provider configuration after approval

### Render backend

Choose **New → Blueprint**, connect the reviewed repository and branch, select root render.yaml and review the proposed resources before applying. Leave the root directory at repository root. Confirm there is only one Python web service, one instance and one worker. Check the actual instance type and pricing. Keep auto-deploy off until a release owner authorizes it. [Blueprint reference](https://render.com/docs/blueprint-spec)

| Setting | Required value |
| --- | --- |
| Plan | Free staging, subject to availability |
| Runtime | Python 3.12.12 in the Blueprint. Local testing used 3.12.10. Confirm the build log. |
| Health check | / on the Render origin. This is liveness only. |
| Build | python -m pip install -r backend/requirements.txt |
| Start | python -m uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT --workers 1 --limit-concurrency 16 --timeout-keep-alive 5 --no-access-log |

### Environment checklist

| Location | Variable | Value or source |
| --- | --- | --- |
| Render Blueprint | PYTHON_VERSION | 3.12.12 |
| Render Blueprint | DEMO_MODE | true, mandatory authentication and hosted restrictions |
| Render Blueprint | DEMO_BUILDS_ENABLED | false. Never enable it. |
| Render dashboard | CLOUDFLARE_ACCESS_TEAM_DOMAIN | Team hostname from Zero Trust Settings |
| Render dashboard | CLOUDFLARE_ACCESS_AUD | Exact staging application audience |
| Render dashboard | DEMO_ALLOWED_EMAILS | Comma-separated exact invited addresses |
| Render platform | RENDER, PORT | Provider supplied. Do not override. |
| Vercel build | RENDER_API_ORIGIN | Assigned HTTPS Render origin, such as https://dockmind-api-xxxx.onrender.com, without /api |
| Render AI | AI_PROVIDER=groq, GROQ_MODEL=openai/gpt-oss-120b, GROQ_API_KEY as a backend secret |
| Leave unset on hosts | DOCKMIND_WORKSPACE_DIR, DEMO_BUILD_KILL_SWITCH_FILE | No laptop connections or shared directories needed |

The three manual Render fields use sync: false. Check their presence again when updating an existing service. Keep Access configuration off Vercel. Never use VITE_ for credentials. The Render origin is routing configuration and cannot serve as a secret. The backend itself enforces Access. Hosted CORS does not grant browser origins. All browser API calls must use same-origin /api paths.

### Vercel frontend

1. Import the reviewed revision in a separate staging project. Configure root **frontend**, preset **Vite**, Node **22.x**, install **npm ci --include=dev**, build **npm run lint && npm run build** and output **dist**. Do not start Express on Vercel.
2. Set RENDER_API_ORIGIN before building in each intended environment. The project’s production environment may serve a staging hostname. Avoid pointing unrelated previews at staging data. Rebuild after origin changes.
3. Confirm [vercel.ts](../frontend/vercel.ts) is used. /api/:path* rewrites to the configured origin with the same /api/:path* suffix. Responses should be private, no-store. Verify assertion forwarding on the live host. [Programmatic config](https://vercel.com/docs/project-configuration/vercel-ts) and [rewrites](https://vercel.com/docs/routing/rewrites)
4. The application uses one URL and React state. No catch-all SPA fallback is configured or needed for /. Reload resets the workflow. Arbitrary deep links are unsupported. Do not add a fallback that converts API errors to HTML 200 pages.
5. Add the custom staging hostname under project **Settings → Domains** and finish the Cloudflare setup above. Verify the static shell's exposure on default Vercel URLs and use provider protection if the shell itself must be private. If the proxy cannot preserve authentication, stop the rollout.

## 6. Live acceptance checklist

**All live checks are pending.** Test only the explicitly authorized staging hosts. Use two isolated browser profiles A and B with separate invited email identities, plus a signed-out window. Use synthetic projects only. Record release SHA, timestamp, profile alias, status, expected content, result and latency. Do not retain raw HAR files, credentials, project contents, session IDs or authentication headers.

For the direct checks use PowerShell without browser cookies. Replace the example host locally. curl does not follow redirects here.

~~~powershell
$api = 'https://YOUR-SERVICE.onrender.com'
curl.exe -sS -i "$api/"
curl.exe -sS -i "$api/api/health"
~~~

| # | Action | Pass condition |
| --- | --- | --- |
| 1 | Visit staging / while signed out, then sign in as A and reload | Login challenge or denial first. After login the app renders, CSS and JS load, and no access error appears. |
| 2 | Check direct Render /api/health and anonymous default Vercel /api/health | Render returns 401 JSON. Vercel denies access or requires provider login. Neither returns protected data. |
| 3 | Open /api/health through the authenticated custom hostname | 200 JSON with static_check_available=false, docker_running=false and ai_provider=groq. HTML or a login redirect fails. |
| 4 | Correlate login with Access logs. Test an excluded email and sign out | Only the invited identity reaches protected data. A fresh signed-out request is challenged. Verify ownership again in test 12. |
| 5 | Check direct Render / and the Render dashboard health state | 200 JSON with status online and expected Python series. Provider health also passes. |
| 6 | Upload app.zip and continue to analysis | Upload returns a new session. Analysis identifies Python and shows main.py and requirements.txt. |
| 7 | Import https://github.com/octocat/Hello-World and continue to analysis | Verify response valid=true, correct owner and project, and a second successful analysis. An HTTP 200 with valid=false fails. |
| 8 | On the ZIP analysis screen choose Audit original Dockerfile before generation | DOCK-005 flags the explicit root user. Static findings are independent of AI. |
| 9 | Return to analysis and generate configuration | Generated Dockerfile contains FROM, Python instructions and an explicit non-root user with default settings. No image runs. |
| 10 | Keep Compose enabled and download the configuration ZIP | Open it without running anything. Check Dockerfile, .dockerignore and docker-compose.yml. Confirm a services mapping and the expected port and build context. |
| 11 | Run the generated configuration audit and download findings | static-audit.json parses as JSON. The score and issues agree with the displayed results. Verify the original root finding is gone. |
| 12 | Open A's /api/report/{session_id}/download-zip with A, then with B in the separate profile | A receives a ZIP. B receives 404 and no data. Use the disposable session ID from the upload response only within the local test browser. B must first pass its own health check. |
| 13 | Leave a disposable session untouched for over 60 minutes and request its bundle | Expect 404. Keep the service awake using unrelated liveness checks to distinguish expiry from restart. After the next cleanup cycle check storage recovery on the provider if observable. A 404 alone cannot prove disk deletion. |
| 14 | Upload large.zip once through the authenticated UI | Expect 413 and no usable session. Distinguish an upstream size rejection from backend enforcement. Then verify a small valid upload still works. |
| 15 | Stop monitors and traffic long enough for confirmed free-tier idle shutdown. Request / and then protected health, followed by a fresh ZIP workflow | Record cold-start latency and retries. Confirm the workflow recovers, authentication stays enforced and stale sessions are handled. |

Additional release gates:

- For authenticated requests check Content-Type and private, no-store on successful API responses. Check that API errors contain no local paths, tracebacks, raw tokens or upstream command output.
- Verify build controls are hidden and static_check_available is false. The simulator checks both build gates without executing Docker. Never send an actual build workload.
- Confirm invalid repository formats are rejected using an ordinary malformed URL. Keep private-network redirect and archive abuse cases in offline fixtures. Do not conduct live attack or exhaustion tests.
- Verify the staging edge rate policy and provider limits through configuration and legitimate request logs. Concurrency caps are not per-user rate limits. Cloudflare rules on the custom domain do not cover direct Render traffic. Before expanding access, arrange direct-origin protections and separately authorize any bounded load test.
- Hosted limits are 10 MiB raw ZIP and expanded content, 1 MiB per file, 500 entries, one import at a time, four active workspaces and two API work slots. Expect 429 when busy and 503 when full. Budget the four slots across testers. The reaper checks every five minutes and before imports. Render free storage is ephemeral. [Free service limits](https://render.com/docs/free)
- The public GitHub import only uses fixed HTTPS destinations without redirects. Offline tests cover invalid URLs and mock redirects. Live outbound network restrictions and DNS behavior need provider review.

## 7. Rollback and acceptance

Stop acceptance on any identity, ownership, caching, execution or data-leak failure. After incident-response approval, deny staging access and suspend the affected origin if necessary. Cloudflare changes alone cannot contain direct Render traffic. Preserve redacted evidence. Avoid logging session identifiers.

For a first release with no known-good pair, keep staging disabled until corrected. Otherwise restore the last approved Render revision and its matching environment, then the matching Vercel deployment and Render origin. Rebuild if the origin changed. Verify /, anonymous rejection, signed health, ownership and a fresh small workflow before reopening. Do not roll back to a release without mandatory Access. Expect loss of temporary sessions. Avoid Git resets and force pushes.

Only accept private staging when the release owner has recorded passing results and approved the remaining exposure. This checklist grants no public production approval.
