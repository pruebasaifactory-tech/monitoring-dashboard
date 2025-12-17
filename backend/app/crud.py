"""CRUD helper functions for tickets, clients and notifications."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import AuditoriaLog, Cliente, Notificacion, NotificacionEstado, NotificacionTipo, Ticket
from .schemas import AuditLogCreate, ClienteCreate, TicketCreate
from .services.validation import format_phone_for_storage

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cliente helpers
# ---------------------------------------------------------------------------

def create_cliente(db: Session, payload: ClienteCreate) -> Cliente:
    """Creates a new client respecting RN-01/02."""

    telefono_normalized = format_phone_for_storage(payload.telefono)

    cliente = Cliente(
        nombre=payload.nombre,
        telefono=telefono_normalized,
        telegram_chat_id=payload.telegram_chat_id,
    )

    db.add(cliente)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.exception("Error creando cliente")
        raise
    db.refresh(cliente)
    return cliente


def get_cliente(db: Session, cliente_id: int) -> Optional[Cliente]:
    """Fetches a client by primary key."""

    return db.get(Cliente, cliente_id)


def get_cliente_by_phone(db: Session, telefono: str) -> Optional[Cliente]:
    """Returns a client searching by normalized phone."""

    normalized = format_phone_for_storage(telefono)
    if normalized is None:
        return None
    stmt = select(Cliente).where(Cliente.telefono == normalized)
    return db.execute(stmt).scalar_one_or_none()


# ---------------------------------------------------------------------------
# Ticket helpers
# ---------------------------------------------------------------------------

def create_ticket(db: Session, payload: TicketCreate) -> Ticket:
    """Creates a ticket ensuring uniqueness of numero_ticket."""

    ticket = Ticket(
        numero_ticket=payload.numero_ticket,
        estado=payload.estado,
        sucursal_id=payload.sucursal_id,
        servicio_id=payload.servicio_id,
        cliente_id=payload.cliente_id,
    )
    db.add(ticket)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.exception("Error creando ticket: numero duplicado")
        raise
    db.refresh(ticket)
    return ticket


def get_ticket(db: Session, ticket_id: int) -> Optional[Ticket]:
    """Fetches a ticket by its identifier."""

    return db.get(Ticket, ticket_id)


def get_ticket_by_number(db: Session, numero_ticket: str) -> Optional[Ticket]:
    """Returns a ticket by its legacy number."""

    stmt = select(Ticket).where(Ticket.numero_ticket == numero_ticket)
    return db.execute(stmt).scalar_one_or_none()


def list_tickets(db: Session, *, limit: int = 50, offset: int = 0) -> Sequence[Ticket]:
    """Lists tickets with pagination to support dashboards."""

    stmt = select(Ticket).order_by(Ticket.fecha_creacion.desc()).limit(limit).offset(offset)
    return db.execute(stmt).scalars().all()


def attach_cliente(ticket: Ticket, cliente: Optional[Cliente]) -> Ticket:
    """Associates a client with an existing ticket."""

    ticket.cliente = cliente
    return ticket


def commit_entities(db: Session, entities: Iterable[object]) -> None:
    """Commits a set of entities, rolling back on errors."""

    for entity in entities:
        db.add(entity)
    try:
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Error persistiendo entidades")
        raise


# ---------------------------------------------------------------------------
# Notification helpers
# ---------------------------------------------------------------------------

def create_notification(
    db: Session,
    *,
    ticket_id: int,
    tipo: NotificacionTipo,
    mensaje: str,
    estado: NotificacionEstado = NotificacionEstado.pendiente,
) -> Notificacion:
    """Creates a notification linked to a ticket enforcing RN-05 at the DB level."""

    notification = Notificacion(
        ticket_id=ticket_id,
        tipo=tipo,
        mensaje=mensaje,
        estado=estado,
    )
    db.add(notification)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        logger.exception("Error creando notificación para ticket %s", ticket_id)
        raise
    db.refresh(notification)
    return notification


def get_notification(db: Session, notification_id: int) -> Optional[Notificacion]:
    """Retrieves a notification by its identifier."""

    return db.get(Notificacion, notification_id)


def get_notification_by_ticket_and_type(
    db: Session,
    *,
    ticket_id: int,
    tipo: NotificacionTipo,
) -> Optional[Notificacion]:
    """Fetches the unique notification associated to a ticket/tipo combination."""

    stmt = select(Notificacion).where(Notificacion.ticket_id == ticket_id, Notificacion.tipo == tipo)
    return db.execute(stmt).scalar_one_or_none()


def list_notifications_for_ticket(db: Session, ticket_id: int) -> Sequence[Notificacion]:
    """Lists notifications associated to a ticket ordered by send date."""

    stmt = (
        select(Notificacion)
        .where(Notificacion.ticket_id == ticket_id)
        .order_by(Notificacion.fecha_envio.desc().nullslast(), Notificacion.id.asc())
    )
    return db.execute(stmt).scalars().all()


def update_notification_status(
    db: Session,
    notification: Notificacion,
    *,
    estado: NotificacionEstado,
    fecha_envio: Optional[datetime] = None,
    mensaje: Optional[str] = None,
) -> Notificacion:
    """Updates the state of an existing notification."""

    notification.estado = estado
    if fecha_envio is not None:
        notification.fecha_envio = fecha_envio
    if mensaje is not None:
        notification.mensaje = mensaje
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


def increment_notification_attempts(db: Session, notification: Notificacion) -> Notificacion:
    """Increments the attempt counter for a notification and persists it."""

    notification.intentos += 1
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


# ---------------------------------------------------------------------------
# Audit helpers
# ---------------------------------------------------------------------------

def create_audit_log(db: Session, payload: AuditLogCreate) -> AuditoriaLog:
    """Persists an audit record mirroring AUDITORIA_LOG structure."""

    log = AuditoriaLog(
        entidad=payload.entidad,
        entidad_id=payload.entidad_id,
        accion=payload.accion,
        datos_anteriores=payload.datos_anteriores,
        datos_nuevos=payload.datos_nuevos,
        usuario=payload.usuario,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def get_audit_log(db: Session, log_id: int) -> Optional[AuditoriaLog]:
    """Retrieves a single audit record."""

    return db.get(AuditoriaLog, log_id)


def list_audit_logs(
    db: Session,
    *,
    entidad: Optional[str] = None,
    accion: Optional[str] = None,
    usuario: Optional[str] = None,
    entidad_id: Optional[int] = None,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[List[AuditoriaLog], int]:
    """Lists audit records applying optional filters and pagination."""

    stmt = select(AuditoriaLog)
    count_stmt = select(func.count()).select_from(AuditoriaLog)

    filters = []
    if entidad:
        filters.append(AuditoriaLog.entidad == entidad)
    if accion:
        filters.append(AuditoriaLog.accion == accion)
    if usuario:
        filters.append(AuditoriaLog.usuario == usuario)
    if entidad_id is not None:
        filters.append(AuditoriaLog.entidad_id == entidad_id)

    if filters:
        stmt = stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

    stmt = stmt.order_by(AuditoriaLog.timestamp.desc(), AuditoriaLog.id.desc()).limit(limit).offset(offset)

    logs = db.execute(stmt).scalars().all()
    total = db.execute(count_stmt).scalar_one()
    return logs, int(total)


__all__ = [
    "create_cliente",
    "get_cliente",
    "get_cliente_by_phone",
    "create_ticket",
    "get_ticket",
    "get_ticket_by_number",
    "list_tickets",
    "attach_cliente",
    "commit_entities",
    "create_notification",
    "get_notification",
    "get_notification_by_ticket_and_type",
    "list_notifications_for_ticket",
    "update_notification_status",
    "increment_notification_attempts",
    "create_audit_log",
    "get_audit_log",
    "list_audit_logs",
]
