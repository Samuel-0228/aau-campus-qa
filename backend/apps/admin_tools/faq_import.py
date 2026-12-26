"""CSV FAQ Bulk Import service (FRM-08: UTF-8, <= 5 MB, <= 500 rows, idempotent)."""
import csv
import io
import re
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import AppUser, UserRole
from apps.core.models import Course, Department, Tag, record_audit
from apps.qa.helpers import build_search_text, sanitize_markdown_text
from apps.qa.models import Answer, Question, QuestionFollow, QuestionStatus, QuestionTag, SemesterType
from apps.reputation.models import Verification, VerificationStatus
from apps.search.service import save_question_embedding

MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_CSV_ROWS = 500
REQUIRED_COLUMNS = ("title", "question_body", "answer_body")
SAMPLE_TEMPLATE_HEADERS = [
    "title",
    "question_body",
    "answer_body",
    "department_code",
    "course_code",
    "tags",
    "academic_year",
    "semester",
    "verified",
    "review_due_date",
]

_ACADEMIC_YEAR_RE = re.compile(r"^\d{4}/\d{4}$")


class CsvValidationError(ValueError):
    """Raised when the uploaded CSV file fails file-level validation."""


def _parse_bool(raw: str) -> bool:
    return (raw or "").strip().lower() in ("true", "1", "yes", "y", "on")


def _parse_date(raw: str) -> tuple[date | None, str | None]:
    val = (raw or "").strip()
    if not val:
        return None, None
    try:
        return date.fromisoformat(val), None
    except ValueError:
        return None, f"Invalid review_due_date '{val}' (expected YYYY-MM-DD)."


def _decode_csv_bytes(raw_bytes: bytes) -> str:
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise CsvValidationError("CSV file exceeds the 5 MB maximum size limit.")
    if not raw_bytes or not raw_bytes.strip():
        raise CsvValidationError("CSV file is empty.")
    try:
        # utf-8-sig handles optional UTF-8 BOM from Excel exports cleanly
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvValidationError("CSV file must be UTF-8 encoded (for Amharic & English support).") from exc


def import_faqs_from_csv_bytes(
    *,
    raw_bytes: bytes,
    actor: AppUser,
    dry_run: bool = False,
    filename: str = "upload.csv",
) -> dict:
    """Validate and optionally import FAQ question/answer pairs from UTF-8 CSV bytes."""
    text = _decode_csv_bytes(raw_bytes)
    reader = csv.DictReader(io.StringIO(text, newline=""))

    if not reader.fieldnames:
        raise CsvValidationError("CSV file has no header row.")

    normalized_headers = [h.strip().lower() for h in reader.fieldnames if h is not None]
    # Accept both SAD PDF p.62 column names (body, answer) and extended names (question_body, answer_body)
    has_title = "title" in normalized_headers
    has_q_body = "question_body" in normalized_headers or "body" in normalized_headers
    has_a_body = "answer_body" in normalized_headers or "answer" in normalized_headers
    missing_cols = []
    if not has_title:
        missing_cols.append("title")
    if not has_q_body:
        missing_cols.append("body (or question_body)")
    if not has_a_body:
        missing_cols.append("answer (or answer_body)")
    if missing_cols:
        raise CsvValidationError(
            f"Missing required CSV column(s): {', '.join(missing_cols)}."
        )

    raw_rows = list(reader)
    if len(raw_rows) == 0:
        raise CsvValidationError("CSV file contains headers only and no data rows.")
    if len(raw_rows) > MAX_CSV_ROWS:
        raise CsvValidationError(
            f"CSV file contains {len(raw_rows)} rows; maximum allowed per upload is {MAX_CSV_ROWS}."
        )

    # Cache lookup tables to avoid per-row round-trips
    dept_map = {d.department_code.upper(): d for d in Department.objects.filter(is_active=True)}
    course_map = {
        c.course_code.upper(): c for c in Course.objects.select_related("department").all()
    }
    existing_titles = {
        t.strip().lower() for t in Question.objects.values_list("title", flat=True)
    }
    seen_in_batch: set[str] = set()

    imported_count = 0
    would_import_count = 0
    skipped_duplicates = 0
    errors: list[dict] = []
    preview: list[dict] = []
    imported_ids: list[int] = []

    today = timezone.localdate()
    default_review_due = today + timedelta(days=180)

    for idx, raw_row in enumerate(raw_rows, start=2):  # header is line 1
        row = {
            (k.strip().lower() if k else ""): (v.strip() if isinstance(v, str) else "")
            for k, v in raw_row.items()
        }

        title = row.get("title", "")
        question_body = sanitize_markdown_text(row.get("question_body") or row.get("body", ""))
        answer_body = sanitize_markdown_text(row.get("answer_body") or row.get("answer", ""))
        dept_code = row.get("department_code", "").upper()
        course_code = row.get("course_code", "").upper()
        tags_raw = row.get("tags", "")
        academic_year = row.get("academic_year", "")
        semester = row.get("semester", "").upper()
        is_verified = _parse_bool(row.get("verified", "false"))
        review_due_raw = row.get("review_due_date", "")

        row_errors: list[str] = []

        if not (10 <= len(title) <= 150):
            row_errors.append("Title must be between 10 and 150 characters.")
        if not question_body:
            row_errors.append("question_body is required.")
        elif len(question_body) > 5000:
            row_errors.append("question_body must be 5000 characters or fewer.")
        if not (15 <= len(answer_body) <= 8000):
            row_errors.append("answer_body must be between 15 and 8000 characters.")

        # Resolve department
        dept_obj = None
        if dept_code:
            dept_obj = dept_map.get(dept_code)
            if not dept_obj:
                row_errors.append(f"Unknown or inactive department_code '{dept_code}'.")
        else:
            dept_obj = dept_map.get(actor.department.department_code.upper()) or actor.department

        # Resolve course
        course_obj = None
        if course_code:
            course_obj = course_map.get(course_code)
            if not course_obj:
                row_errors.append(f"Unknown course_code '{course_code}'.")
            elif dept_obj and course_obj.department_id != dept_obj.department_id:
                row_errors.append(
                    f"Course '{course_code}' does not belong to department '{dept_obj.department_code}'."
                )

        # Department scoping for DEPT_ADMIN
        if (
            actor.role == UserRole.DEPT_ADMIN
            and dept_obj
            and dept_obj.department_id != actor.department_id
        ):
            row_errors.append(
                f"Department Admins can only import FAQs into their own department ({actor.department.department_code})."
            )

        # Tags parsing & rule: require course OR >= 1 tag (matching FRM-03)
        tags = []
        for t in tags_raw.replace(";", ",").split(","):
            cleaned_tag = t.strip().lstrip("#")[:50]
            if cleaned_tag and cleaned_tag not in tags:
                tags.append(cleaned_tag)
        if not course_obj and not tags:
            row_errors.append("Provide at least one course_code or tag.")

        if academic_year and not _ACADEMIC_YEAR_RE.match(academic_year):
            row_errors.append(f"Invalid academic_year '{academic_year}' (expected YYYY/YYYY).")
        if semester and semester not in SemesterType.values:
            row_errors.append(f"Invalid semester '{semester}' (expected I, II, or SUMMER).")

        review_due_date, date_err = _parse_date(review_due_raw)
        if date_err:
            row_errors.append(date_err)
        elif is_verified and review_due_date is None:
            review_due_date = default_review_due

        title_key = title.strip().lower()
        is_duplicate = bool(title_key) and (title_key in existing_titles or title_key in seen_in_batch)

        if row_errors:
            errors.append({"row": idx, "title": title[:80], "errors": row_errors})
            continue

        if is_duplicate:
            skipped_duplicates += 1
            if len(preview) < 15:
                preview.append(
                    {
                        "row": idx,
                        "title": title,
                        "course_code": course_obj.course_code if course_obj else None,
                        "tags": tags,
                        "status": "SKIPPED_DUPLICATE",
                    }
                )
            continue

        seen_in_batch.add(title_key)

        if dry_run:
            would_import_count += 1
            if len(preview) < 15:
                preview.append(
                    {
                        "row": idx,
                        "title": title,
                        "course_code": course_obj.course_code if course_obj else None,
                        "tags": tags,
                        "verified": is_verified,
                        "status": "READY",
                    }
                )
            continue

        with transaction.atomic():
            search_text = build_search_text(
                title,
                question_body,
                course_obj.course_code if course_obj else "",
                tags,
            )
            q = Question.objects.create(
                title=title,
                body_markdown=question_body,
                is_anonymous=False,
                status=QuestionStatus.OPEN,
                user=actor,
                department=dept_obj,
                course=course_obj,
                search_text=search_text,
            )
            for tag_name in tags:
                # Case-insensitive reuse of existing seeded tag names
                tag_obj = Tag.objects.filter(tag_name__iexact=tag_name).first()
                if not tag_obj:
                    tag_obj = Tag.objects.create(tag_name=tag_name)
                QuestionTag.objects.get_or_create(question=q, tag=tag_obj)

            QuestionFollow.objects.get_or_create(user=actor, question=q)

            ans = Answer.objects.create(
                question=q,
                user=actor,
                body_markdown=answer_body,
                academic_year=academic_year or None,
                semester=semester or None,
                is_accepted=True,
                rank_score=1.0000,
            )
            if is_verified:
                Verification.objects.create(
                    answer=ans,
                    verifier=actor,
                    status=VerificationStatus.VERIFIED,
                    review_due_date=review_due_date,
                    notes=f"Bulk FAQ import ({filename})"[:300],
                )

        # Graceful optional CPU embedding (outside atomic block so DB commit never rolls back)
        save_question_embedding(q.question_id, f"{q.title}\n{q.body_markdown}")

        existing_titles.add(title_key)
        imported_ids.append(q.question_id)
        imported_count += 1
        if len(preview) < 15:
            preview.append(
                {
                    "row": idx,
                    "title": title,
                    "question_id": q.question_id,
                    "course_code": course_obj.course_code if course_obj else None,
                    "tags": tags,
                    "verified": is_verified,
                    "status": "IMPORTED",
                }
            )

    if not dry_run:
        result_label = "COMPLETED" if not errors else ("PARTIAL" if imported_count > 0 else "FAILED")
        record_audit(
            action="FAQ_BULK_IMPORT",
            target_table="question",
            target_id=0,
            result=result_label,
            actor_id=actor.user_id,
            details={
                "filename": filename[:120],
                "total_rows": len(raw_rows),
                "imported_count": imported_count,
                "skipped_duplicates": skipped_duplicates,
                "error_count": len(errors),
            },
        )

    return {
        "dry_run": dry_run,
        "filename": filename,
        "total_rows": len(raw_rows),
        "imported_count": imported_count,
        "would_import_count": would_import_count,
        "skipped_duplicates": skipped_duplicates,
        "error_count": len(errors),
        "errors": errors[:100],
        "preview": preview,
        "imported_ids": imported_ids[:50],
    }


def build_sample_csv() -> str:
    """Return a UTF-8 BOM sample CSV template demonstrating English & Amharic rows."""
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(SAMPLE_TEMPLATE_HEADERS)
    writer.writerow(
        [
            "How do I register for courses on the AAU portal?",
            "What are the exact steps to complete semester course registration on portal.aau.edu.et?",
            "Log in to portal.aau.edu.et, open Registration -> Course Enrollment, select your semester courses, confirm your advisor approval, and save the printable registration slip.",
            "IS",
            "INFS1011",
            "Registration,Portal",
            "2026/2027",
            "I",
            "true",
            (timezone.localdate() + timedelta(days=180)).isoformat(),
        ]
    )
    writer.writerow(
        [
            "በአዲስ አበባ ዩኒቨርሲቲ አድ/ድሮፕ እንዴት ይደረጋል?",
            "የኮርስ መጨመር እና መቀነስ (Add/Drop) ሂደት በመስመር ላይ እና በክፍል ውስጥ እንዴት ነው?",
            "በመጀመሪያ በ portal.aau.edu.et ላይ የ Add/Drop ጥያቄዎን ያስገቡ፣ ከዚያም በአማካሪዎ እና በትምህርት ክፍል ኃላፊ ያጸድቁ። ቀነ-ገደቡ ከማለፉ በፊት ማረጋገጫ ቅጹን ያስቀምጡ።",
            "IS",
            "",
            "AddDrop,Registration",
            "2026/2027",
            "I",
            "true",
            (timezone.localdate() + timedelta(days=180)).isoformat(),
        ]
    )
    return buf.getvalue()
