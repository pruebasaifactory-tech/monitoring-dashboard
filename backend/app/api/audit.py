"""FastAPI router exposing read-only access to audit logs."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from .. import crud
from ..database import get_session_factory
from ..schemas import AuditLogListResponse, AuditLogResponse, PaginationMeta

router = APIRouter(prefix="/api/auditoria", tags=["auditoria"])

AuditSessionLocal = get_session_factory("audit")


def get_audit_db() -> Session:
    db = AuditSessionLocal()
    try:
        yield db
    finally:
        db.close()


AuditDbSession = Annotated[Session, Depends(get_audit_db)]


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    db: AuditDbSession,
    entidad: Annotated[str | None, Query(max_length=120)] = None,
    accion: Annotated[str | None, Query(max_length=50)] = None,
    usuario: Annotated[str | None, Query(max_length=120)] = None,
    entidad_id: Annotated[int | None, Query(ge=0)] = None,
    limit: Annotated[int, Query(gt=0, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AuditLogListResponse:
    """Returns audit entries with optional filters for dashboards."""

    logs, total = crud.list_audit_logs(
        db,
        entidad=entidad,
        accion=accion,
        usuario=usuario,
        entidad_id=entidad_id,
        limit=limit,
        offset=offset,
    )
    meta = PaginationMeta(total=total, limit=limit, offset=offset)
    items = [AuditLogResponse.from_orm(log) for log in logs]
    return AuditLogListResponse(items=items, meta=meta)


@router.get("/{log_id}", response_model=AuditLogResponse)
def get_audit_log(log_id: Annotated[int, Path(gt=0)], db: AuditDbSession) -> AuditLogResponse:
    """Retrieves a specific audit record."""

    log = crud.get_audit_log(db, log_id)
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro de auditoría no encontrado")
    return AuditLogResponse.from_orm(log)


__all__ = ["router"]
