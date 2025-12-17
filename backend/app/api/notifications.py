"""Router que expone el servicio de notificaciones y su control RN-03/RN-05."""
from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from .. import crud
from ..bot.telegram_bot import TelegramBotGateway
from ..database import get_session_factory
from ..schemas import NotificationCreate, NotificationListResponse, NotificationResponse
from ..services.audit_service import AuditService
from ..services.fallback_service import FallbackService
from ..services.message_control import MessageControlService
from ..services.notification_service import NotificationDeliveryError, NotificationService
from ..services.retry_service import RetryService

router = APIRouter(prefix="/api/notificaciones", tags=["notificaciones"])

SessionLocal = get_session_factory()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]

_gateway = TelegramBotGateway()
_retry = RetryService(max_attempts=3)
_message_control = MessageControlService()
_audit_service = AuditService()
_fallback_service = FallbackService(audit_service=_audit_service, failure_threshold=3)
notification_service = NotificationService(
    bot_gateway=_gateway,
    retry_service=_retry,
    message_control=_message_control,
    fallback_service=_fallback_service,
)


@router.post("", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
def trigger_notification(payload: NotificationCreate, db: DbSession) -> NotificationResponse:
    """Creates or reuses a notification entry and attempts delivery."""

    try:
        notification = notification_service.send_message(db, payload)
    except NotificationDeliveryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return NotificationResponse.from_orm(notification)


@router.get("/ticket/{ticket_id}", response_model=NotificationListResponse)
def list_notifications(ticket_id: int, db: DbSession) -> NotificationListResponse:
    """Returns the notification history for a ticket."""

    notifications = crud.list_notifications_for_ticket(db, ticket_id)
    items: List[NotificationResponse] = [NotificationResponse.from_orm(notification) for notification in notifications]
    return NotificationListResponse(items=items)


@router.post("/{notification_id}/delivered", response_model=NotificationResponse)
def mark_notification_delivered(
    notification_id: Annotated[int, Path(gt=0)],
    db: DbSession,
) -> NotificationResponse:
    """Allows Telegram webhooks or admins to mark a message as delivered."""

    try:
        notification = notification_service.mark_delivered(db, notification_id)
    except NotificationDeliveryError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return NotificationResponse.from_orm(notification)


__all__ = ["router", "notification_service"]
