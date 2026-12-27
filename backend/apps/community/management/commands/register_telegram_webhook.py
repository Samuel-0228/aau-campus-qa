"""Idempotently register the Telegram Bot webhook on startup using Render/env configuration."""
import json
import logging
import os
import urllib.error
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)


def resolve_webhook_url() -> str:
    """Determine the public HTTPS webhook URL from env or ALLOWED_HOSTS."""
    explicit = os.getenv("BACKEND_BASE_URL", "").strip().rstrip("/")
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    base = explicit or render_url
    if not base:
        for host in getattr(settings, "ALLOWED_HOSTS", []):
            clean = host.strip().lstrip(".")
            if clean and clean not in ("localhost", "127.0.0.1", "testserver", "*"):
                base = f"https://{clean}"
                break
    if not base or not base.startswith("https://"):
        return ""
    return f"{base}/api/v1/auth/telegram/webhook/"


class Command(BaseCommand):
    help = "Register Telegram webhook with TELEGRAM_WEBHOOK_SECRET (graceful no-op if unconfigured)."

    def handle(self, *args, **options):
        token = (getattr(settings, "TELEGRAM_BOT_TOKEN", "") or "").strip()
        secret = (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()
        webhook_url = resolve_webhook_url()

        if not token or not secret or not webhook_url:
            missing = [
                name
                for name, val in (
                    ("TELEGRAM_BOT_TOKEN", token),
                    ("TELEGRAM_WEBHOOK_SECRET", secret),
                    ("HTTPS backend URL", webhook_url),
                )
                if not val
            ]
            self.stdout.write(f"Skipping Telegram webhook registration (missing: {', '.join(missing)}).")
            return

        payload = json.dumps(
            {
                "url": webhook_url,
                "secret_token": secret,
                "allowed_updates": ["message"],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/setWebhook",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if data.get("ok"):
                msg = f"Telegram webhook registered: {webhook_url}"
                logger.info(msg)
                self.stdout.write(msg)
            else:
                logger.warning("Telegram setWebhook rejected: %s", data.get("description", "unknown"))
                self.stdout.write(f"Telegram setWebhook rejected: {data.get('description', 'unknown')}")
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            # Never log token or secret; never block server startup (NFR-20).
            err = f"Telegram setWebhook skipped due to error: {type(exc).__name__}"
            logger.warning(err)
            self.stdout.write(err)
