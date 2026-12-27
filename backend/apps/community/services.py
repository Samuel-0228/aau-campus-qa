"""Notification dispatch, graceful Telegram delivery (NFR-20), and anti-abuse helpers."""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.db import connection
from django.utils import timezone

from apps.accounts.models import AppUser, UserPreference
from apps.reputation.models import Vote

from .models import DeliveryStatus, Notification, NotificationType, TelegramDelivery

logger = logging.getLogger(__name__)
MAX_TELEGRAM_ATTEMPTS = 5


def create_notification(
    *,
    user: AppUser,
    notification_type: str,
    message: str,
    link_url: str = "",
    send_telegram: bool = True,
) -> Notification:
    """Create an in-app notification and optionally queue/attempt Telegram delivery."""
    notif = Notification.objects.create(
        user=user,
        notification_type=notification_type,
        message=message[:300],
        link_url=link_url[:255] if link_url else None,
        is_read=False,
    )

    if send_telegram:
        pref = UserPreference.objects.filter(user=user).first()
        if pref and pref.telegram_chat_id and _user_allows_telegram(pref, notification_type):
            delivery = TelegramDelivery.objects.create(
                notification=notif,
                status=DeliveryStatus.PENDING,
                attempts=0,
            )
            attempt_telegram_delivery(delivery, pref.telegram_chat_id, notif)
    return notif


def _user_allows_telegram(pref: UserPreference, notification_type: str) -> bool:
    if notification_type == NotificationType.ANSWER:
        return bool(pref.alert_answer)
    if notification_type in (NotificationType.ACCEPTED, NotificationType.VERIFIED):
        return bool(pref.alert_accepted_verified)
    if notification_type == NotificationType.OFFICIAL_NOTICE:
        return bool(pref.alert_official_notice)
    return True


def send_telegram_message(chat_id: str, text: str) -> tuple[bool, str | None]:
    """Send a plain-text message via Telegram Bot API; returns (ok, error_message)."""
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "") or ""
    if not token:
        return False, "TELEGRAM_BOT_TOKEN not configured (graceful fallback to in-app)."
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": str(chat_id), "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            if 200 <= resp.status < 300:
                return True, None
            return False, f"HTTP {resp.status}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return False, str(exc)[:300]


def attempt_telegram_delivery(
    delivery: TelegramDelivery,
    chat_id: str,
    notif: Notification,
) -> bool:
    """Send Telegram alert if TELEGRAM_BOT_TOKEN is configured; degrade gracefully otherwise (NFR-20)."""
    if delivery.attempts >= MAX_TELEGRAM_ATTEMPTS:
        return False

    delivery.attempts += 1

    # RPT-06: Format Telegram alert with notification type badge, message, and direct PWA deep link
    base_url = getattr(settings, "FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")
    badge = notif.notification_type.replace("_", " ").title()
    text_lines = [f"[AAU Campus Q&A · {badge}]", notif.message]
    if notif.link_url:
        full_link = notif.link_url if notif.link_url.startswith("http") else f"{base_url}{notif.link_url}"
        text_lines.append(f"Open: {full_link}")

    ok, err_msg = send_telegram_message(chat_id, "\n".join(text_lines))
    if ok:
        delivery.status = DeliveryStatus.SENT
        delivery.sent_at = timezone.now()
        delivery.last_error = None
        delivery.save(update_fields=["status", "attempts", "sent_at", "last_error"])
        return True

    delivery.status = DeliveryStatus.FAILED
    delivery.last_error = err_msg
    if err_msg and "not configured" not in err_msg:
        logger.warning("Telegram delivery failed for notif %s: %s", notif.notification_id, err_msg)
    delivery.save(update_fields=["status", "attempts", "last_error"])
    return False


def get_anti_abuse_summary() -> dict:
    """RPT-04 / FR-21: Return uncounted 48h votes and suspicious mutual voting pairs."""
    uncounted_votes = (
        Vote.objects.filter(is_counted=False)
        .select_related("user", "answer__question")
        .order_by("-created_at")[:50]
    )
    uncounted_list = [
        {
            "vote_id": v.vote_id,
            "voter_id": v.user_id,
            "voter_name": v.user.full_name,
            "voter_email": v.user.email,
            "answer_id": v.answer_id,
            "question_id": v.answer.question_id,
            "vote_type": v.vote_type,
            "created_at": v.created_at.isoformat(),
        }
        for v in uncounted_votes
    ]

    # Coordinated / repeated voting patterns: same voter voting on same author >= 3 times
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT v.user_id, u1.full_name, a.user_id, u2.full_name, COUNT(*) AS vote_count
            FROM vote v
            JOIN answer a ON a.answer_id = v.answer_id
            JOIN app_user u1 ON u1.user_id = v.user_id
            JOIN app_user u2 ON u2.user_id = a.user_id
            WHERE v.user_id <> a.user_id
            GROUP BY v.user_id, u1.full_name, a.user_id, u2.full_name
            HAVING COUNT(*) >= 3
            ORDER BY vote_count DESC
            LIMIT 25;
            """
        )
        suspicious_pairs = [
            {
                "voter_id": r[0],
                "voter_name": r[1],
                "target_author_id": r[2],
                "target_author_name": r[3],
                "vote_count": int(r[4]),
            }
            for r in cursor.fetchall()
        ]

    return {
        "uncounted_48h_votes": uncounted_list,
        "suspicious_voting_pairs": suspicious_pairs,
    }
