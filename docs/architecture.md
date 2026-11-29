# DockMind architecture

The repository is organized into a React/Vite frontend and a FastAPI backend.

- `frontend/src` contains the existing single-page workflow, UI components, API client, and TypeScript types.
- `frontend/server.ts` runs the existing Express/Vite development server, proxies `/api/*`, and starts FastAPI.
- `backend/app/api/routes` defines the HTTP interface. Route paths and response schemas are unchanged.
- `backend/app/core/config.py` contains backend settings.
- `backend/app/schemas` groups API contracts by responsibility. `project.py` remains as a compatibility re-export module.
- `backend/app/services`, `analyzers`, and `ai` keep their existing responsibilities.

The root `package.json` forwards the familiar npm commands to the frontend package. During development, the browser continues to use port 3000 and the API remains on port 8001. The frontend server runs with the repository root as the Python working directory, preserving the `backend.app.main:app` import and root-level `.venv`.

The application uses local filesystem workspaces, in-memory build state, the host Docker CLI, and an Ollama HTTP service. Deployment topology must preserve access to those resources; this folder migration does not change or externalize them.
