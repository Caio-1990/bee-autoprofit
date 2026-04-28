"""Envio transaccional via SMTP."""

from __future__ import annotations

import asyncio
import html
import logging
import smtplib
import ssl
from email.message import EmailMessage

from bee_autoprofit.config import get_settings

logger = logging.getLogger(__name__)


def _smtp_send_sync(
    *,
    host: str,
    port: int,
    user: str | None,
    password: str | None,
    message: EmailMessage,
) -> None:
    use_ssl = port == 465
    if use_ssl:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host, port, timeout=30, context=context) as server:
            if user:
                server.login(user, password or "")
            server.send_message(message)
        return

    with smtplib.SMTP(host, port, timeout=30) as server:
        server.ehlo()
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
        if user:
            server.login(user, password or "")
        server.send_message(message)


async def send_password_reset_email(*, to_email: str, reset_url: str) -> bool:
    """
    Envia e-mail de recuperação por SMTP.

    Retorna True se enviou; False se SMTP não está configurado.
    """
    s = get_settings()
    host = (s.smtp_host or "").strip()
    if not host:
        return False

    from_addr = (s.mail_from or "").strip()
    if not from_addr:
        logger.warning("SMTP configurado sem MAIL_FROM; envio de recuperação ignorado.")
        return False

    safe_url = html.escape(reset_url, quote=True)
    subject = "Redefinir a sua palavra-passe — Loja Parola"
    body_text = (
        "Recebemos um pedido para redefinir a palavra-passe desta conta.\n\n"
        f"Aceda ao link para redefinir: {reset_url}\n\n"
        "Se não foi você, ignore este e-mail. O link expira em breve."
    )
    body_html = f"""\
<!DOCTYPE html>
<html lang="pt">
<head><meta charset="utf-8" /></head>
<body style="font-family: system-ui, sans-serif; line-height: 1.5; color: #0f172a;">
  <p>Recebemos um pedido para redefinir a palavra-passe desta conta.</p>
  <p><a href="{safe_url}" style="color: #4f46e5;">Redefinir palavra-passe</a></p>
  <p style="font-size: 0.85rem; color: #64748b;">
    Se não foi você, ignore este e-mail. O link expira em breve.
  </p>
</body>
</html>"""

    message = EmailMessage()
    message["From"] = from_addr
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body_text)
    message.add_alternative(body_html, subtype="html")

    try:
        await asyncio.to_thread(
            _smtp_send_sync,
            host=host,
            port=s.smtp_port,
            user=(s.smtp_user or "").strip() or None,
            password=s.smtp_password,
            message=message,
        )
    except (OSError, smtplib.SMTPException):
        logger.exception("SMTP: falha ao enviar recuperação para %s", to_email)
        raise

    logger.info("SMTP: e-mail de recuperação enviado para %s", to_email)
    return True
