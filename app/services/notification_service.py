# app/services/notification_service.py
import smtplib
from email.message import EmailMessage

from app.config import settings


def send_sales_notification(subject: str, body: str) -> dict:
    """
    Send notification email via Gmail SMTP with App Password.
    Returns {"status": "sent"} or {"status": "failed", "error": ...}.
    """
    sender = settings.GMAIL_SENDER
    recipient = settings.SALES_NOTIFICATION_EMAIL or sender
    app_password = getattr(settings, "GMAIL_APP_PASSWORD", None)

    if not sender or not app_password:
        return {
            "status": "mock_sent",
            "note": "GMAIL_APP_PASSWORD not configured — email skipped",
        }

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(body)

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, app_password)
            server.send_message(msg)
        return {"status": "sent"}
    except smtplib.SMTPAuthenticationError as e:
        return {
            "status": "failed",
            "error": f"SMTP auth failed — check App Password. {e.smtp_code}",
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}