"""Controla la regla RN-05 garantizando un único mensaje por ticket/tipo."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, Tuple

from sqlalchemy.orm import Session

from .. import crud
from ..models import Notificacion, NotificacionEstado, NotificacionTipo

logger = logging.getLogger(__name__)


class DuplicateNotificationError(RuntimeError):
    """Raised when a message for the same ticket/type is requested twice."""

    def __init__(self, ticket_id: int, tipo: NotificacionTipo) -> None:
        super().__init__(
            f"Ya existe una notificación '{tipo.value}' para el ticket {ticket_id}. RN-05 impide duplicados."
        )
        self.ticket_id = ticket_id
        self.tipo = tipo


@dataclass(frozen=True)
class MessageControlSnapshot:
    """Describes the state enforced by the control service for observability."""

    ticket_id: int
    tipo: NotificacionTipo
    estado: NotificacionEstado
    attempts: int


class MessageControlService:
    """Ensures RN-05 by keeping a single notification row per ticket/tipo."""

    def __init__(self, resendable_states: Iterable[NotificacionEstado] | None = None) -> None:
        default_states = {NotificacionEstado.pendiente, NotificacionEstado.fallida}
        if resendable_states is not None:
            default_states = set(resendable_states)
        self._resendable_states = default_states
        self._blocked_states = {NotificacionEstado.enviada, NotificacionEstado.entregada}

    def ensure_singleton(
        self,
        db: Session,
        *,
        ticket_id: int,
        tipo: NotificacionTipo,
        mensaje: str,
    ) -> Tuple[Notificacion, bool]:
        """Returns the persisted notification, creating it if needed."""

        existing = crud.get_notification_by_ticket_and_type(db, ticket_id=ticket_id, tipo=tipo)
        if existing is None:
            logger.info("Creando notificación '%s' para ticket %s", tipo.value, ticket_id)
            created = crud.create_notification(db, ticket_id=ticket_id, tipo=tipo, mensaje=mensaje)
            return created, True

        if existing.estado in self._blocked_states:
            snapshot = MessageControlSnapshot(
                ticket_id=ticket_id,
                tipo=tipo,
                estado=existing.estado,
                attempts=existing.intentos,
            )
            logger.debug("Control RN-05 impide duplicado: %s", snapshot)
            raise DuplicateNotificationError(ticket_id, tipo)

        return self._sync_message(db, existing, mensaje), False

    def _sync_message(self, db: Session, notification: Notificacion, mensaje: str) -> Notificacion:
        """Keeps the stored message in sync with the last request."""

        if mensaje and mensaje != notification.mensaje:
            notification.mensaje = mensaje
            db.add(notification)
            db.commit()
            db.refresh(notification)
            logger.info("Mensaje actualizado para notificación %s respetando RN-05", notification.id)
        return notification

    def can_resend(self, notification: Notificacion) -> bool:
        """Indicates if the notification is eligible for another attempt."""

        return notification.estado in self._resendable_states

    def describe_policy(self) -> str:
        """Human readable explanation of how RN-05 is enforced."""

        allowed = ", ".join(state.value for state in sorted(self._resendable_states, key=lambda s: s.value))
        return (
            "RN-05: una sola notificación por ticket y tipo. Solo se permite reenviar cuando el estado está en: "
            f"{allowed}."
        )


__all__ = [
    "MessageControlService",
    "MessageControlSnapshot",
    "DuplicateNotificationError",
]
