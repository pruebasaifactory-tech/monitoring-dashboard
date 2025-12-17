"""FastAPI application entrypoint wiring routers and middleware."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import audit, clientes, notifications, tickets
from .database import healthcheck
from .middleware.audit_middleware import AuditMiddleware
from .services.audit_service import AuditService

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Gestor de Tickets API",
    description="Middleware API que conecta el sistema legado con los nuevos canales",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow cross-origin requests for the SPA frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(AuditMiddleware, audit_service=AuditService())

app.include_router(tickets.router)
app.include_router(clientes.router)
app.include_router(notifications.router)
app.include_router(audit.router)


@app.middleware("http")
async def request_logger(request: Request, call_next):
    """Simple middleware logging request/response lifecycle."""

    logger.info("➡️ %s %s", request.method, request.url.path)
    response = await call_next(request)
    logger.info("⬅️ %s %s", response.status_code, request.url.path)
    return response


@app.exception_handler(ValueError)
async def value_error_handler(_: Request, exc: ValueError):
    """Handles business validation errors gracefully."""

    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.on_event("startup")
async def startup_event() -> None:
    """Reports readiness at startup."""

    logger.info("Aplicación FastAPI iniciando a las %s", datetime.utcnow().isoformat())


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """Ensures proper logging when the app shuts down."""

    logger.info("Aplicación FastAPI finalizando a las %s", datetime.utcnow().isoformat())


@app.get("/", tags=["meta"])
async def root() -> Dict[str, str]:
    """Root endpoint summarizing the API purpose."""

    return {
        "mensaje": "API Middleware para gestión de tickets",
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/health", tags=["meta"])
async def health() -> Dict[str, str]:
    """Runs healthchecks against the configured databases."""

    primary_ok = healthcheck("primary")
    audit_ok = healthcheck("audit")
    status_text = "ok" if primary_ok and audit_ok else "degraded"
    return {"status": status_text, "primary": str(primary_ok), "audit": str(audit_ok)}


@app.get("/meta/info", tags=["meta"])
async def metadata() -> Dict[str, str]:
    """Exposes minimal metadata to facilitate monitoring integrations."""

    return {
        "name": app.title,
        "version": app.version,
        "docs": app.docs_url or "/docs",
    }


__all__ = ["app"]
