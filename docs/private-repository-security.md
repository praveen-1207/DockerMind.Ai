> Historical record. The public app has removed the previous login and private GitHub integration. Follow [current deployment instructions](deployment.md) for configuration and [release checks](staging.md) for verification.

# Private GitHub repositories

**Status: implemented behind an opt-in server setting and tested with synthetic data. A real GitHub App installation, corporate identity provider and company infrastructure have not been validated. Do not use an actual confidential repository for initial acceptance.**

The public URL importer still handles public GitHub snapshots without credentials. ZIP uploads follow their original upload route. Private GitHub uses a separate picker and authorization flow. Never paste a private Git URL, access token, key or company archive into the public staging service.

## 1. Trust boundary and data flow

Use a separate, company-controlled deployment for each organization wherever possible. The private flow requires Cloudflare Access in front of a dedicated origin and the GitHub App described below. Cloudflare authenticates the caller. It cannot isolate a compromised host, prevent privileged operator access or establish GitHub repository membership.

~~~mermaid
flowchart TD
    B[Developer browser] -->|HTTPS sign-in| C[Cloudflare Access]
    C -->|Verified assertion on each API request| R[Company ingress and static React host]
    R -->|Same-origin /api| A[FastAPI single worker]
    M[Secret manager read-only mount] -->|App credentials and grants| A
    A -->|Allowed names and numeric IDs| B
    B -->|OAuth approval and PKCE challenge| G[GitHub.com]
    G -->|One-time code and state via browser| C
    A -->|Code exchange and app authentication| G
    G -->|User and installation tokens in server memory| A
    A -->|Fixed GitHub REST hosts, TLS, no redirects| H[GitHub API]
    H -->|Pinned commit tree and bounded file contents| T[Private temporary workspace on company host]
    T --> S[Local static analyzer and secret heuristics]
    S --> D[Reduced metadata, redacted findings, generated drafts]
    D -->|Authenticated responses through ingress| B
    S --> X[Discard imported source before successful redirect]
~~~

GitHub returns private file bytes directly to the backend. No private Git checkout, codeload redirect, remote AI call or browser source download occurs. Static generation uses templates. The browser does receive approved repository names, IDs, framework and package-manager labels, manifest names, inferred port, redacted categories, scores and generated drafts. Treat these as confidential metadata. The application suppresses source paths, dependency lists, environment names and source-derived startup commands in private analysis. The browser temporarily receives a random project ID in a URL fragment, then removes it. It never needs a GitHub access or refresh token.

Cloudflare and any TLS-terminating proxy can see the HTTP traffic they handle, including metadata and the OAuth callback. An opaque state and a one-time GitHub authorization code traverse the browser. Protect callback logs as credentials. Do not use a third-party UI host, analytics, session replay, browser extensions collecting page content or remote error reporters for this workflow. External font requests have been removed. The source-management and identity providers require company approval.

## 2. Register a company-owned GitHub App

1. With organization approval, open the organization on GitHub.com, then **Settings → Developer settings → GitHub Apps → New GitHub App**. Use a dedicated name and a company HTTPS homepage. Choose installation on the owning account only for a single-company deployment. Use separate apps and hosts for independent customers.
2. Set the exact callback URL to the externally served origin plus `/api/github/callback`. For example, use `https://docker.example.com/api/github/callback`. Do not include a trailing slash, wildcard, unrelated preview domain or user-controlled redirect.
3. Keep expiring user access tokens enabled. The backend rejects a user exchange without a short expiry. Leave device flow, setup URL, webhooks and event subscriptions disabled. The developer authorizes on demand.
4. Under repository permissions allow **Contents: read-only** and the required **Metadata: read-only**. Leave all other repository, organization and account permissions unset. Do not request Actions, workflows, secrets, administration or writes. Extra app permissions cause rejection.
5. Register the app. Record the numeric App ID and public Client ID. Generate a client secret and a private signing key in the app settings. Transfer both directly into the approved company secret manager. Keep the downloaded key away from code, synced folders, CI output and chat. Rotate keys and secrets under company policy.
6. Under **Install App** choose the intended organization. Select **Only select repositories** and start with a disposable private test repository. Approve the requested permissions through the organization's normal process. All-repository installations and personal repositories are rejected.
7. In the installed app's configuration, get the numeric installation ID from the installation URL. Verify the organization's numeric ID, repository ID, full name and GitHub user ID against your approved company directory and GitHub API metadata. An authorized administrator can use the GitHub UI or their authenticated GitHub CLI to read users/LOGIN, orgs/ORG and repos/ORG/REPO. Review SSO, third-party app restrictions and the actual user's repository read access. IDs must match the exact installation and organization. Do not substitute a login string for a numeric ID.

See GitHub's [registration guide](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app), [signing key management](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps) and [installation token scoping](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app).

## 3. Provision the dedicated host

Serve the production frontend/dist assets and API at the same HTTPS origin. Route /api/* to a private listener and preserve the assertion header. Protect the whole hostname, including the callback. Block direct origin access and strip untrusted identity headers at ingress. Never cache the callback or authenticated responses. Exclude query strings, request targets containing session IDs, cookies, authorization headers and bodies from logs. Disable tracing payloads and debug exception pages.

Use one dedicated non-root process, one worker and a private, bounded encrypted temporary volume or appropriately sized tmpfs. Mount an ephemeral secret file outside the source, public assets and workspace. Set the workspace root to owner-only mode 0700. Make the secret mount read-only, accessible only to the service identity, with Unix mode 0400 or 0600. On Windows enforce an equivalent ACL and avoid OneDrive. The application checks Unix file permissions but cannot validate Windows ACLs. Protect swap, dumps, snapshots and backup configuration.

| Process variable | Required setting |
| --- | --- |
| DEMO_MODE | true, enforces authenticated hosted restrictions |
| DEMO_BUILDS_ENABLED | false |
| CLOUDFLARE_ACCESS_ENABLED | true on the dedicated private host only. Personal codes never grant private GitHub access. |
| CLOUDFLARE_ACCESS_TEAM_DOMAIN | Company team hostname without scheme |
| CLOUDFLARE_ACCESS_AUD | Exact application audience |
| DEMO_ALLOWED_EMAILS | Comma-separated normalized Access emails |
| DOCKMIND_WORKSPACE_DIR | Dedicated private temporary volume |
| DOCKMIND_GITHUB_APP_FILE | Absolute path to the protected JSON mount |

Never prefix these settings with VITE_. Never put the signing key, client secret or user grants in the frontend, Blueprint, git repository, Docker image or build arguments. With no secret file the feature stays disabled. With a file and no authenticated demo mode, or on Render, startup fails closed. Do not override provider detection. Use the deployment's trusted process supervisor and disable access logging. A same-host reverse proxy can forward to the following loopback command from the repository root.

~~~sh
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 --workers 1 --no-access-log --limit-concurrency 16
~~~

The mounted JSON has the following shape. This is a non-working schema example, with sample IDs and placeholder strings. A secret manager should materialize the actual file. The private_key property contains the PEM text encoded as a JSON string. Never paste real values into this document.

~~~json
{
  "app_id": 100,
  "client_id": "EXAMPLE",
  "client_secret": "<secret-manager value>",
  "private_key": "<secret-manager PEM value>",
  "origin": "https://docker.example.com",
  "grants": [
    {
      "email": "developer@example.com",
      "github_user_id": 101,
      "installation_id": 102,
      "organization_id": 103,
      "owner": "example-org",
      "repository_id": 104,
      "repository": "sample-project"
    }
  ]
}
~~~

Grant one row per developer and repository. The email must also be in DEMO_ALLOWED_EMAILS. Never grant a user an installation wholesale. Reload the service after changing the file. Revoke a user at the identity provider and GitHub, remove their rows and restart. An already returned download cannot be recalled.

## 4. Authorization and token lifecycle

1. The API verifies the Access assertion and requires a nonempty signed subject and allowed email. The picker lists only assigned grants. Assignment alone does not prove current GitHub access.
2. The browser posts only the numeric repository ID from the approved origin. The server generates one-time state and a PKCE verifier. Pending state is bound to the Access subject plus email, valid for five minutes and limited to four per owner and 128 per worker. The client receives GitHub's authorization URL with the public challenge.
3. GitHub redirects through the same Access boundary. The backend consumes state once, compares identities, rechecks the grant and exchanges the code server-side. It verifies the GitHub user ID, private organization repository identity, size and default-branch reference using the user token. The user cannot supply a branch, arbitrary URL, installation or commit.
4. An RS256 app JWT authenticates a repository installation lookup. The service checks the app, organization, selected repository policy, suspension and read-only permissions. It requests one repository ID with Contents read and confirms the effective repository list contains exactly that ID.
5. The GitHub API supplies the immutable commit, recursive tree and bounded blobs. The backend checks the branch again using the developer token. Redirects, unsupported modes, symlinks, submodules, .gitmodules, LFS pointers, truncated trees, unsafe paths and oversized imports fail closed. No repository script or Docker command runs.
6. A finally block attempts revocation of the installation token and GitHub App user token, including on failed imports. The refresh token is discarded immediately. Tokens stay in process memory and no credential files are generated. The server rejects user lifetimes over eight hours and installation tokens with less than a minute left or more than approximately one hour. Network failure or process termination can prevent revocation. Review warnings and revoke at GitHub if necessary. Memory zeroization is not guaranteed.
7. Subsequent requests require the same owner, an unexpired session and a matching configured grant. **No continuous GitHub reauthorization or revocation webhook exists.** A later GitHub permission change can leave already generated results available until local access is withdrawn or the 15-minute deadline expires.

GitHub references cover [user authorization and PKCE](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app), [installation revocation](https://docs.github.com/en/rest/apps/installations), [user token revocation](https://docs.github.com/en/rest/apps/oauth-applications), [trees](https://docs.github.com/en/rest/git/trees) and [blobs](https://docs.github.com/en/rest/git/blobs).

## 5. Storage, isolation and cleanup

| Data | Location and duration |
| --- | --- |
| App secrets and grant mapping | Company secret manager and backend memory until rotation or process exit |
| OAuth state and verifier | Single-worker memory for up to five minutes plus periodic removal of expired entries |
| Private source | Bounded temporary archive and extracted copy during processing. Removed before a successful redirect. Failure handling removes the app-owned session. Crashes or storage faults can leave temporary data behind. |
| Private results | Owner and grant fingerprints, reduced analysis JSON, redacted audit JSON and generated templates. Fixed 15 minutes from import start, even if active. |
| Public imports and ZIPs | Ordinary workspaces retain source for up to one idle hour while the service runs. These routes have different privacy properties. Never upload company code through shared staging. |
| User downloads | Managed by the user and company endpoint policy |

Each import has a random workspace ID. The server checks ownership and grant membership before resolving a private workspace. Different developers in the same organization cannot reuse one another's IDs. Use **Remove workspace** or the owner-only DELETE /api/project/{session_id} action. Closing the tab or going back does not delete the workspace. The periodic reaper runs every minute and before new imports. Expired sessions are inaccessible even before physical cleanup. A stopped service cannot reap data. Configure independent volume destruction and incident cleanup. Filesystem unlink is not secure erasure.

## 6. Findings and generated output

The scanner looks for sensitive filenames, cloud credentials, SSH keys, certificates, Docker credentials, password assignments, connection URLs and common token formats. Findings contain category and count without actual source matches. This cannot detect every secret, encoded value or unusual filename. The private view intentionally omits the file tree and dependency names. Framework inference and the generated startup command can be wrong.

Original files and generated drafts occupy separate directories. An export only reads generated Dockerfile, .dockerignore, optional Compose and an application-created report when available. The server checks generated text and Compose structure before returning it and rechecks the download. Recognized sensitive input adds a final ** exclusion to .dockerignore so the build context is blocked. Remove the sensitive input and regenerate. Never remove the guard solely to make a build work. Compose does not populate environment values from source. Generated image tags are templates, not immutable image pins. Verify digest, lockfile, packages, port, runtime user, startup and context before any separate isolated build. Findings are static. AI, Docker execution and runtime testing are unavailable here.

## 7. Hosting limits and release gate

Render Free and the Vercel staging path are unsuitable for company imports in this implementation. Shared proxies, query logging, ephemeral storage, cold starts, CPU limits, the app signing key, provider timeouts and multi-tenant account access require a separately approved deployment. Do not put GitHub App credentials into either staging account.

The initial design supports GitHub.com only, default branch only, one installation grant per selected developer/repository pair, 80 files, 500 tree entries, 1 MiB per blob, 5 MiB total, and a conservative 5 MiB GitHub repository-size check. The transfer has a 45-second deadline and individual HTTP timeouts. Large history, API throttling and sequential downloads can reject otherwise small projects. There is one concurrent import and four active hosted workspaces. Use egress controls for github.com, api.github.com and the configured Access key service. The separate public importer also needs codeload.github.com. TLS validation, host allowlisting and disabled redirects do not provide network isolation. Apply per-identity limits, restrict outbound resolution and block internal destinations at the network boundary.

Before any confidential use, validate with a disposable company-owned test repository and an authorized security reviewer. Confirm the real SSO flow, user and installation grant removal, key rotation, failed revocation alarms, no cached responses, proxy log redaction, denial for a second developer and a second organization, volume lifecycle, retention after a crash, API budgets and capacity. Current evidence is synthetic only. See [future build isolation](isolated-builder.md).
