import logging
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Optional

from app.config import get_settings
from app.database import get_db

logger = logging.getLogger(__name__)


async def create_notification(
    user_id: str,
    title: str,
    message: str,
    category: str = "info",
    link: Optional[str] = None,
) -> None:
    db = get_db()
    await db.notifications.insert_one(
        {
            "user_id": user_id,
            "title": title,
            "message": message,
            "category": category,
            "link": link,
            "is_read": False,
            "created_at": datetime.now(timezone.utc),
        }
    )


def send_email_if_configured(to_email: str, subject: str, body: str) -> bool:
    settings = get_settings()
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        logger.info("SMTP not configured; skipping email to %s (%s)", to_email, subject)
        return False
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send email to %s: %s", to_email, exc)
        return False
