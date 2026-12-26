"""End-to-end verification for Phase 6 (Notices, Moderation/Rollback, Anti-Abuse, Notifications, Telegram fallback)."""
import os
import sys
import uuid
from datetime import timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test.utils import setup_test_environment
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.auth import issue_auth_token
from apps.accounts.models import AccountStatus, AppUser, UserPreference, UserRole
from apps.community.models import ContentFlag, Notification, OfficialNotice, TelegramDelivery
from apps.core.models import AuditLog, Department
from apps.qa.models import Answer, PostRevision, Question, QuestionFollow

setup_test_environment()

PASSED = 0
FAILED = 0


def check(name: str, condition: bool, detail: str = ""):
    global PASSED, FAILED
    if condition:
        PASSED += 1
        print(f"  [PASS] {name}")
    else:
        FAILED += 1
        print(f"  [FAIL] {name} — {detail}")


def client_for(user: AppUser) -> APIClient:
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_auth_token(user)}")
    return c


def main():
    tag = uuid.uuid4().hex[:8]
    dept = Department.objects.first()
    created_users = []
    created_questions = []
    created_notices = []

    try:
        student_a = AppUser.objects.create(
            email=f"p6a-{tag}@aau.edu.et",
            full_name=f"P6 Student A {tag}",
            password_hash="x",
            role=UserRole.STUDENT,
            account_status=AccountStatus.ACTIVE,
            year_level="3RD",
            is_email_verified=True,
            department=dept,
        )
        student_b = AppUser.objects.create(
            email=f"p6b-{tag}@aau.edu.et",
            full_name=f"P6 Student B {tag}",
            password_hash="x",
            role=UserRole.STUDENT,
            account_status=AccountStatus.ACTIVE,
            year_level="3RD",
            is_email_verified=True,
            department=dept,
        )
        admin = AppUser.objects.create(
            email=f"p6adm-{tag}@aau.edu.et",
            full_name=f"P6 Admin {tag}",
            password_hash="x",
            role=UserRole.SYSTEM_ADMIN,
            account_status=AccountStatus.ACTIVE,
            is_email_verified=True,
            department=dept,
        )
        created_users = [student_a, student_b, admin]

        UserPreference.objects.create(
            user=student_a,
            alert_answer=True,
            alert_accepted_verified=True,
            alert_official_notice=True,
            telegram_chat_id="123456789",
        )
        UserPreference.objects.create(
            user=student_b,
            alert_answer=True,
            alert_accepted_verified=True,
            alert_official_notice=True,
        )

        ca = client_for(student_a)
        cb = client_for(student_b)
        cadm = client_for(admin)

        print("\n=== 1. Official Notices & Graceful Telegram Fallback ===")
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        r = cadm.post(
            "/api/v1/notices/",
            {
                "notice_type": "NOTICE",
                "title": f"Bad past notice {tag}",
                "content": "This notice should fail validation because expiry is past.",
                "scope_type": "DEPARTMENT",
                "department_id": dept.department_id,
                "expires_at": past,
            },
            format="json",
        )
        check("Past expiry rejected (400)", r.status_code == 400, f"got {r.status_code}: {r.data}")

        future = (timezone.localdate() + timedelta(days=14)).isoformat()
        r = cadm.post(
            "/api/v1/notices/",
            {
                "notice_type": "PROCEDURE_GUIDE",
                "title": f"Registration guide {tag}",
                "content": "Step 1: Open the portal. Step 2: Confirm courses.",
                "scope_type": "DEPARTMENT",
                "department_id": dept.department_id,
                "is_pinned": True,
                "send_telegram": True,
                "broadcast_notifications": True,
                "expires_at": future,
            },
            format="json",
        )
        check("Notice published (201)", r.status_code == 201, f"got {r.status_code}: {r.data}")
        notice_id = r.data["notice_id"]
        created_notices.append(notice_id)
        check("Recipients notified on publish", r.data.get("notified_count", 0) >= 2, str(r.data))

        tg_deliv = TelegramDelivery.objects.filter(notification__user=student_a).order_by("-delivery_id").first()
        check(
            "Telegram delivery recorded with graceful fallback",
            tg_deliv is not None and tg_deliv.status == "FAILED" and tg_deliv.attempts == 1,
            f"deliv={tg_deliv}",
        )

        r = ca.get("/api/v1/notices/")
        check("Public notices list includes published notice", any(n["notice_id"] == notice_id for n in r.data))

        r = ca.post("/api/v1/notices/", {"title": "Nope"}, format="json")
        check("Student cannot publish notice (403)", r.status_code == 403, f"got {r.status_code}")

        r = cadm.patch(f"/api/v1/notices/{notice_id}/", {"is_pinned": False}, format="json")
        check("Admin can unpin notice", r.status_code == 200 and r.data["is_pinned"] is False)

        print("\n=== 2. Q&A Notification Hooks & Read Controls ===")
        r = ca.post(
            "/api/v1/questions/",
            {
                "title": f"How do I register for courses {tag}?",
                "body_markdown": "Original body before edit for rollback testing.",
                "department_id": dept.department_id,
                "tags": ["registration"],
            },
            format="json",
        )
        check("Question created (201)", r.status_code == 201, f"got {r.status_code}")
        qid = r.data["question_id"]
        created_questions.append(qid)

        r = cb.post(
            f"/api/v1/questions/{qid}/answers/",
            {"body_markdown": "Go to portal.aau.edu.et and submit your add/drop form."},
            format="json",
        )
        check("Answer posted (201)", r.status_code == 201, f"got {r.status_code}")
        aid = r.data["answer_id"]

        has_ans_notif = Notification.objects.filter(
            user=student_a, notification_type="ANSWER", link_url=f"/questions/{qid}"
        ).exists()
        check("Follower notified on new answer", has_ans_notif)

        r = ca.post(f"/api/v1/answers/{aid}/accept/")
        check("Answer accepted (200)", r.status_code == 200)
        has_acc_notif = Notification.objects.filter(
            user=student_b, notification_type="ACCEPTED", link_url=f"/questions/{qid}"
        ).exists()
        check("Answer author notified on accept", has_acc_notif)

        r = cadm.post(f"/api/v1/answers/{aid}/verify/", {"status": "VERIFIED"}, format="json")
        check("Answer verified (201)", r.status_code == 201)
        has_ver_notif = Notification.objects.filter(
            user=student_b, notification_type="VERIFIED", link_url=f"/questions/{qid}"
        ).exists()
        check("Answer author notified on verify", has_ver_notif)

        r = ca.get("/api/v1/notifications/")
        check("Notifications list returns unread_count > 0", r.status_code == 200 and r.data["unread_count"] > 0)
        first_nid = r.data["results"][0]["notification_id"]
        r = ca.post(f"/api/v1/notifications/{first_nid}/read/")
        check("Mark single notification read", r.status_code == 200 and r.data["is_read"] is True)
        r = ca.post("/api/v1/notifications/read-all/")
        check("Mark all notifications read", r.status_code == 200)
        r = ca.get("/api/v1/notifications/")
        check("Unread count is now 0", r.data["unread_count"] == 0, str(r.data["unread_count"]))

        print("\n=== 3. Flagging, Rollback, CSV Export, Anti-Abuse & Recalc Rep ===")
        # Edit question so there is a PostRevision to roll back to
        r = ca.patch(
            f"/api/v1/questions/{qid}/",
            {
                "title": f"How do I register for courses {tag}?",
                "body_markdown": "Vandalized or inaccurate body text to roll back.",
                "edit_summary": "Bad edit",
            },
            format="json",
        )
        check("Question edited (revision saved)", r.status_code == 200)

        r = ca.post("/api/v1/flags/", {"question_id": qid, "reason": "SPAM"}, format="json")
        check("Self-flag rejected (400)", r.status_code == 400, f"got {r.status_code}")

        r = cb.post(
            "/api/v1/flags/",
            {"question_id": qid, "reason": "INACCURATE_PROCEDURE", "notes": "Needs rollback"},
            format="json",
        )
        check("Flag created (201)", r.status_code == 201, f"got {r.status_code}: {r.data}")
        flag_id = r.data["flag_id"]

        r = cb.post("/api/v1/flags/", {"question_id": qid, "reason": "SPAM"}, format="json")
        check("Duplicate pending flag rejected (409)", r.status_code == 409, f"got {r.status_code}")

        r = ca.get("/api/v1/moderation/flags/")
        check("Student cannot view moderation queue (403)", r.status_code == 403)

        r = cadm.get("/api/v1/moderation/flags/?status=PENDING")
        check("Admin sees pending flag with revisions", r.status_code == 200 and any(f["flag_id"] == flag_id and len(f["revisions"]) >= 1 for f in r.data))

        rev_id = [f for f in r.data if f["flag_id"] == flag_id][0]["revisions"][0]["revision_id"]
        r = cadm.post(
            f"/api/v1/moderation/flags/{flag_id}/review/",
            {"status": "ROLLED_BACK", "revision_id": rev_id, "resolution": "Restored accurate text"},
            format="json",
        )
        check("Flag rolled back (200)", r.status_code == 200 and r.data["status"] == "ROLLED_BACK", str(r.data))

        q_obj = Question.objects.get(pk=qid)
        check(
            "Question body restored to original",
            "Original body before edit" in q_obj.body_markdown,
            q_obj.body_markdown,
        )

        r = cadm.get("/api/v1/moderation/flags/export/")
        check(
            "CSV export returns text/csv with BOM and flag row",
            r.status_code == 200 and "text/csv" in r["Content-Type"] and "INACCURATE_PROCEDURE" in r.content.decode("utf-8-sig"),
        )

        r = cadm.get("/api/v1/moderation/anti-abuse/")
        check(
            "Anti-abuse endpoint returns expected keys",
            r.status_code == 200 and "uncounted_48h_votes" in r.data and "suspicious_voting_pairs" in r.data,
        )

        student_b.reputation_points = 999
        student_b.save(update_fields=["reputation_points"])
        r = cadm.post(f"/api/v1/moderation/users/{student_b.user_id}/recalculate-reputation/")
        check(
            "Recalculate reputation restores exact log sum (15)",
            r.status_code == 200 and r.data["recalculated_reputation"] == 15,
            str(r.data),
        )
    finally:
        # Clean up test records
        if created_notices:
            OfficialNotice.objects.filter(notice_id__in=created_notices).delete()
        if created_questions:
            ContentFlag.objects.filter(question_id__in=created_questions).delete()
            ContentFlag.objects.filter(answer__question_id__in=created_questions).delete()
            PostRevision.objects.filter(question_id__in=created_questions).delete()
            PostRevision.objects.filter(answer__question_id__in=created_questions).delete()
            QuestionFollow.objects.filter(question_id__in=created_questions).delete()
            Question.objects.filter(question_id__in=created_questions).delete()
        if created_users:
            uids = [u.user_id for u in created_users]
            from apps.reputation.models import ReputationLog
            ReputationLog.objects.filter(user_id__in=uids).delete()
            Notification.objects.filter(user_id__in=uids).delete()
            AuditLog.objects.filter(actor_id__in=uids).delete()
            UserPreference.objects.filter(user_id__in=uids).delete()
            AppUser.objects.filter(user_id__in=uids).delete()

    print(f"\nPhase 6 verification: {PASSED} passed, {FAILED} failed.")
    sys.exit(0 if FAILED == 0 else 1)


if __name__ == "__main__":
    main()
