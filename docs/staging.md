# Restricted staging release runbook

## Access and scope

Follow [deployment setup](deployment.md). The default Render deployment needs no Cloudflare account or domain. The sign-in page and static frontend assets may be visible to anyone. Protected project APIs require an individual code. Use public or synthetic data only. Keep private imports and builds disabled. Do not expose local development servers through a tunnel or public reverse proxy.

## Before deploying

Review git status, untracked files, ignored secrets and the complete release diff. Both hosts need the same revision, including the new authentication modules and sign-in component. Check automated deployment hooks before pushing. Run the following in the repository root with the backend virtual environment active.

~~~powershell
python -m unittest discover -s tests
npm --prefix frontend test
npm --prefix frontend run lint
npm --prefix frontend run build
python scripts/check_workflow.py
python -m scripts.check_deployment --github --fixtures
~~~

The deployment simulation uses disposable codes, temporary workspaces and no Cloudflare credentials. The GitHub switch contacts the public sample repository. It never executes uploaded code.

## Live acceptance

Use two separate test codes and two clean browser profiles. Verify HTTPS, request limits, authorization forwarding and log redaction on the deployed hosts. Never paste raw credentials into issue reports. Sign in through the app and inspect response status codes without exporting browser traces.

For the direct checks use PowerShell without browser cookies. Replace the example host locally. curl does not follow redirects here.

~~~powershell
$api = 'https://YOUR-SERVICE.onrender.com'
curl.exe -sS -i "$api/"
curl.exe -sS -i "$api/api/health"
~~~

| # | Action | Pass condition |
| --- | --- | --- |
| 1 | Visit the frontend and try an invalid code | Show the sign-in form and reject the invalid code. |
| 2 | Call /api/health anonymously on both hosts | Expect 401 with a Bearer challenge when configured. A locked API returns 503. |
| 3 | Sign in through the UI and check the health response | Expect 200, static_check_available=false, docker_running=false and ai_provider=groq. |
| 4 | Sign out or reload | The form reappears. The code must never be included in URLs or browser storage. |
| 5 | Request the Render root without credentials | Expect 200 and status online. |
| 6 | Upload app.zip and continue to analysis | Upload returns a new session. Analysis identifies Python and shows main.py and requirements.txt. |
| 7 | Import https://github.com/octocat/Hello-World and continue to analysis | Verify response valid=true, correct owner and project, and a second successful analysis. An HTTP 200 with valid=false fails. |
| 8 | On the ZIP analysis screen choose Audit original Dockerfile before generation | DOCK-005 flags the explicit root user. Static findings are independent of AI. |
| 9 | Return to analysis and generate configuration | Generated Dockerfile contains FROM, Python instructions and an explicit non-root user with default settings. No image runs. |
| 10 | Keep Compose enabled and download the configuration ZIP | Open it without running anything. Check Dockerfile, .dockerignore and docker-compose.yml. Confirm a services mapping and the expected port and build context. |
| 11 | Run the generated configuration audit and download findings | static-audit.json parses as JSON. The score and issues agree with the displayed results. Verify the original root finding is gone. |
| 12 | Check A's /api/report/{session_id}/download-zip with authorized API clients A and B | A receives a ZIP. B receives 404 and no data. Use the disposable session ID from the upload response only within the local test browser. B must first pass its own health check. |
| 13 | Leave a disposable session untouched for over 60 minutes and request its bundle | Expect 404. Keep the service awake using unrelated liveness checks to distinguish expiry from restart. After the next cleanup cycle check storage recovery on the provider if observable. A 404 alone cannot prove disk deletion. |
| 14 | Upload large.zip once through the authenticated UI | Expect 413 and no usable session. Distinguish an upstream size rejection from backend enforcement. Then verify a small valid upload still works. |
| 15 | Stop monitors and traffic long enough for confirmed free-tier idle shutdown. Request / and then protected health, followed by a fresh ZIP workflow | Record cold-start latency and retries. Confirm the workflow recovers, authentication stays enforced and stale sessions are handled. |

## Release gates and rollback

Check private, no-store on protected responses. Test Groq tips with a synthetic project and check that static features survive provider downtime. Set external request and spending limits. Verify removal of one fingerprint revokes its access after restarting the service. If identity, isolation or confidentiality checks fail, stop traffic, clear the hash list in hosted mode and restart, then verify 503 on protected endpoints. Restore a known safe release and its matching configuration only after review. Do not turn demo mode off as a recovery step.

## Optional legacy integration

The following instructions only apply when explicitly choosing CLOUDFLARE_ACCESS_ENABLED=true instead of personal codes. In that mode the backend requires CLOUDFLARE_ACCESS_TEAM_DOMAIN, CLOUDFLARE_ACCESS_AUD and DEMO_ALLOWED_EMAILS. No token fallback is allowed.

1. Choose a staging subdomain in a Cloudflare-managed zone, such as stage.example.com. Reserve it for one Access application. Do not publish a DNS record before creating the policy.
2. Open **Zero Trust → Settings** and note the existing team domain. Use only the hostname ending in .cloudflareaccess.com. Do not rename the team. [Team domain guide](https://developers.cloudflare.com/cloudflare-one/faq/getting-started-faq/)
3. Configure an approved identity provider or one-time PIN login for the invited email addresses. In **Zero Trust → Access controls → Applications**, choose **Add an application → Self-hosted**. Give it a staging name and a short session duration. Add the exact public hostname. Leave path empty to cover the entire site, including /api/*. Check for more-specific conflicting policies.
4. Attach an **Allow** policy with **Include → Emails** and individual tester addresses. Require MFA through the identity provider if available. Avoid Everyone, domain-wide grants, Bypass rules and service-token-only identities. The API expects email. Save and check effective policy evaluation for both invited identities and an excluded account. [Self-hosted applications](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/)
5. Open the saved application and its **Additional settings**. Copy the **Application Audience (AUD) Tag** directly into Render. It is distinct from the application ID and any API token. Set the same individual email addresses on Render. Keep personal values in provider settings.
6. After adding the custom domain on Vercel, follow its exact verification and DNS instructions. Enable proxying for the protected hostname, require Full (strict) TLS and confirm certificate issuance and renewal. Bypass caching for /api/*, preserve the request path and assertion header, and keep login pages and API errors out of caches. Do not switch the protected hostname to DNS-only as a troubleshooting shortcut. Vercel warns that upstream proxies can obscure client IPs and affect platform protections. [Reverse proxy guidance](https://vercel.com/docs/security/reverse-proxy)
7. Verify through the protected browser session. Cloudflare adds Cf-Access-Jwt-Assertion on the origin hop. Browser developer tools need not show that header. FastAPI verifies the RS256 signature against the team certificate endpoint, issuer, expiry, exact single audience and normalized allowlisted email. Correlate Access events with successful API responses and the two-identity test above. Do not copy cookies or tokens into chat, logs, command history or web decoders. [JWT and audience instructions](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/validating-json/)
