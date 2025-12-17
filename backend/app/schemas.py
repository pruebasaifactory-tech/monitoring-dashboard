"""Pydantic schemas shared across the FastAPI backend."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from .models import NotificacionEstado, NotificacionTipo, TicketEstado


class OrmBaseModel(BaseModel):
    """Base class enabling ORM mode and shared config."""

    class Config:
        orm_mode = True
        allow_population_by_field_name = True
        anystr_strip_whitespace = True
        validate_assignment = True


class PaginationMeta(BaseModel):
    """Metadata used when returning list endpoints."""

    total: int = Field(..., ge=0)
    limit: int = Field(..., gt=0)
    offset: int = Field(..., ge=0)


class ClienteBase(BaseModel):
    """Shared attributes for cliente payloads."""

    nombre: str = Field(..., min_length=1, max_length=150)
    telefono: Optional[str] = Field(
        default=None,
        min_length=9,
        max_length=20,
        description="Número telefónico nacional de 9 dígitos",
    )
    telegram_chat_id: Optional[str] = Field(default=None, max_length=50)


class ClienteCreate(ClienteBase):
    """Schema for client creation requests."""

    pass


class ClienteResponse(OrmBaseModel, ClienteBase):
    """Schema returned when exposing client information."""

    id: int
    fecha_registro: datetime


class ClienteSearchResponse(OrmBaseModel):
    """Response used when searching a client by phone."""

    data: Optional[ClienteResponse]
    message: str


class TicketBase(BaseModel):
    """Shared attributes for ticket payloads."""

    numero_ticket: str = Field(..., min_length=1, max_length=20)
    estado: TicketEstado = Field(default=TicketEstado.pendiente)
    sucursal_id: int = Field(..., gt=0)
    servicio_id: int = Field(..., gt=0)
    cliente_id: Optional[int] = Field(default=None, gt=0)


class TicketCreate(TicketBase):
    """Payload expected from the legacy system when a ticket is created."""

    pass


class TicketResponse(OrmBaseModel, TicketBase):
    """Ticket payload returned by the API."""

    id: int
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class TicketClienteSummary(OrmBaseModel):
    """Lightweight projection combining ticket and client info."""

    ticket: TicketResponse
    cliente: Optional[ClienteResponse]


class TicketListResponse(OrmBaseModel):
    """Structure used for paginated ticket responses."""

    meta: PaginationMeta
    items: List[TicketResponse]


class NotificationBase(BaseModel):
    """Shared fields for notification payloads."""

    ticket_id: int = Field(..., gt=0)
    tipo: NotificacionTipo
    mensaje: str = Field(..., min_length=5, max_length=800)
    override_chat_id: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Permite forzar un chat ID específico cuando no se puede derivar del cliente.",
    )


class NotificationCreate(NotificationBase):
    """Payload used by orchestrators to request a Telegram notification."""

    pass


class NotificationResponse(OrmBaseModel):
    """Representation of a notification persisted in the system."""

    id: int
    ticket_id: int
    tipo: NotificacionTipo
    estado: NotificacionEstado
    intentos: int
    fecha_envio: Optional[datetime]
    mensaje: str


class NotificationListResponse(OrmBaseModel):
    """Lists notifications associated to a ticket."""

    items: List[NotificationResponse]


class AuditLogBase(BaseModel):
    """Common fields shared by audit log payloads."""

    entidad: str = Field(..., min_length=2, max_length=120)
    entidad_id: int = Field(..., ge=0)
    accion: str = Field(..., min_length=2, max_length=50)
    datos_anteriores: Optional[dict] = None
    datos_nuevos: Optional[dict] = None
    usuario: Optional[str] = Field(default="sistema", max_length=120)


class AuditLogCreate(AuditLogBase):
    """Schema used when persisting a new audit record."""

    pass


class AuditLogResponse(OrmBaseModel, AuditLogBase):
    """Audit log representation returned to API consumers."""

    id: int
    timestamp: datetime


class AuditLogListResponse(OrmBaseModel):
    """Paginated listing of audit log entries."""

    items: List[AuditLogResponse]
    meta: PaginationMeta


class ApiMessage(OrmBaseModel):
    """Standard message response used by the API."""

    message: str
    detail: Optional[str] = None


__all__ = [
    "ClienteBase",
    "ClienteCreate",
    "ClienteResponse",
    "ClienteSearchResponse",
    "TicketBase",
    "TicketCreate",
    "TicketResponse",
    "TicketClienteSummary",
    "TicketListResponse",
    "NotificationBase",
    "NotificationCreate",
    "NotificationResponse",
    "NotificationListResponse",
    "AuditLogBase",
    "AuditLogCreate",
    "AuditLogResponse",
    "AuditLogListResponse",
    "PaginationMeta",
    "ApiMessage",
]
