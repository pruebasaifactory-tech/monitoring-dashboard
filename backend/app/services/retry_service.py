"""Retry management utilities implementing business rule RN-03."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from ..models import Notificacion, NotificacionEstado

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class RetryLimitReached(RuntimeError):
    """Raised when the maximum number of retry attempts was exhausted."""

    def __init__(self, notification_id: int, max_attempts: int) -> None:
        super().__init__(
            f"La notificación {notification_id} alcanzó el máximo de {max_attempts} intentos permitidos (RN-03)."
        )
        self.notification_id = notification_id
        self.max_attempts = max_attempts


@dataclass(frozen=True)
class RetryStatus:
    """Snapshot describing the retry state for diagnostics and logs."""

    notification_id: int
    attempts: int
    remaining_attempts: int
    state: NotificacionEstado


class RetryService:
    """Encapsulates the logic required to cap notification retries (RN-03)."""

    def __init__(self, max_attempts: int = 3) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts debe ser al menos 1")
        self.max_attempts = max_attempts

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def should_retry(self, notification: Notificacion) -> bool:
        """Returns True if another attempt is still allowed."""

        return notification.intentos < self.max_attempts

    def guard_retry(self, notification: Notificacion) -> None:
        """Ensures the notification can be sent again, otherwise raises."""

        if not self.should_retry(notification):
            raise RetryLimitReached(notification.id, self.max_attempts)

    def remaining_attempts(self, notification: Notificacion) -> int:
        """Returns how many additional attempts are still available."""

        return max(self.max_attempts - notification.intentos, 0)

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------
    def register_success(self, db: Session, notification: Notificacion) -> Notificacion:
        """Marks a notification as sent and increments attempts."""

        notification.intentos += 1
        notification.estado = NotificacionEstado.enviada
        db.add(notification)
        db.commit()
        db.refresh(notification)
        logger.info(
            "Notificación %s enviada correctamente (intento %s/%s)",
            notification.id,
            notification.intentos,
            self.max_attempts,
        )
        return notification

    def register_failure(
        self,
        db: Session,
        notification: Notificacion,
        *,
        reason: Optional[str] = None,
    ) -> Notificacion:
        """Marks an attempt as failed and toggles state accordingly."""

        notification.intentos += 1
        limit_reached = notification.intentos >= self.max_attempts
        notification.estado = NotificacionEstado.fallida if limit_reached else NotificacionEstado.pendiente
        db.add(notification)
        db.commit()
        db.refresh(notification)

        status = RetryStatus(
            notification_id=notification.id,
            attempts=notification.intentos,
            remaining_attempts=self.remaining_attempts(notification),
            state=notification.estado,
        )
        if limit_reached:
            logger.error(
                "Notificación %s marcada como fallida. Razón: %s", notification.id, reason or "desconocida"
            )
        else:
            logger.warning(
                "Notificación %s falló (motivo: %s). Reintentos restantes: %s",
                notification.id,
                reason or "desconocido",
                status.remaining_attempts,
            )
        return notification


__all__ = ["RetryService", "RetryStatus", "RetryLimitReached"]
