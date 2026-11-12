"""
DockMind AI - FastAPI Application Entry Point
Strictly Zero-Cost Docker Optimization Platform
"""

import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.routes import repository, analysis, configuration, security, build, report, health

# Strictly verify Python 3.12 compatibility
if sys.version_info[:2] != (3, 12):
    print(f"CRITICAL WARNING: DockMind AI requires Python 3.12. Running on Python {sys.version}")

app = FastAPI(
    title="DockMind AI API",
    description="Zero-cost, local AI-powered Docker configuration and diagnostic platform",
    version="1.0.0",
)

# Enable CORS for local Vite development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
