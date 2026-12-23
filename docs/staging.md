# Public release checks

Use [deployment settings](deployment.md) and synthetic projects. Keep the previous frontend and backend revisions available for rollback.

## Local checks

~~~sh
python -m unittest discover -s tests
npm --prefix frontend test
npm --prefix frontend run lint
npm --prefix frontend run build
python -m scripts.check_workflow
python -m scripts.check_deployment --github --fixtures
~~~

The last command contacts GitHub and prints a temporary folder with sample ZIPs. It runs the Render configuration on loopback, without changing a hosting account.

## After an approved release

1. From a clean browser, open the production homepage. Confirm the public repository and ZIP controls appear immediately. Check /api/health via Vercel and Render without credentials.
2. Import octocat/Hello-World and a synthetic ZIP. Check analysis, Dockerfile, Compose, validation, audit, and downloaded files. Confirm the oversized ZIP is rejected.
3. Request Groq tips on the synthetic project. Check that no provider key appears in the network response or production assets. Confirm static features remain usable when AI is unavailable.
4. Use a separate browser profile to confirm it cannot download the first profile's project even with the identifier. Check that private import routes return 404 and builds stay disabled.
5. Check upstream quotas, errors and temporary storage. If visitors can access other workspaces or a secret appears, take the affected service offline, revoke exposed credentials and investigate before restoring it. Roll back matching revisions together if needed. Earlier versions may require their original access settings.
