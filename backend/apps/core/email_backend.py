"""HTTPS email backend backed by a private Google Apps Script Web App relay.

Works on Render Free Tier (uses HTTPS port 443 instead of blocked SMTP ports)
and sends through your real Gmail / Google Workspace account with native SPF/DKIM.
"""
import email.utils
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


def build_relay_payload(message, secret: str) -> dict:
    """Serialize a Django EmailMessage into the JSON body expected by Apps Script."""
    from_name, _ = email.utils.parseaddr(message.from_email or settings.DEFAULT_FROM_EMAIL)
    payload: dict = {
        "secret": secret,
        "name": from_name or "AAU Campus Q&A",
        "to": list(message.to),
        "subject": message.subject,
        "body": message.body or "",
    }
    if getattr(message, "reply_to", None):
        payload["replyTo"] = message.reply_to[0]
    for content, mimetype in getattr(message, "alternatives", ()):
        if mimetype == "text/html":
            payload["htmlBody"] = content
            break
    return payload


class AppsScriptEmailBackend(BaseEmailBackend):
    """POST emails over HTTPS to a secret-protected Google Apps Script Web App."""

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        relay_url = getattr(settings, "EMAIL_RELAY_URL", "").strip()
        relay_secret = getattr(settings, "EMAIL_RELAY_SECRET", "").strip()
        if not relay_url or not relay_secret:
            err = RuntimeError("EMAIL_RELAY_URL and EMAIL_RELAY_SECRET must be configured.")
            if not self.fail_silently:
                raise err
            logger.error("%s", err)
            return 0

        if not relay_url.startswith("https://"):
            err = RuntimeError("EMAIL_RELAY_URL must use https://.")
            if not self.fail_silently:
                raise err
            logger.error("%s", err)
            return 0

        timeout = min(int(getattr(settings, "EMAIL_TIMEOUT", 15)), 20)
        sent = 0
        for message in email_messages:
            if not message.to:
                continue
            payload = build_relay_payload(message, relay_secret)
            req = urllib.request.Request(
                relay_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                # Google Apps Script returns 302 -> script.googleusercontent.com; urllib follows it with GET.
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    if not (200 <= resp.status < 300):
                        raise RuntimeError(f"Email relay HTTP {resp.status}: {raw[:200]}")
                    try:
                        data = json.loads(raw)
                    except json.JSONDecodeError as exc:
                        raise RuntimeError(
                            "Email relay returned non-JSON response (check Web App access is set to 'Anyone')."
                        ) from exc
                    if not data.get("ok"):
                        raise RuntimeError(f"Email relay error: {data.get('error', 'unknown error')}")
                    sent += 1
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:200]
                logger.error("Email relay HTTP %s: %s", exc.code, body)
                if not self.fail_silently:
                    raise RuntimeError(f"Email relay HTTP {exc.code}: {body}") from exc
            except Exception as exc:
                logger.error("Email relay request failed: %s", exc)
                if not self.fail_silently:
                    raise
        return sent
