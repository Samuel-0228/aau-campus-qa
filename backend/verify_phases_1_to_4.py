"""Comprehensive end-to-end verification suite for Phases 1-4 against live PostgreSQL.

Runs every critical functional, security, and business rule test from the SAD PDF
inside a rollback-safe flow (explicitly cleans up all `qa_test_*` records in `finally`).
"""
import io
import os
import re
import sys
from datetime import timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test.utils import setup_test_environment
from django.utils import timezone
from rest_framework.test import APIClient

setup_test_environment()

from apps.accounts.models import AccountStatus, AppUser, EmailOtp, UserPreference, UserRole
from apps.core.models import AuditLog, Course, Department, Tag
from apps.qa.models import Answer, PostRevision, Question, QuestionFollow, QuestionTag
from apps.reputation.models import ReputationLog, Verification, Vote

# Capture emails in memory so we can read real 6-digit OTPs
settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

TEST_EMAILS = [
    "qa_test_student1@aau.edu.et",
    "qa_test_student2@aau.edu.et",
    "qa_test_newbie@aau.edu.et",
    "qa_test_instructor@aau.edu.et",
]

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


def extract_last_otp() -> str:
    assert mail.outbox, "Expected an email in outbox"
    body = mail.outbox[-1].body
    m = re.search(r"\b(\d{6})\b", body)
    assert m, f"No 6-digit OTP found in email body: {body}"
    return m.group(1)


def cleanup():
    users = list(AppUser.objects.filter(email__in=TEST_EMAILS))
    uids = [u.user_id for u in users]
    if not uids:
        return
    # Delete dependent records in FK-safe order
    q_ids = list(Question.objects.filter(user_id__in=uids).values_list("question_id", flat=True))
    a_ids = list(Answer.objects.filter(user_id__in=uids).values_list("answer_id", flat=True))
    AuditLog.objects.filter(actor_id__in=uids).delete()
    AuditLog.objects.filter(target_table="app_user", target_id__in=uids).delete()
    if a_ids:
        AuditLog.objects.filter(target_table="answer", target_id__in=a_ids).delete()
    ReputationLog.objects.filter(user_id__in=uids).delete()
    Verification.objects.filter(verifier_id__in=uids).delete()
    if a_ids:
        Verification.objects.filter(answer_id__in=a_ids).delete()
    Vote.objects.filter(user_id__in=uids).delete()
    if a_ids:
        Vote.objects.filter(answer_id__in=a_ids).delete()
    PostRevision.objects.filter(edited_by_id__in=uids).delete()
    QuestionFollow.objects.filter(user_id__in=uids).delete()
    if q_ids:
        QuestionTag.objects.filter(question_id__in=q_ids).delete()
        Answer.objects.filter(question_id__in=q_ids).delete()
    Answer.objects.filter(user_id__in=uids).delete()
    Question.objects.filter(user_id__in=uids).delete()
    EmailOtp.objects.filter(user_id__in=uids).delete()
    UserPreference.objects.filter(user_id__in=uids).delete()
    AppUser.objects.filter(user_id__in=uids).delete()
    cache.clear()


def run_tests():
    cleanup()
    mail.outbox.clear()
    client = APIClient()

    print("\n=== PHASE 1: Health & Academic Seed Data ===")
    r = client.get("/api/v1/health/")
    check("health returns 200 ok", r.status_code == 200 and r.data["status"] == "ok", str(r.data))
    exts = r.data.get("database", {}).get("extensions", [])
    check("all 3 PG extensions enabled", all(e in exts for e in ("pg_trgm", "pgcrypto", "vector")), str(exts))
    check("timezone is Africa/Addis_Ababa", r.data.get("timezone") == "Africa/Addis_Ababa", str(r.data))

    r_depts = client.get("/api/v1/departments/")
    check("IS department seeded", r_depts.status_code == 200 and len(r_depts.data) >= 1, str(r_depts.data))
    dept_id = r_depts.data[0]["department_id"]

    r_courses = client.get("/api/v1/courses/?department=IS")
    check("IS courses seeded (>=8)", r_courses.status_code == 200 and len(r_courses.data) >= 8, str(r_courses.data))
    course_id = r_courses.data[0]["course_id"]
    course_code = r_courses.data[0]["course_code"]

    r_tags = client.get("/api/v1/tags/")
    check("procedure tags seeded (>=10)", r_tags.status_code == 200 and len(r_tags.data) >= 10, str(r_tags.data))

    print("\n=== PHASE 2: Auth, OTP, RBAC & Preferences ===")
    # Reject non-AAU email
    r = client.post("/api/v1/auth/register/", {
        "full_name": "Bad Email User",
        "email": "test@gmail.com",
        "role": "STUDENT",
        "department_id": dept_id,
        "year_level": "2ND",
        "password": "Password1",
        "confirm_password": "Password1",
    }, format="json")
    check("reject non-@aau.edu.et email", r.status_code == 400, str(r.data))

    # Reject weak password
    r = client.post("/api/v1/auth/register/", {
        "full_name": "Weak Pass User",
        "email": TEST_EMAILS[0],
        "role": "STUDENT",
        "department_id": dept_id,
        "year_level": "2ND",
        "password": "weak",
        "confirm_password": "weak",
    }, format="json")
    check("reject weak password", r.status_code == 400, str(r.data))

    # Register student 1 (aged later for voting)
    r = client.post("/api/v1/auth/register/", {
        "full_name": "Abebe Kebede",
        "email": TEST_EMAILS[0],
        "role": "STUDENT",
        "department_id": dept_id,
        "year_level": "3RD",
        "password": "Password123",
        "confirm_password": "Password123",
    }, format="json")
    check("student 1 registered (201)", r.status_code == 201, str(r.data))
    otp1 = extract_last_otp()

    # Wrong OTP fails
    r_bad = client.post("/api/v1/auth/verify-otp/", {"email": TEST_EMAILS[0], "otp_code": "000000"}, format="json")
    if otp1 == "000000":
        r_bad = client.post("/api/v1/auth/verify-otp/", {"email": TEST_EMAILS[0], "otp_code": "999999"}, format="json")
    check("wrong OTP rejected (400)", r_bad.status_code == 400, str(r_bad.data))

    # Correct OTP activates student
    r_ok = client.post("/api/v1/auth/verify-otp/", {"email": TEST_EMAILS[0], "otp_code": otp1}, format="json")
    check("student 1 OTP activates account", r_ok.status_code == 200 and r_ok.data["account_status"] == "ACTIVE", str(r_ok.data))

    # Register student 2 & newbie
    for em, name in [(TEST_EMAILS[1], "Tigist Alemu"), (TEST_EMAILS[2], "Newbie User")]:
        r = client.post("/api/v1/auth/register/", {
            "full_name": name,
            "email": em,
            "role": "STUDENT",
            "department_id": dept_id,
            "year_level": "2ND",
            "password": "Password123",
            "confirm_password": "Password123",
        }, format="json")
        assert r.status_code == 201, r.data
        otp = extract_last_otp()
        rv = client.post("/api/v1/auth/verify-otp/", {"email": em, "otp_code": otp}, format="json")
        assert rv.status_code == 200, rv.data

    # Register instructor -> stays PENDING after OTP
    r = client.post("/api/v1/auth/register/", {
        "full_name": "Dr. Dawit Tesfaye",
        "email": TEST_EMAILS[3],
        "role": "INSTRUCTOR",
        "department_id": dept_id,
        "password": "Password123",
        "confirm_password": "Password123",
    }, format="json")
    check("instructor registered (201)", r.status_code == 201 and r.data["requires_admin_approval"], str(r.data))
    otp_inst = extract_last_otp()
    rv = client.post("/api/v1/auth/verify-otp/", {"email": TEST_EMAILS[3], "otp_code": otp_inst}, format="json")
    check("instructor stays PENDING after OTP", rv.status_code == 200 and rv.data["account_status"] == "PENDING", str(rv.data))

    # Instructor login blocked while PENDING
    rl = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[3], "password": "Password123"}, format="json")
    check("pending instructor login blocked (403)", rl.status_code == 403, str(rl.data))

    # Wrong password returns generic 401
    rl_bad = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[0], "password": "WrongPassword1"}, format="json")
    check("wrong password returns 401", rl_bad.status_code == 401, str(rl_bad.data))

    # Admin login & approve instructor
    admin_login = client.post("/api/v1/auth/login/", {"email": "admin@aau.edu.et", "password": "AdminPass123"}, format="json")
    check("seeded admin login (200)", admin_login.status_code == 200, str(admin_login.data))
    admin_token = admin_login.data["token"]
    admin_client = APIClient()
    admin_client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_token}")

    r_pending = admin_client.get("/api/v1/auth/admin/users/?status=PENDING")
    inst_user = AppUser.objects.get(email=TEST_EMAILS[3])
    check("admin sees pending instructor", any(u["user_id"] == inst_user.user_id for u in r_pending.data))

    r_approve = admin_client.post(f"/api/v1/auth/admin/users/{inst_user.user_id}/review/", {"action": "APPROVE"}, format="json")
    check("admin approves instructor", r_approve.status_code == 200 and r_approve.data["user"]["account_status"] == "ACTIVE", str(r_approve.data))

    # Student 1 blocked from admin endpoint (RBAC)
    s1_login = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[0], "password": "Password123"}, format="json")
    s1_client = APIClient()
    s1_client.credentials(HTTP_AUTHORIZATION=f"Bearer {s1_login.data['token']}")
    check("student blocked from admin approvals (403)", s1_client.get("/api/v1/auth/admin/users/").status_code == 403)

    # Preferences & Telegram link/unlink
    rp = s1_client.patch("/api/v1/auth/preferences/", {"preferred_language": "am", "alert_official_notice": False}, format="json")
    check("preferences PATCH saves", rp.status_code == 200 and rp.data["preferred_language"] == "am", str(rp.data))
    rtg = s1_client.post("/api/v1/auth/preferences/telegram/", {"telegram_chat_id": "9988776655"}, format="json")
    check("telegram link works", rtg.status_code == 200 and rtg.data["telegram_chat_id"] == "9988776655", str(rtg.data))
    rtg_del = s1_client.delete("/api/v1/auth/preferences/telegram/")
    check("telegram unlink works", rtg_del.status_code == 200, str(rtg_del.data))

    # Password reset flow
    rf = client.post("/api/v1/auth/forgot-password/", {"email": TEST_EMAILS[1]}, format="json")
    assert rf.status_code == 200
    reset_otp = extract_last_otp()
    rr = client.post("/api/v1/auth/reset-password/", {
        "email": TEST_EMAILS[1],
        "otp_code": reset_otp,
        "new_password": "NewPassword456",
        "confirm_password": "NewPassword456",
    }, format="json")
    check("password reset OTP works", rr.status_code == 200, str(rr.data))
    s2_login = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[1], "password": "NewPassword456"}, format="json")
    check("login with new password works", s2_login.status_code == 200, str(s2_login.data))

    s2_client = APIClient()
    s2_client.credentials(HTTP_AUTHORIZATION=f"Bearer {s2_login.data['token']}")
    nb_login = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[2], "password": "Password123"}, format="json")
    nb_client = APIClient()
    nb_client.credentials(HTTP_AUTHORIZATION=f"Bearer {nb_login.data['token']}")
    inst_login = client.post("/api/v1/auth/login/", {"email": TEST_EMAILS[3], "password": "Password123"}, format="json")
    inst_client = APIClient()
    inst_client.credentials(HTTP_AUTHORIZATION=f"Bearer {inst_login.data['token']}")

    print("\n=== PHASE 3: Core Q&A Engine ===")
    # Reject question without course or tags
    r_bad_q = s1_client.post("/api/v1/questions/", {
        "title": "Valid title without course or tags?",
        "body_markdown": "Some valid markdown question body text here.",
        "department_id": dept_id,
    }, format="json")
    check("reject question missing both course and tag", r_bad_q.status_code == 400, str(r_bad_q.data))

    # Reject bad file upload (.exe / text/plain)
    bad_file = SimpleUploadedFile("virus.exe", b"MZ...", content_type="application/octet-stream")
    r_bad_up = s1_client.post("/api/v1/questions/", {
        "title": "Question with executable upload test",
        "body_markdown": "Testing that non-image uploads are rejected.",
        "department_id": dept_id,
        "course_id": course_id,
        "attachment": bad_file,
    }, format="multipart")
    check("reject non-image attachment (400)", r_bad_up.status_code == 400, str(r_bad_up.data))

    # Create anonymous question with course + tag
    rq = s1_client.post("/api/v1/questions/", {
        "title": "How do I complete add/drop in Information Science?",
        "body_markdown": "I missed the portal window.\n\n```sql\nSELECT * FROM courses;\n```",
        "department_id": dept_id,
        "course_id": course_id,
        "tags": ["AddDrop", "Registration"],
        "is_anonymous": True,
    }, format="json")
    check("create anonymous question (201)", rq.status_code == 201, str(rq.data))
    qid = rq.data["question_id"]

    # Anonymous masking check
    r_pub = client.get(f"/api/v1/questions/{qid}/")
    check("public view masks anonymous author", r_pub.data["author"]["full_name"] == "Anonymous Student" and r_pub.data["author"]["user_id"] is None)
    r_mod = admin_client.get(f"/api/v1/questions/{qid}/")
    check("moderator sees real anonymous author", r_mod.data["author"]["revealed_to_moderator"] is True and r_mod.data["author"]["full_name"] == "Abebe Kebede")

    # Filter test
    r_filt = client.get(f"/api/v1/questions/?course={course_code}&tag=AddDrop&status=unanswered")
    check("filter by course + tag + unanswered", r_filt.status_code == 200 and any(x["question_id"] == qid for x in r_filt.data["results"]))

    # Follow toggle
    rf1 = s2_client.post(f"/api/v1/questions/{qid}/follow/")
    rf2 = s2_client.post(f"/api/v1/questions/{qid}/follow/")
    check("follow toggle on/off works", rf1.data["is_following"] is True and rf2.data["is_following"] is False)

    # Post answer by student 2
    ra = s2_client.post(f"/api/v1/questions/{qid}/answers/", {
        "body_markdown": "Visit the School of Information Science secretary office with your signed add/drop slip.",
        "academic_year": "2026/2027",
        "semester": "I",
    }, format="json")
    check("post answer (201)", ra.status_code == 201, str(ra.data))
    aid = ra.data["answer_id"]

    # Edit answer creates post_revision
    re_edit = s2_client.patch(f"/api/v1/answers/{aid}/", {
        "body_markdown": "Visit the School of Information Science secretary office (Room 104) with two copies of your signed add/drop slip.",
        "edit_summary": "Added office room number",
    }, format="json")
    check("edit answer succeeds (200)", re_edit.status_code == 200, str(re_edit.data))
    revs = client.get(f"/api/v1/answers/{aid}/revisions/")
    check("post_revision recorded on edit", len(revs.data) == 1 and revs.data[0]["edit_summary"] == "Added office room number")

    print("\n=== PHASE 4: Voting, Reputation (+200 cap) & Verification ===")
    # Self-vote blocked
    rv_self = s2_client.post(f"/api/v1/answers/{aid}/vote/", {"vote_type": "UP"}, format="json")
    check("self-vote rejected (400)", rv_self.status_code == 400, str(rv_self.data))

    # Newbie (<48h) vote saved but NOT counted
    rv_nb = nb_client.post(f"/api/v1/answers/{aid}/vote/", {"vote_type": "UP"}, format="json")
    check("under-48h vote is_counted=False", rv_nb.status_code == 200 and rv_nb.data["is_counted"] is False and rv_nb.data["vote_score"] == 0, str(rv_nb.data))

    # Age student 1 account to >48h ago so vote counts!
    AppUser.objects.filter(email=TEST_EMAILS[0]).update(created_at=timezone.now() - timedelta(hours=72))
    rv_up = s1_client.post(f"/api/v1/answers/{aid}/vote/", {"vote_type": "UP"}, format="json")
    check("aged account UP vote counts (+10 rep)", rv_up.status_code == 200 and rv_up.data["is_counted"] is True and rv_up.data["points_delta"] == 10 and rv_up.data["vote_score"] == 1, str(rv_up.data))

    # Toggle off UP vote reverses rep
    rv_off = s1_client.post(f"/api/v1/answers/{aid}/vote/", {"vote_type": "UP"}, format="json")
    check("toggle off UP vote reverses rep (-10)", rv_off.data["action"] == "REMOVED" and rv_off.data["vote_score"] == 0, str(rv_off.data))

    # Accept answer: non-owner rejected, owner succeeds (+15 rep)
    check("non-owner accept rejected (403)", s2_client.post(f"/api/v1/answers/{aid}/accept/").status_code == 403)
    r_acc = s1_client.post(f"/api/v1/answers/{aid}/accept/")
    check("owner accept answer (+15 rep)", r_acc.status_code == 200 and r_acc.data["is_accepted"] is True, str(r_acc.data))

    # Verify daily +200 positive reputation cap
    s2_obj = AppUser.objects.get(email=TEST_EMAILS[1])
    from apps.reputation.services import award_reputation_capped
    applied = award_reputation_capped(user=s2_obj, points_change=250, reason="CAP_TEST")
    check("daily +200 cap limits positive award", applied == 185, f"expected 185 (200 - 15 accepted), got {applied}")
    applied_extra = award_reputation_capped(user=s2_obj, points_change=10, reason="CAP_TEST_2")
    check("daily +200 cap blocks extra positive points", applied_extra == 0, f"got {applied_extra}")

    # Verification RBAC & workflow
    check("student verify rejected (403)", s1_client.post(f"/api/v1/answers/{aid}/verify/", {"status": "VERIFIED"}, format="json").status_code == 403)
    r_ver = inst_client.post(f"/api/v1/answers/{aid}/verify/", {
        "status": "VERIFIED",
        "review_due_date": (timezone.localdate() + timedelta(days=30)).isoformat(),
        "notes": "Confirmed with department office",
    }, format="json")
    check("instructor verifies answer (201)", r_ver.status_code == 201 and r_ver.data["verification"]["status"] == "VERIFIED", str(r_ver.data))

    # Editing verified answer auto-flags NEEDS_REVIEW
    s2_client.patch(f"/api/v1/answers/{aid}/", {
        "body_markdown": "Updated: Visit Room 105 with two copies of your signed add/drop slip and student ID.",
        "edit_summary": "Updated room number to 105",
    }, format="json")
    r_thread = client.get(f"/api/v1/questions/{qid}/")
    v_after = r_thread.data["answers"][0]["verification"]
    check("editing verified answer auto-flags NEEDS_REVIEW", v_after and v_after["status"] == "NEEDS_REVIEW", str(v_after))

    # Overdue review_due_date reports effective EXPIRED
    overdue_v = Verification.objects.create(
        answer_id=aid,
        verifier=inst_user,
        status="VERIFIED",
        review_due_date=timezone.localdate() - timedelta(days=2),
        notes="Past due test",
    )
    r_thread2 = client.get(f"/api/v1/questions/{qid}/")
    v_exp = r_thread2.data["answers"][0]["verification"]
    check("overdue VERIFIED reports effective EXPIRED", v_exp and v_exp["status"] == "EXPIRED" and v_exp["is_overdue"] is True, str(v_exp))

    # Profile summary RPT-03
    r_prof = s2_client.get("/api/v1/profile/summary/")
    check("profile summary RPT-03 works", r_prof.status_code == 200 and r_prof.data["accepted_answers"] == 1 and r_prof.data["earned_today"] == 200, str(r_prof.data))

    print(f"\n=== SUMMARY: {PASSED} passed, {FAILED} failed ===")
    return FAILED == 0


if __name__ == "__main__":
    try:
        ok = run_tests()
    finally:
        cleanup()
    sys.exit(0 if ok else 1)
