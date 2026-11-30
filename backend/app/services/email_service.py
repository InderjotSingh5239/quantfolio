import secrets
from typing import Optional

import httpx
from app.core.config import settings
from app.core.logging import logger


class EmailDeliveryError(RuntimeError):
    pass


def generate_otp(length: int = 6) -> str:
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


async def send_email(to_email: str, subject: str, html: str, text: str) -> bool:
    """Send email via Resend, then SMTP. Production fails closed if unconfigured."""
    if settings.RESEND_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": settings.EMAIL_FROM,
                        "to": [to_email],
                        "subject": subject,
                        "html": html,
                        "text": text,
                    },
                )
                if resp.status_code in (200, 201):
                    return True
                logger.warning("resend_send_failed", status=resp.status_code, body=resp.text[:300])
        except Exception as e:
            logger.warning("resend_send_error", error=str(e))

    if settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD:
        try:
            import smtplib
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText

            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to_email
            msg.attach(MIMEText(text, "plain"))
            msg.attach(MIMEText(html, "html"))
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20) as smtp:
                if settings.SMTP_USE_TLS:
                    smtp.starttls()
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                smtp.sendmail(settings.EMAIL_FROM, [to_email], msg.as_string())
            return True
        except Exception as e:
            logger.warning("smtp_send_error", error=str(e))

    if settings.is_production:
        raise EmailDeliveryError("Email delivery is not configured for this environment.")

    logger.warning(
        "email_unconfigured_otp_logged_for_dev",
        to=to_email,
        subject=subject,
        body=text,
        environment=settings.ENVIRONMENT,
    )
    return False


async def send_verification_email(to_email: str, otp: str) -> None:
    subject = "Verify your Quantfolio email"
    text = (
        f"Your Quantfolio verification code is {otp}. It expires in 30 minutes.\n"
        f"Or open {settings.APP_PUBLIC_URL}/verify-email?email={to_email}"
    )
    html = f"<p>Your verification code is <strong>{otp}</strong>. It expires in 30 minutes.</p>"
    await send_email(to_email, subject, html, text)


async def send_password_reset_email(to_email: str, token: str) -> None:
    link = f"{settings.APP_PUBLIC_URL}/reset-password?token={token}"
    subject = "Reset your Quantfolio password"
    text = f"Reset your password: {link}\nThis link expires in 60 minutes."
    html = f'<p><a href="{link}">Reset your password</a>. This link expires in 60 minutes.</p>'
    await send_email(to_email, subject, html, text)
