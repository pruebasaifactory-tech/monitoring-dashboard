"""Tickets router exposing legacy integration endpoints."""
from __future__ import annotations

from typing import Annotated, Dict

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from .. import crud
from ..database import get_session_factory
from ..schemas import (
    ClienteResponse,
    PaginationMeta,
    TicketClienteSummary,
    TicketCreate,
    TicketListResponse,
    TicketResponse,
)

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

SessionLocal = get_session_factory()


def get_db() -> Session:
    """Yields a database session for request scope."""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def _serialize_ticket(ticket) -> TicketResponse:
    """Helper converting ORM objects into Pydantic responses."""

    return TicketResponse.from_orm(ticket)


def _serialize_cliente(ticket) -> ClienteResponse | None:
    if ticket.cliente is None:
        return None
    return ClienteResponse.from_orm(ticket.cliente)


def _not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def register_ticket(payload: TicketCreate, db: DbSession) -> TicketResponse:
    """Receives ticket creation requests from the legacy system."""

    existing = crud.get_ticket_by_number(db, payload.numero_ticket)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El ticket ya fue registrado",
        )

    ticket = crud.create_ticket(db, payload)
    return _serialize_ticket(ticket)


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: int, db: DbSession) -> TicketResponse:
    """Retrieves a ticket by identifier to confirm state to upstream systems."""

    ticket = crud.get_ticket(db, ticket_id)
    if ticket is None:
        raise _not_found("Ticket no encontrado")
    return _serialize_ticket(ticket)


@router.get("/legacy/{numero_ticket}", response_model=TicketResponse)
def get_ticket_by_number(numero_ticket: Annotated[str, Path(min_length=1, max_length=20)], db: DbSession) -> TicketResponse:
    """Allows the legacy system to query tickets using their original number."""

    ticket = crud.get_ticket_by_number(db, numero_ticket)
    if ticket is None:
        raise _not_found("Ticket no encontrado para el número indicado")
    return _serialize_ticket(ticket)


@router.get("/{ticket_id}/cliente", response_model=TicketClienteSummary)
def get_ticket_with_cliente(ticket_id: int, db: DbSession) -> TicketClienteSummary:
    """Returns the ticket information along with its cliente association."""

    ticket = crud.get_ticket(db, ticket_id)
    if ticket is None:
        raise _not_found("Ticket no encontrado")
    return TicketClienteSummary(ticket=TicketResponse.from_orm(ticket), cliente=_serialize_cliente(ticket))


@router.get("", response_model=TicketListResponse)
def list_tickets(
    db: DbSession,
    limit: Annotated[int, Query(gt=0, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TicketListResponse:
    """Returns a paginated listing used by monitoring dashboards."""

    items = [TicketResponse.from_orm(ticket) for ticket in crud.list_tickets(db, limit=limit, offset=offset)]
    meta = PaginationMeta(total=len(items), limit=limit, offset=offset)
    return TicketListResponse(meta=meta, items=items)


@router.get("/health/ping", response_model=dict)
def ping() -> Dict[str, str]:
    """Simple health endpoint leveraged by docker health checks."""

    return {"status": "ok"}


__all__ = ["router"]
