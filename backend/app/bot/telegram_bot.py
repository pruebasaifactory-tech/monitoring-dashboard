"""Telegram bot setup and webhook helpers used by the notification service."""
from __future__ import annotations

import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional

from telegram import Bot, Update
from telegram.request import HTTPXRequest

logger = logging.getLogger(__name__)


class TelegramBotNotConfigured(RuntimeError):
    """Raised when the bot token has not been provided."""

    def __init__(self) -> None:
        super().__init__("TELEGRAM_BOT_TOKEN no configurado. Configure la variable antes de enviar mensajes.")


@dataclass(frozen=True)
class TelegramBotConfig:
    """Lightweight configuration container for the Telegram bot."""

    token: Optional[str]
    webhook_url: Optional[str] = None
    parse_mode: str = "HTML"
    connection_pool_size: int = 4

    @classmethod
    def from_env(cls) -> "TelegramBotConfig":
        return cls(
            token=os.getenv("TELEGRAM_BOT_TOKEN"),
            webhook_url=os.getenv("TELEGRAM_WEBHOOK_URL"),
            parse_mode=os.getenv("TELEGRAM_PARSE_MODE", "HTML"),
            connection_pool_size=int(os.getenv("TELEGRAM_HTTP_POOL", "4")),
        )

    @property
    def is_ready(self) -> bool:
        return bool(self.token)


class TelegramBotGateway:
    """Wrapper around python-telegram-bot used by domain services."""

    def __init__(self, config: TelegramBotConfig | None = None) -> None:
        self.config = config or TelegramBotConfig.from_env()
        self._bot: Bot | None = None
        self._request: HTTPXRequest | None = None
        if self.config.is_ready:
            self._request = HTTPXRequest(connection_pool_size=self.config.connection_pool_size)
            self._bot = Bot(token=self.config.token, request=self._request)
            logger.info("Telegram bot inicializado en modo gateway")
        else:
            logger.warning("Telegram bot no configurado; el envío de mensajes permanecerá inactivo")

    # ------------------------------------------------------------------
    # Core helpers
    # ------------------------------------------------------------------
    def ensure_bot(self) -> Bot:
        """Returns the Bot instance or raises when the token is missing."""

        if self._bot is None:
            raise TelegramBotNotConfigured()
        return self._bot

    def send_text(self, *, chat_id: str, text: str) -> dict:
        """Sends a text message using the configured bot."""

        bot = self.ensure_bot()

        async def _send():
            return await bot.send_message(chat_id=chat_id, text=text, parse_mode=self.config.parse_mode)

        return self._run_async(_send())

    def set_webhook(self, url: Optional[str] = None) -> dict:
        """Registers the webhook endpoint with Telegram."""

        bot = self.ensure_bot()
        target_url = url or self.config.webhook_url
        if not target_url:
            raise ValueError("El webhook debe especificar una URL destino")

        async def _set():
            return await bot.set_webhook(url=target_url, drop_pending_updates=True)

        return self._run_async(_set())

    async def handle_webhook(
        self,
        payload: dict,
        callback: Optional[Callable[[Update], Awaitable[None]]] = None,
    ) -> Update:
        """Parses an incoming webhook payload and optionally delegates it."""

        bot = self.ensure_bot()
        update = Update.de_json(data=payload, bot=bot)
        if callback is not None:
            await callback(update)
        else:
            logger.debug("Webhook recibido sin callback específico: %s", update.to_dict())
        return update

    # ------------------------------------------------------------------
    # Internal utilities
    # ------------------------------------------------------------------
    def _run_async(self, coroutine):
        """Executes a coroutine regardless of whether an event loop is running."""

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            new_loop = asyncio.new_event_loop()
            try:
                return new_loop.run_until_complete(coroutine)
            finally:
                new_loop.close()

        return asyncio.run(coroutine)


__all__ = ["TelegramBotConfig", "TelegramBotGateway", "TelegramBotNotConfigured"]
