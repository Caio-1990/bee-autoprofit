"""Envio transaccional via Resend (https://resend.com/docs)."""

from __future__ import annotations

import html
import logging

import httpx

from bee_autoprofit.config import get_settings

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"


async def send_password_reset_email(*, to_email: str, reset_url: str) -> bool:
    """Envia e-mail de recuperação. Retorna True se enviou; False se Resend não está configurado."""
    s = get_settings()
    key = (s.resend_api_key or "").strip()
    if not key:
        return False

    from_raw = (s.mail_from or "").strip()
    from_addr = from_raw if from_raw else "Bee AutoProfit <onboarding@resend.dev>"

    safe_url = html.escape(reset_url, quote=True)
    subject = "Redefinir a sua palavra-passe — Bee AutoProfit"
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

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                RESEND_API_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "from": from_addr,
                    "to": [to_email],
                    "subject": subject,
                    "html": body_html,
                },
            )
            res.raise_for_status()
    except httpx.HTTPError:
        logger.exception("Resend: falha HTTP ao enviar recuperação para %s", to_email)
        raise
    logger.info("Resend: e-mail de recuperação enviado para %s", to_email)
    return True
