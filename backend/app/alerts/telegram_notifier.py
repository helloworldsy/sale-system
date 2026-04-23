"""Telegram Bot API client."""

from typing import Optional

import httpx
import structlog

from app.config import get_settings

logger = structlog.get_logger(__name__)


async def send_telegram_message(text: str, photo_url: Optional[str] = None) -> bool:
    """Send plain text or photo caption to configured chat."""

    settings = get_settings()
    token = settings.telegram_bot_token
    chat_id = settings.telegram_chat_id
    if not token or not chat_id:
        logger.warning("telegram_not_configured")
        return False
    base = f"https://api.telegram.org/bot{token}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        if photo_url:
            response = await client.post(
                f"{base}/sendPhoto",
                json={"chat_id": chat_id, "photo": photo_url, "caption": text[:1024]},
            )
        else:
            response = await client.post(
                f"{base}/sendMessage",
                json={"chat_id": chat_id, "text": text[:4096]},
            )
        if response.status_code >= 400:
            logger.error(
                "telegram_send_failed",
                status=response.status_code,
                body=response.text[:500],
            )
            return False
    return True
