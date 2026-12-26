"""Comprehensive E2E verification for Phase 7: FRM-08 CSV FAQ Bulk Import & RPT-05 Analytics/Health."""
import io
import os
import sys
import uuid
from datetime import timedelta
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Sum
from django.test.utils import setup_test_environment
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.auth import issue_auth_token
from apps.accounts.models import AccountStatus, AppUser, UserRole
from apps.core.models import AuditLog, Department
from apps.qa.models import Answer, Question, QuestionFollow, QuestionTag
from apps.reputation.models import ReputationLog, Verification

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
    dept_is = Department.objects.get(department_code="IS")
    created_users = []
    created_depts = []
    created_qids = []

    try:
        dept_other = Department.objects.create(
            department_code=f"P7{tag[:4].upper()}",
            department_name=f"Phase 7 Temp Dept {tag}",
        )
        created_depts.append(dept_other.department_id)

        student = AppUser.objects.create(
            email=f"p7s-{tag}@aau.edu.et",
            full_name=f"P7 Student {tag}",
            password_hash="x",
            role=UserRole.STUDENT,
            account_status=AccountStatus.ACTIVE,
            year_level="3RD",
            is_email_verified=True,
            department=dept_is,
        )
        dept_admin_other = AppUser.objects.create(
            email=f"p7da-{tag}@aau.edu.et",
            full_name=f"P7 Dept Admin {tag}",
            password_hash="x",
            role=UserRole.DEPT_ADMIN,
            account_status=AccountStatus.ACTIVE,
            is_email_verified=True,
            department=dept_other,
        )
        sys_admin = AppUser.objects.create(
            email=f"p7adm-{tag}@aau.edu.et",
            full_name=f"P7 Sys Admin {tag}",
            password_hash="x",
            role=UserRole.SYSTEM_ADMIN,
            account_status=AccountStatus.ACTIVE,
            is_email_verified=True,
            department=dept_is,
        )
        created_users = [student, dept_admin_other, sys_admin]

        cs = client_for(student)
        cda = client_for(dept_admin_other)
        cadm = client_for(sys_admin)

        print("\n=== 1. FRM-08 CSV FAQ Bulk Import Validation & Permissions ===")
        check("Student blocked from template download (403)", cs.get("/api/v1/admin/faqs/template/").status_code == 403)
        r_tpl = cadm.get("/api/v1/admin/faqs/template/")
        check(
            "Admin downloads UTF-8 BOM CSV template",
            r_tpl.status_code == 200 and r_tpl.content.startswith(b"\xef\xbb\xbf") and "title,question_body,answer_body" in r_tpl.content.decode("utf-8-sig"),
        )

        check("Student blocked from bulk import (403)", cs.post("/api/v1/admin/faqs/import/").status_code == 403)
        check("Missing file rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {}, format="multipart").status_code == 400)

        txt_file = SimpleUploadedFile("bad.txt", b"title,question_body,answer_body\n", content_type="text/plain")
        check("Non-.csv extension rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {"file": txt_file}, format="multipart").status_code == 400)

        latin1_csv = SimpleUploadedFile("bad_enc.csv", b"title,question_body,answer_body\n\xff\xfeinvalid", content_type="text/csv")
        check("Non-UTF-8 bytes rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {"file": latin1_csv}, format="multipart").status_code == 400)

        missing_col = SimpleUploadedFile("cols.csv", b"title,wrongcol\nhello world test,some text", content_type="text/csv")
        check("Missing required CSV columns rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {"file": missing_col}, format="multipart").status_code == 400)

        sad_alias_csv = SimpleUploadedFile(
            "sad_alias.csv",
            "title,body,answer,department_code,course_code,tags\n\"SAD PDF header alias test row\",\"Testing body column alias from SAD p.62.\",\"Testing answer column alias with enough length for validation.\",IS,INFS1011,Registration".encode("utf-8"),
            content_type="text/csv",
        )
        r_alias = cadm.post("/api/v1/admin/faqs/import/", {"file": sad_alias_csv, "dry_run": "true"}, format="multipart")
        check("SAD PDF p.62 headers (body, answer) accepted", r_alias.status_code == 200 and r_alias.data["would_import_count"] == 1 and r_alias.data["error_count"] == 0, str(r_alias.data))

        big_rows = ["title,question_body,answer_body,tags"]
        for i in range(501):
            big_rows.append(f'"Bulk row title {i}","Body text for row {i}","Answer text with enough characters for row {i}","Registration"')
        over_500 = SimpleUploadedFile("501.csv", "\n".join(big_rows).encode("utf-8"), content_type="text/csv")
        check(">500 rows rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {"file": over_500}, format="multipart").status_code == 400)

        over_5mb = SimpleUploadedFile("huge.csv", b"title,question_body,answer_body\n" + b"a" * (5 * 1024 * 1024 + 50), content_type="text/csv")
        check(">5 MB CSV rejected (400)", cadm.post("/api/v1/admin/faqs/import/", {"file": over_5mb}, format="multipart").status_code == 400)

        # Dry run + actual import + duplicate skip + row error + Amharic + XSS strip + DEPT_ADMIN scoping
        future = (timezone.localdate() + timedelta(days=90)).isoformat()
        sample_csv = (
            "\ufefftitle,question_body,answer_body,department_code,course_code,tags,academic_year,semester,verified,review_due_date\n"
            f'"Phase 7 English FAQ {tag}","How do I test bulk import <script>evil()</script> safely?","Run dry_run first, verify counts, then commit the CSV upload cleanly.",IS,INFS1011,"Registration,Portal",2026/2027,I,true,{future}\n'
            f'"የምዕራፍ 7 አማርኛ ጥያቄ {tag}","በ UTF-8 CSV አማርኛ ፊደላት በትክክል ይገባሉ ወይ?","አዎ፣ በ UTF-8 ሲቀመጥ የአማርኛ ጥያቄና መልስ በትክክል ይገባል እና በፍለጋ ይታያል።",IS,,"AddDrop",2026/2027,I,true,{future}\n'
            f'"Phase 7 English FAQ {tag}","Duplicate row inside same upload","This duplicate answer has plenty of characters to pass length checks.",IS,INFS1011,"Registration",2026/2027,I,false,\n'
            '"Short","Body","Too short",IS,,"Portal",2026/2027,I,false,\n'
        ).encode("utf-8")

        f_dry = SimpleUploadedFile("test_dry.csv", sample_csv, content_type="text/csv")
        r_dry = cadm.post("/api/v1/admin/faqs/import/", {"file": f_dry, "dry_run": "true"}, format="multipart")
        check("Dry run returns 200", r_dry.status_code == 200, str(r_dry.data))
        check("Dry run counts: 4 total, 2 ready, 1 dup, 1 error", r_dry.data["total_rows"] == 4 and r_dry.data["would_import_count"] == 2 and r_dry.data["skipped_duplicates"] == 1 and r_dry.data["error_count"] == 1, str(r_dry.data))
        check("Dry run wrote zero questions to DB", Question.objects.filter(title__contains=tag).count() == 0)

        # DEPT_ADMIN from other dept cannot import into IS
        f_scope = SimpleUploadedFile("scope.csv", sample_csv, content_type="text/csv")
        r_scope = cda.post("/api/v1/admin/faqs/import/", {"file": f_scope, "dry_run": "true"}, format="multipart")
        check("DEPT_ADMIN cross-dept rows flagged as errors", r_scope.status_code == 200 and r_scope.data["would_import_count"] == 0 and r_scope.data["error_count"] == 4, str(r_scope.data))

        # Real import
        f_real = SimpleUploadedFile("test_real.csv", sample_csv, content_type="text/csv")
        r_real = cadm.post("/api/v1/admin/faqs/import/", {"file": f_real, "dry_run": "false"}, format="multipart")
        check("Real import returns 201", r_real.status_code == 201, str(r_real.data))
        check("Real import counts: 2 imported, 1 dup, 1 error", r_real.data["imported_count"] == 2 and r_real.data["skipped_duplicates"] == 1 and r_real.data["error_count"] == 1, str(r_real.data))

        imported_qs = list(Question.objects.filter(title__contains=tag))
        created_qids = [q.question_id for q in imported_qs]
        check("2 questions actually persisted (EN + AM)", len(imported_qs) == 2)
        eng_q = next((q for q in imported_qs if "Phase 7 English" in q.title), None)
        check("XSS script stripped during CSV import", eng_q is not None and "<script" not in eng_q.body_markdown.lower())
        check("Imported answers marked accepted & VERIFIED", eng_q is not None and Answer.objects.filter(question=eng_q, is_accepted=True).exists() and Verification.objects.filter(answer__question=eng_q, status="VERIFIED").exists())

        # Re-upload is idempotent (skips both already-imported rows)
        f_re = SimpleUploadedFile("test_re.csv", sample_csv, content_type="text/csv")
        r_re = cadm.post("/api/v1/admin/faqs/import/", {"file": f_re, "dry_run": "false"}, format="multipart")
        check("Re-upload skips all existing duplicates idempotently", r_re.data["imported_count"] == 0 and r_re.data["skipped_duplicates"] == 3, str(r_re.data))
        check("Audit log recorded FAQ_BULK_IMPORT", AuditLog.objects.filter(action="FAQ_BULK_IMPORT", actor_id=sys_admin.user_id).exists())

        # Pilot 100+ FAQ CSV file validation
        pilot_csv_path = Path(__file__).resolve().parent.parent / "sql" / "pilot_faqs_100.csv"
        check("sql/pilot_faqs_100.csv exists", pilot_csv_path.exists())
        if pilot_csv_path.exists():
            f_pilot = SimpleUploadedFile("pilot_faqs_100.csv", pilot_csv_path.read_bytes(), content_type="text/csv")
            r_pilot = cadm.post("/api/v1/admin/faqs/import/", {"file": f_pilot, "dry_run": "true"}, format="multipart")
            check(
                "Pilot FAQ CSV has >= 100 valid rows and 0 errors",
                r_pilot.status_code == 200 and r_pilot.data["total_rows"] >= 100 and r_pilot.data["error_count"] == 0,
                str(r_pilot.data)[:400],
            )
            print(f"    -> pilot_faqs_100.csv: {r_pilot.data['total_rows']} rows, {r_pilot.data['would_import_count']} ready, {r_pilot.data['skipped_duplicates']} dups, {r_pilot.data['error_count']} errors")

        print("\n=== 2. RPT-05 Analytics & System Health Dashboard ===")
        check("Student blocked from analytics (403)", cs.get("/api/v1/admin/analytics/").status_code == 403)

        r_an = cadm.get("/api/v1/admin/analytics/")
        check("SYSTEM_ADMIN gets global analytics (200)", r_an.status_code == 200 and r_an.data["scope"] == "GLOBAL", str(r_an.data)[:200])
        ov = r_an.data["overview"]
        sh = r_an.data["system_health"]
        check("Overview includes key KPIs", all(k in ov for k in ("total_questions", "total_answers", "accepted_rate_pct", "verified_answers", "active_users", "pending_flags")))
        check("System health reports connected PG + 3 extensions", sh["database_status"] == "connected" and set(sh["extensions"]) >= {"vector", "pg_trgm", "pgcrypto"}, str(sh))
        check("Activity trend has 14 days by default", len(r_an.data["activity_trend"]) == 14, str(len(r_an.data["activity_trend"])))
        check("Top tags and courses populated", len(r_an.data["top_tags"]) >= 1 and len(r_an.data["top_courses"]) >= 1)

        # DEPT_ADMIN sees scoped analytics only
        r_da = cda.get("/api/v1/admin/analytics/")
        check("DEPT_ADMIN gets department-scoped analytics (0 questions in temp dept)", r_da.status_code == 200 and r_da.data["scope"].startswith("DEPARTMENT:") and r_da.data["overview"]["total_questions"] == 0, str(r_da.data["overview"]))

        # Date range filter
        tomorrow = (timezone.localdate() + timedelta(days=2)).isoformat()
        r_fut = cadm.get(f"/api/v1/admin/analytics/?date_from={tomorrow}")
        check("Future date_from filter yields 0 questions", r_fut.status_code == 200 and r_fut.data["overview"]["total_questions"] == 0)

        # CSV export
        check("Student blocked from analytics export (403)", cs.get("/api/v1/admin/analytics/export/").status_code == 403)
        r_exp = cadm.get("/api/v1/admin/analytics/export/")
        check(
            "Analytics CSV export returns UTF-8 BOM & sections",
            r_exp.status_code == 200 and r_exp.content.startswith(b"\xef\xbb\xbf") and "attachment" in r_exp.get("Content-Disposition", "") and "accepted_rate_pct" in r_exp.content.decode("utf-8-sig"),
        )

    finally:
        if created_qids:
            Verification.objects.filter(answer__question_id__in=created_qids).delete()
            QuestionFollow.objects.filter(question_id__in=created_qids).delete()
            QuestionTag.objects.filter(question_id__in=created_qids).delete()
            Question.objects.filter(question_id__in=created_qids).delete()
        if created_users:
            uids = [u.user_id for u in created_users]
            AuditLog.objects.filter(actor_id__in=uids).delete()
            ReputationLog.objects.filter(user_id__in=uids).delete()
            AppUser.objects.filter(user_id__in=uids).delete()
        if created_depts:
            Department.objects.filter(department_id__in=created_depts).delete()

    # Confirm DB reputation consistency untouched
    mismatches = 0
    for u in AppUser.objects.all():
        log_sum = int(ReputationLog.objects.filter(user=u).aggregate(s=Sum("points_change"))["s"] or 0)
        if u.reputation_points != log_sum:
            mismatches += 1
    check("Post-test reputation_points invariant intact", mismatches == 0, f"{mismatches} mismatches")

    print(f"\nPhase 7 verification: {PASSED} passed, {FAILED} failed.")
    sys.exit(0 if FAILED == 0 else 1)


if __name__ == "__main__":
    main()
