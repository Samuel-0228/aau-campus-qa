"""HTTPS email backend for Brevo transactional API (port 443; works on Render Free Tier)."""
import email.utils
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"


def build_brevo_payload(message) -> dict:
    """Serialize a Django EmailMessage into Brevo v3 /smtp/email JSON payload."""
    from_name, from_addr = email.utils.parseaddr(message.from_email or settings.DEFAULT_FROM_EMAIL)
    if not from_addr:
        from_name, from_addr = email.utils.parseaddr(settings.DEFAULT_FROM_EMAIL)

    payload: dict = {
        "sender": {
            "name": from_name or "AAU Campus Q&A",
            "email": from_addr,
        },
        "to": [{"email": addr} for addr in message.to],
        "subject": message.subject,
        "textContent": message.body or "",
    }

    if getattr(message, "cc", None):
        payload["cc"] = [{"email": addr} for addr in message.cc]
    if getattr(message, "bcc", None):
        payload["bcc"] = [{"email": addr} for addr in message.bcc]
    if getattr(message, "reply_to", None):
        payload["replyTo"] = {"email": message.reply_to[0]}

    for content, mimetype in getattr(message, "alternatives", ()):
        if mimetype == "text/html":
            payload["htmlContent"] = content
            break

    return payload


class BrevoAPIEmailBackend(BaseEmailBackend):
    """Send emails over HTTPS via Brevo's REST API instead of blocked SMTP ports."""

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        api_key = getattr(settings, "BREVO_API_KEY", "").strip()
        if not api_key:
            err = RuntimeError("BREVO_API_KEY is not configured.")
            if not self.fail_silently:
                raise err
            logger.error("%s", err)
            return 0

        timeout = min(int(getattr(settings, "EMAIL_TIMEOUT", 10)), 15)
        sent = 0
        for message in email_messages:
            if not message.to:
                continue
            payload = build_brevo_payload(message)
            req = urllib.request.Request(
                BREVO_SEND_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "api-key": api_key,
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    if 200 <= resp.status < 300:
                        sent += 1
                    else:
                        body = resp.read().decode("utf-8", errors="replace")[:300]
                        raise RuntimeError(f"Brevo API returned HTTP {resp.status}: {body}")
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:300]
                logger.error("Brevo API HTTP %s: %s", exc.code, body)
                if not self.fail_silently:
                    raise RuntimeError(f"Brevo API HTTP {exc.code}: {body}") from exc
            except Exception as exc:
                logger.error("Brevo API request failed: %s", exc)
                if not self.fail_silently:
                    raise
        return sent
