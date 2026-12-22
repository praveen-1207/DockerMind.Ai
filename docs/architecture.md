# Architecture and hosting decision

React App state controls the single-page workflow. Hero and Verification collect inputs. Analysis shows dependencies, ports and project structure. Configuration displays generated files through CodeViewer and builds a client ZIP. SecurityAudit exports JSON. Build and LiveTerminal show the optional local check. AutoFix previews failed-check suggestions. FinalReport displays the local summary. ProgressTracker, Navbar and the guide and engine dialogs provide navigation.

The browser uses relative /api paths. Express forwards to managed Uvicorn locally. Vercel rewrites target Render in hosted mode. FastAPI verifies Access, limits request bodies and binds sessions to the authenticated email. GitHub metadata and archive requests use fixed hosts without redirects or checkout. Uploads and snapshots share one extractor. No project code runs.

Python and Node analyzers read files. Templates write to the working copy. A failed local check can send a bounded Dockerfile and log excerpt to loopback Ollama. A reviewed patch can replace one exact Dockerfile match. The model never contributes security scores.

## Storage

A reaper checks marked workspaces every five minutes and on import. Legacy unmarked folders are left alone. Only use a dedicated directory. One import runs at a time. Admission checks four active workspaces in hosted mode and eight locally. The quota is process-local. Hosted API handlers have two work slots. Liveness uses a separate path. Check records are pruned on later checks. Run one worker and one instance.

## Hosting alternatives

| Design | Decision |
| --- | --- |
| Vercel and Render | Recommended for an invited demo. No GPU or host daemon needed. Requires Access, a custom hostname and hosted testing. |
| Combined Express and Python | Convenient on a trusted workstation. A hosted version would need supervision and an authenticated proxy. |
| Hosted UI plus local agent | Could keep code local but requires pairing, origin checks and explicit consent. No agent exists. |
| Self-hosted Docker worker | Requires disposable isolated workers, restricted network and privileges, quotas and reliable destruction. Direct host daemon access would endanger the host. |
| Hosted API with laptop Ollama | No private bridge exists. Avoid exposing Ollama. Use the full local app for private inference. |

The generated Dockerfiles target user projects. Native hosting requires no app Dockerfile or socket mount.
