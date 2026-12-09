"""
DockMind AI - FastAPI Application Entry Point
Strictly Zero-Cost Docker Optimization Platform
"""

import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.api.routes import repository, analysis, configuration, security, build, report, health
from backend.app.core.config import REQUIRE_CLOUDFLARE_ACCESS
from backend.app.core.demo_access import (
    AccessVerificationUnavailable,
    InvalidAccessAssertion,
    verify_access_assertion,
)

# Strictly verify Python 3.12 compatibility
if sys.version_info[:2] != (3, 12):
    print(f"CRITICAL WARNING: DockMind AI requires Python 3.12. Running on Python {sys.version}")

app = FastAPI(
    title="DockMind AI API",
    description="Zero-cost, local AI-powered Docker configuration and diagnostic platform",
    version="1.0.0",
)

# The browser uses the same-origin Express proxy; direct local development is
# limited to the known frontend origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def require_cloudflare_access(request, call_next):
    if REQUIRE_CLOUDFLARE_ACCESS and (
        request.url.path == "/api" or request.url.path.startswith("/api/")
    ):
        assertion = request.headers.get("cf-access-jwt-assertion")
        if not assertion:
            return JSONResponse(
                status_code=401,
                content={"detail": "Cloudflare Access authentication is required."},
            )
        try:
            await verify_access_assertion(assertion)
        except InvalidAccessAssertion:
            return JSONResponse(
                status_code=401,
                content={"detail": "Cloudflare Access authentication is invalid."},
            )
        except AccessVerificationUnavailable:
            return JSONResponse(
                status_code=503,
                content={"detail": "Cloudflare Access verification is unavailable."},
            )
    return await call_next(request)


# Include API Routers
app.include_router(repository.router)
app.include_router(analysis.router)
app.include_router(configuration.router)
app.include_router(security.router)
app.include_router(build.router)
app.include_router(report.router)
app.include_router(health.router)


@app.get("/")
def read_root():
    return {
        "app": "DockMind AI",
        "tagline": "Dockerize Your Project. Instantly.",
        "status": "online",
        "python_version": sys.version.split()[0],
        "zero_cost": True,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8001, reload=True)
