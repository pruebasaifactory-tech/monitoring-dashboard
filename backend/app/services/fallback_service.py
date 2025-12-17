"""Physical ticket fallback safeguards implementing RN-04."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from ..models import Notificacion, NotificacionEstado, Ticket
from .audit_service import AuditService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FallbackDecision:
    """Represents the outcome after evaluating RN-04 conditions."""

    ticket_id: int
    notification_id: int
    activated: bool
    attempts: int
    message: str
    timestamp: datetime


class FallbackService:
    """Enforces RN-04 ensuring physical tickets proceed when Telegram fails."""

    def __init__(
        self,
        *,
        audit_service: AuditService | None = None,
        failure_threshold: int = 3,
    ) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold debe ser al menos 1")
        self.audit_service = audit_service or AuditService()
        self.failure_threshold = failure_threshold
        self._activated_tickets: set[int] = set()

    def evaluate_failure(
        self,
        *,
        db: Session,
        notification: Notificacion,
        ticket: Ticket,
        reason: Optional[str] = None,
    ) -> FallbackDecision:
        """Checks whether RN-04 must be activated and logs the event once."""

        now = datetime.utcnow()
        if notification.intentos < self.failure_threshold:
            return FallbackDecision(
                ticket_id=ticket.id,
                notification_id=notification.id,
                activated=False,
                attempts=notification.intentos,
                message="Aún hay intentos disponibles para Telegram",
                timestamp=now,
            )

        already_active = ticket.id in self._activated_tickets
        if already_active:
            return FallbackDecision(
                ticket_id=ticket.id,
                notification_id=notification.id,
                activated=False,
                attempts=notification.intentos,
                message="Fallback ya estaba activo para este ticket",
                timestamp=now,
            )

        if notification.estado != NotificacionEstado.fallida:
            return FallbackDecision(
                ticket_id=ticket.id,
                notification_id=notification.id,
                activated=False,
                attempts=notification.intentos,
                message="La notificación aún no está marcada como fallida",
                timestamp=now,
            )

        self._activated_tickets.add(ticket.id)
        detalle_nuevo = {
            "ticket": ticket.numero_ticket,
            "mensaje": "Ticket continuará por canal físico (RN-04)",
            "intentos": notification.intentos,
            "ultimo_error": reason or "no especificado",
        }
        detalle_anterior = {
            "notificacion_id": notification.id,
            "estado_notificacion": notification.estado.value,
        }
        self.audit_service.log_action(
            entidad="ticket",
            entidad_id=ticket.id,
            accion="fallback_activado",
            datos_anteriores=detalle_anterior,
            datos_nuevos=detalle_nuevo,
            usuario="sistema",
            db=db,
        )
        logger.warning(
            "RN-04 activado para ticket %s debido a fallas consecutivas de Telegram", ticket.numero_ticket
        )
        return FallbackDecision(
            ticket_id=ticket.id,
            notification_id=notification.id,
            activated=True,
            attempts=notification.intentos,
            message="Fallback activado para el ticket",
            timestamp=now,
        )

    def is_fallback_active(self, ticket_id: int) -> bool:
        """Indicates whether a ticket is already operating in fallback mode."""

        return ticket_id in self._activated_tickets

    def describe_policy(self) -> str:
        """Returns a human friendly explanation of RN-04."""

        return (
            "RN-04: el ticket físico continúa vigente si Telegram falla. "
            f"Se activa después de {self.failure_threshold} intentos fallidos consecutivos."
        )


__all__ = ["FallbackService", "FallbackDecision"]
