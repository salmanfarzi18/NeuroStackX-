import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


def recovery_mail_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_FROM and settings.PUBLIC_SITE_URL)


def send_password_reset(recipient: str, token: str) -> None:
    reset_url = settings.PUBLIC_SITE_URL.rstrip("/") + "/reset-password#token=" + token
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = recipient
    message["Subject"] = "Reset your NeuroStack password"
    message.set_content(
        "A password reset was requested for your NeuroStack workspace. This link expires in 30 minutes.\n\n"
        + reset_url + "\n\nIf you did not request this, you can ignore this message."
    )
    try:
        context = ssl.create_default_context()
        if settings.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10, context=context) as server:
                if settings.SMTP_USERNAME:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                server.starttls(context=context)
                if settings.SMTP_USERNAME:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        logger.warning("Password reset email delivery failed (%s).", type(error).__name__)
