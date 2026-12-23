# Future isolated Docker builder

**NOT IMPLEMENTED.** Private imports are static analysis only. Keep execution disabled. Do not attach a Docker socket, grant additional privileges to the API or run builds on the staging host.

## Before accepting work

1. Require a separate company opt-in and explicit approval for one reviewed commit, build definition and context digest. Check the authenticated owner and current GitHub access again. Private analysis discards source, so a future service would need a fresh authorized snapshot.
2. A broker should filter the context against an explicit file allowlist, reject links, sensitive files and unresolved findings, and sign a short-lived single-use job. Send only the approved context and resource policy through an authenticated channel. Never pass Access cookies, GitHub credentials or the application environment.
3. Apply tenant budgets and queue limits before scheduling. Maintain an independent emergency stop for new and active jobs.

## Run one job per disposable worker

Use a dedicated builder network and a new hardware-isolated microVM for every job. Use [BuildKit](https://docs.docker.com/build/buildkit/) with [rootless operation](https://docs.docker.com/engine/security/rootless/) inside the guest. Preserve process sandboxing. Reject workers requiring privileged mode, host namespaces, host paths, host Docker sockets, insecure entitlements or disabled security profiles. Use an immutable guest image, read-only input and bounded encrypted scratch space. Never reuse caches between tenants.

Enforce CPU, RAM, process count, disk, inode, output and wall-clock limits outside the guest. Deny inbound and outbound networking by default, including metadata, internal addresses and DNS. Prefetch approved digest-pinned images and dependencies through a restricted verifying proxy. Reject missing dependencies. Keep builds offline. Disallow credentials in build arguments, layers, logs and environment. Any future private package integration needs separate review since a malicious build can read even temporary secret mounts.

## Release and cleanup

Scan image layers and metadata, produce a software inventory and sign provenance outside the worker. Quarantine results until policy passes. Require independent permission for export or publication. Any runtime smoke test needs its own fresh sandbox with the same restrictions.

Treat all build output as sensitive. Discard raw logs, return only bounded allowlisted status codes and redact diagnostic fields before persistence. Retain owner-scoped job metadata only under a company-approved retention policy. Destroy the guest, scratch key, context, caches and temporary artifacts on success, failure, timeout or cancellation. An independent watchdog must also reap orphaned jobs and alert on incomplete deletion.

Before enabling execution, verify isolation across tenants, denied network access, quota enforcement, log filtering and teardown after controller failure using synthetic jobs. Require a documented security review and rollback drill. Rollback must stop admissions, terminate workers, invalidate grants and quarantine pending artifacts.
