"""Middleware responsable de auditar todas las peticiones HTTP."""
from __future__ import annotations

import time
from typing import Optional

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from ..services.audit_service import AuditService, HttpAuditContext


class AuditMiddleware(BaseHTTPMiddleware):
    """Captures each HTTP request/response and persists it via AuditService."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        audit_service: AuditService,
        user_header: str = "x-user",
    ) -> None:
        super().__init__(app)
        self.audit_service = audit_service
        self.user_header = user_header

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        usuario = request.headers.get(self.user_header, "sistema") or "sistema"
        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            status_code = getattr(exc, "status_code", 500)
            context = HttpAuditContext(
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_ms=duration_ms,
                client_ip=self._client_ip(request),
                query_params=dict(request.query_params.multi_items()),
                error=str(exc),
            )
            self.audit_service.log_http_event(context, usuario=usuario)
            raise

        duration_ms = (time.perf_counter() - start) * 1000
        context = HttpAuditContext(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
            client_ip=self._client_ip(request),
            query_params=dict(request.query_params.multi_items()),
        )
        self.audit_service.log_http_event(context, usuario=usuario)
        return response

    @staticmethod
    def _client_ip(request: Request) -> Optional[str]:
        if request.client:
            return request.client.host
        return request.headers.get("x-forwarded-for")


__all__ = ["AuditMiddleware"]
