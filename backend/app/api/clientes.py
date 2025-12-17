"""Clientes router enforcing phone validation rules."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from .. import crud
from ..database import get_session_factory
from ..schemas import ClienteCreate, ClienteResponse, ClienteSearchResponse
from ..services.validation import describe_phone_rules, validate_phone

router = APIRouter(prefix="/api/clientes", tags=["clientes"])

SessionLocal = get_session_factory()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def _prepare_cliente_payload(payload: ClienteCreate) -> ClienteCreate:
    """Normalizes phone numbers before persisting."""

    validation = validate_phone(payload.telefono)
    if not validation.is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=validation.error)
    return ClienteCreate(
        nombre=payload.nombre,
        telefono=validation.normalized,
        telegram_chat_id=payload.telegram_chat_id,
    )


@router.get("/rules/telefono", response_model=dict)
def describe_rules() -> dict:
    """Exposes RN-02 so UIs can render validation guidance."""

    return {"rule": describe_phone_rules()}


@router.post("", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
def register_cliente(payload: ClienteCreate, db: DbSession) -> ClienteResponse:
    """Registers a new client while enforcing RN-01 and RN-02."""

    prepared = _prepare_cliente_payload(payload)
    cliente = crud.create_cliente(db, prepared)
    return ClienteResponse.from_orm(cliente)


@router.get("/id/{cliente_id}", response_model=ClienteResponse)
def get_cliente_by_id(cliente_id: int, db: DbSession) -> ClienteResponse:
    """Retrieves clients using their primary key."""

    cliente = crud.get_cliente(db, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")
    return ClienteResponse.from_orm(cliente)


@router.get("/{telefono}", response_model=ClienteSearchResponse)
def get_cliente_by_phone(telefono: Annotated[str, Path(min_length=6, max_length=20)], db: DbSession) -> ClienteSearchResponse:
    """Searches clients by phone, returning helpful messages when missing."""

    validation = validate_phone(telefono)
    if not validation.is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=validation.error)

    cliente = crud.get_cliente_by_phone(db, validation.normalized or telefono)
    if cliente is None:
        return ClienteSearchResponse(data=None, message="Cliente no registrado")
    return ClienteSearchResponse(data=ClienteResponse.from_orm(cliente), message="Cliente encontrado")


__all__ = ["router"]
