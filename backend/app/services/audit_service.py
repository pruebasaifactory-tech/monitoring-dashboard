"""Audit logging utilities persisting entries into AUDITORIA_LOG."""
from __future__ import annotations

import logging
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Generator, Optional

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session, sessionmaker

from .. import crud
from ..database import get_session_factory
from ..schemas import AuditLogCreate

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuditResult:
    """Lightweight descriptor returned after storing an audit entry."""

    log_id: int
    entidad: str
    accion: str
    timestamp: datetime


@dataclass(frozen=True)
class HttpAuditContext:
    """Metadata captured by the FastAPI middleware for traceability."""

    method: str
    path: str
    status_code: int
    duration_ms: float
    client_ip: Optional[str] = None
    query_params: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class AuditService:
    """Encapsulates every interaction with the audit database."""

    def __init__(self, session_factory: sessionmaker | None = None, default_user: str = "sistema") -> None:
        self.session_factory = session_factory or get_session_factory("audit")
        self.default_user = default_user

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def log_action(
        self,
        *,
        entidad: str,
        entidad_id: int,
        accion: str,
        datos_anteriores: Optional[Any] = None,
        datos_nuevos: Optional[Any] = None,
        usuario: Optional[str] = None,
        db: Session | None = None,
    ) -> AuditResult:
        """Persists an audit record and returns a summary result."""

        payload = AuditLogCreate(
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            datos_anteriores=self._sanitize(datos_anteriores),
            datos_nuevos=self._sanitize(datos_nuevos),
            usuario=usuario or self.default_user,
        )
        with self._get_session(db) as session:
            record = crud.create_audit_log(session, payload)
            logger.debug("Auditoría registrada %s/%s", record.entidad, record.accion)
            return AuditResult(log_id=record.id, entidad=record.entidad, accion=record.accion, timestamp=record.timestamp)

    def log_http_event(
        self,
        context: HttpAuditContext,
        *,
        usuario: Optional[str] = None,
        db: Session | None = None,
    ) -> AuditResult:
        """Specialized helper used by the middleware to log HTTP traffic."""

        entity_id = abs(hash((context.method, context.path))) % 1_000_000_000
        previous = {
            "client_ip": context.client_ip,
            "query": context.query_params,
        }
        new_values = {
            "status_code": context.status_code,
            "duration_ms": round(context.duration_ms, 3),
        }
        if context.error:
            new_values["error"] = context.error
        return self.log_action(
            entidad=context.path or "http_request",
            entidad_id=entity_id,
            accion=context.method,
            datos_anteriores=previous,
            datos_nuevos=new_values,
            usuario=usuario,
            db=db,
        )

    # ------------------------------------------------------------------
    # Internal utilities
    # ------------------------------------------------------------------
    @contextmanager
    def _get_session(self, db: Session | None = None) -> Generator[Session, None, None]:
        if db is not None:
            yield db
            return
        session = self.session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            logger.exception("Error registrando auditoría")
            raise
        finally:
            session.close()

    @staticmethod
    def _sanitize(payload: Any) -> Optional[Dict[str, Any]]:
        """Ensures payloads are JSON serializable before hitting the DB."""

        if payload is None:
            return None
        if isinstance(payload, dict):
            return jsonable_encoder(payload)
        if hasattr(payload, "dict"):
            return jsonable_encoder(payload.dict())
        if hasattr(payload, "model_dump"):
            return jsonable_encoder(payload.model_dump())
        if hasattr(payload, "__dict__"):
            data = {k: v for k, v in payload.__dict__.items() if not k.startswith("_")}
            return jsonable_encoder(data)
        return jsonable_encoder({"value": payload})


__all__ = ["AuditService", "AuditResult", "HttpAuditContext"]
