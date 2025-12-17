"""Notification service that orchestrates Telegram deliveries."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Dict

from sqlalchemy.orm import Session
from telegram.error import TelegramError

from .. import crud
from ..bot.telegram_bot import TelegramBotGateway, TelegramBotNotConfigured
from ..models import NotificacionEstado, NotificacionTipo, Ticket
from ..schemas import NotificationCreate
from .fallback_service import FallbackService
from .message_control import DuplicateNotificationError, MessageControlService
from .retry_service import RetryLimitReached, RetryService

logger = logging.getLogger(__name__)


class NotificationDeliveryError(RuntimeError):
    """Raised when the notification cannot be delivered."""


class NotificationService:
    """High-level service that coordinates RN-03 and RN-05 for Telegram messages."""

    def __init__(
        self,
        *,
        bot_gateway: TelegramBotGateway,
        retry_service: RetryService,
        message_control: MessageControlService,
        templates: Dict[NotificacionTipo, str] | None = None,
        fallback_service: FallbackService | None = None,
    ) -> None:
        self.bot_gateway = bot_gateway
        self.retry_service = retry_service
        self.message_control = message_control
        self.templates = templates or self._default_templates()
        self.fallback_service = fallback_service

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def send_message(self, db: Session, payload: NotificationCreate) -> Notificacion:
        """Creates (if required) and sends a notification via Telegram."""

        ticket = self._load_ticket(db, payload.ticket_id)
        chat_id = self._resolve_chat_id(ticket, payload.override_chat_id)
        message_text = self._render_message(ticket, payload)

        try:
            notification, _created = self.message_control.ensure_singleton(
                db,
                ticket_id=ticket.id,
                tipo=payload.tipo,
                mensaje=message_text,
            )
        except DuplicateNotificationError as exc:
            raise NotificationDeliveryError(str(exc)) from exc

        if not self.message_control.can_resend(notification):
            raise NotificationDeliveryError(
                "El mensaje para este ticket y tipo ya fue enviado y no puede duplicarse (RN-05)."
            )

        try:
            self.retry_service.guard_retry(notification)
        except RetryLimitReached as exc:
            self._trigger_fallback_if_needed(db, notification, ticket, reason=str(exc))
            raise NotificationDeliveryError(str(exc)) from exc

        try:
            self.bot_gateway.send_text(chat_id=chat_id, text=message_text)
        except TelegramBotNotConfigured as exc:
            failed = self.retry_service.register_failure(db, notification, reason=str(exc))
            self._trigger_fallback_if_needed(db, failed, ticket, reason=str(exc))
            raise NotificationDeliveryError(str(exc)) from exc
        except TelegramError as exc:
            failed = self.retry_service.register_failure(db, notification, reason=str(exc))
            self._trigger_fallback_if_needed(db, failed, ticket, reason=str(exc))
            raise NotificationDeliveryError("Telegram rechazó el mensaje") from exc
        except Exception as exc:  # pragma: no cover - protección adicional
            failed = self.retry_service.register_failure(db, notification, reason=str(exc))
            self._trigger_fallback_if_needed(db, failed, ticket, reason=str(exc))
            raise NotificationDeliveryError("Error inesperado enviando la notificación") from exc

        notification.fecha_envio = datetime.utcnow()
        updated = self.retry_service.register_success(db, notification)
        logger.info(
            "Notificación %s enviada para ticket %s (%s)", updated.id, ticket.id, payload.tipo.value
        )
        return updated

    def mark_delivered(self, db: Session, notification_id: int) -> Notificacion:
        """Marks a notification as delivered once Telegram confirms reception."""

        notification = crud.get_notification(db, notification_id)
        if notification is None:
            raise NotificationDeliveryError("Notificación no encontrada")

        notification.estado = NotificacionEstado.entregada
        notification.fecha_envio = notification.fecha_envio or datetime.utcnow()
        db.add(notification)
        db.commit()
        db.refresh(notification)
        logger.info("Notificación %s confirmada como entregada", notification.id)
        return notification

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_ticket(self, db: Session, ticket_id: int) -> Ticket:
        ticket = crud.get_ticket(db, ticket_id)
        if ticket is None:
            raise NotificationDeliveryError("Ticket no encontrado para notificación")
        if ticket.cliente is None:
            raise NotificationDeliveryError("El ticket no tiene un cliente asociado para Telegram")
        return ticket

    def _resolve_chat_id(self, ticket: Ticket, override: str | None) -> str:
        if override:
            return override
        chat_id = ticket.cliente.telegram_chat_id
        if not chat_id:
            raise NotificationDeliveryError(
                "El cliente no tiene chat_id de Telegram registrado; no es posible notificarlo"
            )
        return chat_id

    def _render_message(self, ticket: Ticket, payload: NotificationCreate) -> str:
        text = (payload.mensaje or "").strip()
        if text:
            return text
        template = self.templates.get(payload.tipo)
        if not template:
            raise NotificationDeliveryError("No existe plantilla para el tipo de notificación solicitado")
        placeholder_data = {
            "cliente": ticket.cliente.nombre if ticket.cliente else "cliente",
            "ticket": ticket.numero_ticket,
            "sucursal": getattr(ticket.sucursal, "nombre", "sucursal"),
        }
        return template.format(**placeholder_data)

    def _default_templates(self) -> Dict[NotificacionTipo, str]:
        return {
            NotificacionTipo.confirmacion: (
                "Hola {cliente}, tu ticket {ticket} fue registrado correctamente en la sucursal {sucursal}."
            ),
            NotificacionTipo.proximidad: (
                "{cliente}, tu turno se aproxima. Ticket {ticket} en sucursal {sucursal}, acércate al módulo."
            ),
            NotificacionTipo.turno_actual: (
                "{cliente}, es tu turno actual. Ticket {ticket} está siendo llamado en {sucursal}."
            ),
        }

    def _trigger_fallback_if_needed(self, db: Session, notification: Notificacion, ticket: Ticket, *, reason: str) -> None:
        """Activates RN-04 when the retry policy has been exhausted."""

        if self.fallback_service is None:
            return
        decision = self.fallback_service.evaluate_failure(
            db=db,
            notification=notification,
            ticket=ticket,
            reason=reason,
        )
        if decision.activated:
            logger.warning(
                "Fallback RN-04 activado para ticket %s tras %s intentos fallidos",
                ticket.numero_ticket,
                decision.attempts,
            )


__all__ = ["NotificationService", "NotificationDeliveryError"]
