"""Retry pending or failed Telegram alert deliveries up to MAX_TELEGRAM_ATTEMPTS."""
from django.conf import settings
from django.core.management.base import BaseCommand

from apps.accounts.models import UserPreference
from apps.community.models import DeliveryStatus, TelegramDelivery
from apps.community.services import MAX_TELEGRAM_ATTEMPTS, attempt_telegram_delivery


class Command(BaseCommand):
    help = "Retry pending or failed Telegram notification deliveries (max 5 attempts)."

    def handle(self, *args, **options):
        if not getattr(settings, "TELEGRAM_BOT_TOKEN", ""):
            self.stdout.write("TELEGRAM_BOT_TOKEN is not configured; skipping retries.")
            return

        pending = (
            TelegramDelivery.objects.filter(
                status__in=[DeliveryStatus.PENDING, DeliveryStatus.FAILED],
                attempts__lt=MAX_TELEGRAM_ATTEMPTS,
            )
            .select_related("notification")
            .order_by("delivery_id")[:100]
        )

        attempted = 0
        succeeded = 0
        for delivery in pending:
            pref = UserPreference.objects.filter(user_id=delivery.notification.user_id).first()
            if not pref or not pref.telegram_chat_id:
                continue
            attempted += 1
            if attempt_telegram_delivery(delivery, pref.telegram_chat_id, delivery.notification):
                succeeded += 1

        self.stdout.write(f"Telegram retry complete: {succeeded}/{attempted} sent.")
