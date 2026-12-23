"""
DockMind AI - FastAPI Application Entry Point
Strictly Zero-Cost Docker Optimization Platform
"""

import asyncio
import re
import secrets
import logging
import os
from ipaddress import ip_address
import sys
from contextlib import asynccontextmanager, suppress

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from starlette.concurrency import run_in_threadpool
from backend.app.services.project_service import UnknownSession, principal, expire_workspaces
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.app.api.routes import repository, analysis, configuration, security, build, report, health
from backend.app.core.config import MAX_REPO_SIZE_MB, HOSTED_MODE
from backend.app.core.limits import rate_limited

# Strictly verify Python 3.12 compatibility
if sys.version_info[:2] != (3, 12):
    print(f"CRITICAL WARNING: DockMind AI requires Python 3.12. Running on Python {sys.version}")


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        deadline = asyncio.get_running_loop().time() + 45
        remaining = (MAX_REPO_SIZE_MB + 1 if scope["path"] == "/api/project/upload" else 1) * 1024**2

        async def limited():
            nonlocal remaining
            try:
                async with asyncio.timeout_at(deadline):
                    message = await receive()
            except TimeoutError as exc:
                raise HTTPException(408, "Upload deadline exceeded.") from exc
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, "Request too large.")
            return message

        await self.app(scope, limited, send)


async def reap_idle_projects():
    while True:
        await asyncio.sleep(60)
        try:
            await run_in_threadpool(expire_workspaces)
        except OSError:
            logging.warning("Temporary workspace cleanup failed")


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(reap_idle_projects())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    lifespan=lifespan,
    docs_url=None if HOSTED_MODE else "/docs",
    redoc_url=None if HOSTED_MODE else "/redoc",
    openapi_url=None if HOSTED_MODE else "/openapi.json",
    title="DockMind AI API",
    description="Zero-cost, local AI-powered Docker configuration and diagnostic platform",
    version="1.0.0",
)

# The browser uses the same-origin Express proxy; direct local development is
# limited to the known frontend origins.
app.add_middleware(BodyLimit)
imports = asyncio.Semaphore(1)
work = asyncio.Semaphore(2 if HOSTED_MODE else 6)


@app.exception_handler(OSError)
async def workspace_unavailable(request, exc):
    logging.warning("Workspace operation failed (errno=%s)", exc.errno)
    return JSONResponse({"detail": "Temporary storage unavailable."}, 503)


@app.exception_handler(UnknownSession)
async def missing_session(request, exc):
    return JSONResponse({"detail": "Unknown or expired project."}, 404)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail": "Invalid input. Check the request fields and limits."}, 422)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if HOSTED_MODE else [
        f"http://{host}:{os.environ.get('PORT', '3000')}" for host in ("localhost", "127.0.0.1")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def protect_api(request, call_next):
    response = await handle_request(request, call_next)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def handle_request(request, call_next):
    if request.scope["path"] == "/":
        return await call_next(request)
    if not HOSTED_MODE:
        # Local development is only for loopback. Never infer identity from a proxy header.
        server = request.scope.get("server")
        try:
            local = bool(server and ip_address(server[0]).is_loopback)
        except ValueError:
            local = False
        if not local:
            return JSONResponse({"detail": "Use hosted mode outside loopback."}, 403)
    if not HOSTED_MODE and request.method in {"POST", "DELETE"}:
        origin = request.headers.get("origin")
        port = os.environ.get("PORT", "3000")
        if origin and origin not in {f"http://localhost:{port}", f"http://127.0.0.1:{port}",
                                     "http://localhost:8001", "http://127.0.0.1:8001"}:
            return JSONResponse({"detail": "Untrusted local origin."}, 403)
    if HOSTED_MODE:
        path = request.scope["path"].rstrip("/")
        peer = request.client.host if request.client else "unknown"
        if rate_limited(peer, path):
            return JSONResponse({"detail": "Request limit reached. Retry later."}, 429,
                                headers={"Retry-After": "60"})
        if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Cross-site submission rejected."}, 403)
        # Anonymous workspace isolation only. No account, login or preflight required.
        visitor = request.cookies.get("__Host-dockmind", "")
        fresh = not re.fullmatch("[0-9a-f]{64}", visitor)
        if fresh:
            visitor = secrets.token_hex(32)
        principal.set("visitor:" + visitor)
    if work.locked():
        return JSONResponse({"detail": "Service busy. Retry shortly."}, 429)
    async with work:
        response = await dispatch_request(request, call_next)
        if HOSTED_MODE and fresh and response.status_code == 200 and path in {
            "/api/project/upload", "/api/repository/verify"
        }:
            response.set_cookie("__Host-dockmind", visitor, secure=True, httponly=True, samesite="strict")
        return response


async def dispatch_request(request, call_next):
    if request.scope["path"].rstrip("/") in {"/api/project/upload", "/api/repository/verify"}:
        if imports.locked():
            return JSONResponse({"detail": "Import busy. Retry shortly."}, 429)
        async with imports:
            if await run_in_threadpool(expire_workspaces) >= (24 if HOSTED_MODE else 8):
                return JSONResponse({"detail": "Temporary workspace capacity reached."}, 503)
            response = await call_next(request)
    else:
        response = await call_next(request)
    return response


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
    return {"status": "online"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8001, reload=True)
