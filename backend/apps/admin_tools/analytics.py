"""Analytics & System Health dashboard aggregation service (RPT-05)."""
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.db import connection
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone

from apps.accounts.models import AccountStatus, AppUser, UserRole
from apps.community.models import ContentFlag, DeliveryStatus, FlagStatus, OfficialNotice, TelegramDelivery
from apps.core.models import AuditLog, Course, Department, Tag
from apps.qa.models import Answer, Question, QuestionStatus
from apps.reputation.models import VerificationStatus
from apps.reputation.services import get_latest_verification_payload
from apps.search.service import is_semantic_available


def _parse_range_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw.strip())
    except ValueError:
        return None


def _aware_start(d: date) -> datetime:
    return timezone.make_aware(datetime.combine(d, time.min), timezone.get_current_timezone())


def _aware_end(d: date) -> datetime:
    return timezone.make_aware(datetime.combine(d, time.max), timezone.get_current_timezone())


def get_analytics_payload(
    *,
    user: AppUser,
    date_from_raw: str | None = None,
    date_to_raw: str | None = None,
) -> dict:
    """Build RPT-05 analytics + system health report scoped by role."""
    is_sys_admin = user.role == UserRole.SYSTEM_ADMIN
    dept_scope_id = None if is_sys_admin else user.department_id

    date_from = _parse_range_date(date_from_raw)
    date_to = _parse_range_date(date_to_raw)
    today = timezone.localdate()

    q_qs = Question.objects.all()
    a_qs = Answer.objects.select_related("question")
    u_qs = AppUser.objects.all()
    n_qs = OfficialNotice.objects.all()
    f_qs = ContentFlag.objects.select_related("question", "answer__question")

    if dept_scope_id is not None:
        q_qs = q_qs.filter(department_id=dept_scope_id)
        a_qs = a_qs.filter(question__department_id=dept_scope_id)
        u_qs = u_qs.filter(department_id=dept_scope_id)
        n_qs = n_qs.filter(
            Q(department_id=dept_scope_id) | Q(course__department_id=dept_scope_id)
        )
        f_qs = f_qs.filter(
            Q(question__department_id=dept_scope_id)
            | Q(answer__question__department_id=dept_scope_id)
        )

    if date_from:
        start_dt = _aware_start(date_from)
        q_qs = q_qs.filter(date_posted__gte=start_dt)
        a_qs = a_qs.filter(date_posted__gte=start_dt)
    if date_to:
        end_dt = _aware_end(date_to)
        q_qs = q_qs.filter(date_posted__lte=end_dt)
        a_qs = a_qs.filter(date_posted__lte=end_dt)

    total_questions = q_qs.count()
    open_questions = q_qs.filter(status=QuestionStatus.OPEN).count()
    hidden_questions = q_qs.filter(status=QuestionStatus.HIDDEN).count()
    closed_questions = q_qs.filter(status=QuestionStatus.CLOSED).count()
    total_answers = a_qs.count()

    has_answer = Answer.objects.filter(question_id=OuterRef("pk"))
    has_accepted = Answer.objects.filter(question_id=OuterRef("pk"), is_accepted=True)
    unanswered_questions = q_qs.exclude(status=QuestionStatus.HIDDEN).annotate(ha=Exists(has_answer)).filter(ha=False).count()
    accepted_questions = q_qs.exclude(status=QuestionStatus.HIDDEN).annotate(acc=Exists(has_accepted)).filter(acc=True).count()
    visible_questions = max(0, total_questions - hidden_questions)
    accepted_rate = round((accepted_questions / visible_questions) * 100, 1) if visible_questions else 0.0

    # Verification status breakdown via SINGLE DISTINCT ON query (eliminates N+1 loop!)
    verified_count = 0
    needs_review_count = 0
    expired_count = 0
    revoked_count = 0
    ans_clauses = []
    ans_params: list = []
    if dept_scope_id is not None:
        ans_clauses.append("q.department_id = %s")
        ans_params.append(dept_scope_id)
    if date_from:
        ans_clauses.append("a.date_posted >= %s")
        ans_params.append(_aware_start(date_from))
    if date_to:
        ans_clauses.append("a.date_posted <= %s")
        ans_params.append(_aware_end(date_to))
    ans_where = f"WHERE {' AND '.join(ans_clauses)}" if ans_clauses else ""
    with connection.cursor() as cur:
        cur.execute(
            f"""
            SELECT status, review_due_date
            FROM (
                SELECT DISTINCT ON (v.answer_id) v.answer_id, v.status::text AS status, v.review_due_date
                FROM verification v
                JOIN answer a ON a.answer_id = v.answer_id
                JOIN question q ON q.question_id = a.question_id
                {ans_where}
                ORDER BY v.answer_id, v.verification_date DESC
            ) latest;
            """,
            ans_params,
        )
        for st, due in cur.fetchall():
            if st == VerificationStatus.VERIFIED and due and today > due:
                st = VerificationStatus.EXPIRED
            if st == VerificationStatus.VERIFIED:
                verified_count += 1
            elif st == VerificationStatus.NEEDS_REVIEW:
                needs_review_count += 1
            elif st == VerificationStatus.EXPIRED:
                expired_count += 1
            elif st == VerificationStatus.REVOKED:
                revoked_count += 1

    # Users breakdown
    active_users = u_qs.filter(account_status=AccountStatus.ACTIVE).count()
    pending_users = u_qs.filter(account_status=AccountStatus.PENDING).count()
    users_by_role = {
        row["role"]: row["cnt"]
        for row in u_qs.values("role").annotate(cnt=Count("user_id"))
    }

    active_notices = n_qs.filter(expires_at__gte=today).count()
    pending_flags = f_qs.filter(status=FlagStatus.PENDING).count()

    # Top tags (scoped)
    tag_filter = Q(questions__department_id=dept_scope_id) if dept_scope_id is not None else Q()
    if date_from:
        tag_filter &= Q(questions__date_posted__gte=_aware_start(date_from))
    if date_to:
        tag_filter &= Q(questions__date_posted__lte=_aware_end(date_to))
    top_tags = [
        {"tag_name": row.tag_name, "question_count": row.cnt}
        for row in Tag.objects.filter(tag_filter)
        .annotate(cnt=Count("questions", distinct=True))
        .filter(cnt__gt=0)
        .order_by("-cnt", "tag_name")[:10]
    ]

    # Top courses (scoped)
    course_qs = Course.objects.select_related("department")
    if dept_scope_id is not None:
        course_qs = course_qs.filter(department_id=dept_scope_id)
    course_q_filter = Q()
    if date_from:
        course_q_filter &= Q(questions__date_posted__gte=_aware_start(date_from))
    if date_to:
        course_q_filter &= Q(questions__date_posted__lte=_aware_end(date_to))
    top_courses = [
        {
            "course_code": c.course_code,
            "course_name": c.course_name,
            "department_code": c.department.department_code,
            "question_count": c.cnt,
        }
        for c in course_qs.annotate(cnt=Count("questions", filter=course_q_filter, distinct=True))
        .filter(cnt__gt=0)
        .order_by("-cnt", "course_code")[:10]
    ]

    # Department breakdown
    dept_qs = Department.objects.filter(is_active=True)
    if dept_scope_id is not None:
        dept_qs = dept_qs.filter(pk=dept_scope_id)
    dept_breakdown = [
        {
            "department_code": d.department_code,
            "department_name": d.department_name,
            "question_count": d.q_cnt,
            "active_users": d.u_cnt,
        }
        for d in dept_qs.annotate(
            q_cnt=Count("questions", distinct=True),
            u_cnt=Count("users", filter=Q(users__account_status=AccountStatus.ACTIVE), distinct=True),
        ).order_by("-q_cnt", "department_code")
    ]

    # Daily trend (default last 14 days, or bounded range up to 31 days)
    trend_end = date_to or today
    trend_start = date_from or (trend_end - timedelta(days=13))
    if (trend_end - trend_start).days > 30:
        trend_start = trend_end - timedelta(days=30)

    q_daily: dict[str, int] = {}
    a_daily: dict[str, int] = {}
    for dt in q_qs.filter(date_posted__gte=_aware_start(trend_start), date_posted__lte=_aware_end(trend_end)).values_list("date_posted", flat=True):
        day_key = timezone.localtime(dt).date().isoformat()
        q_daily[day_key] = q_daily.get(day_key, 0) + 1
    for dt in a_qs.filter(date_posted__gte=_aware_start(trend_start), date_posted__lte=_aware_end(trend_end)).values_list("date_posted", flat=True):
        day_key = timezone.localtime(dt).date().isoformat()
        a_daily[day_key] = a_daily.get(day_key, 0) + 1

    activity_trend = []
    cursor_date = trend_start
    while cursor_date <= trend_end:
        key = cursor_date.isoformat()
        activity_trend.append(
            {
                "date": key,
                "questions": q_daily.get(key, 0),
                "answers": a_daily.get(key, 0),
            }
        )
        cursor_date += timedelta(days=1)

    # System Health (PostgreSQL, extensions, embeddings, Telegram, audit)
    db_ok = False
    pg_version = ""
    db_size = ""
    table_count = 0
    extensions: list[str] = []
    embedded_questions = 0
    total_all_questions = Question.objects.count()
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT version(), pg_size_pretty(pg_database_size(current_database()));")
            ver_row = cur.fetchone()
            pg_version = ver_row[0].split(",")[0] if ver_row else ""
            db_size = ver_row[1] if ver_row else ""
            cur.execute(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';"
            )
            table_count = int(cur.fetchone()[0])
            cur.execute(
                "SELECT extname FROM pg_extension WHERE extname IN ('vector', 'pg_trgm', 'pgcrypto') ORDER BY extname;"
            )
            extensions = [r[0] for r in cur.fetchall()]
            cur.execute("SELECT COUNT(*) FROM question WHERE embedding IS NOT NULL;")
            embedded_questions = int(cur.fetchone()[0])
            db_ok = True
    except Exception:
        db_ok = False

    tg_counts = {
        DeliveryStatus.SENT: TelegramDelivery.objects.filter(status=DeliveryStatus.SENT).count(),
        DeliveryStatus.FAILED: TelegramDelivery.objects.filter(status=DeliveryStatus.FAILED).count(),
        DeliveryStatus.PENDING: TelegramDelivery.objects.filter(status=DeliveryStatus.PENDING).count(),
    }

    audit_qs = AuditLog.objects.all()
    if dept_scope_id is not None:
        dept_user_ids = AppUser.objects.filter(department_id=dept_scope_id).values_list("user_id", flat=True)
        audit_qs = audit_qs.filter(actor_id__in=dept_user_ids)
    audit_log_total = audit_qs.count()
    recent_entries = list(audit_qs.order_by("-created_at")[:10])
    actor_ids = {entry.actor_id for entry in recent_entries}
    actor_map = {
        u.user_id: u.full_name for u in AppUser.objects.filter(user_id__in=actor_ids)
    }
    recent_audit = [
        {
            "audit_id": entry.audit_id,
            "action": entry.action,
            "target_table": entry.target_table,
            "target_id": entry.target_id,
            "result": entry.result,
            "actor_name": actor_map.get(entry.actor_id, f"User #{entry.actor_id}"),
            "details": entry.details,
            "created_at": entry.created_at.isoformat(),
        }
        for entry in recent_entries
    ]

    semantic_enabled = is_semantic_available()
    embedding_pct = (
        round((embedded_questions / total_all_questions) * 100, 1)
        if total_all_questions
        else 0.0
    )

    # RPT-05: Unanswered procedure tags + live search latency probe
    unanswered_q_filter = Q(questions__answers__isnull=True) & ~Q(questions__status=QuestionStatus.HIDDEN)
    if dept_scope_id is not None:
        unanswered_q_filter &= Q(questions__department_id=dept_scope_id)
    unanswered_tags = [
        {"tag_name": row.tag_name, "unanswered_count": row.cnt}
        for row in Tag.objects.filter(unanswered_q_filter)
        .annotate(cnt=Count("questions", distinct=True))
        .filter(cnt__gt=0)
        .order_by("-cnt", "tag_name")[:10]
    ]
    from apps.search.service import search_questions_ranked
    probe_res = search_questions_ranked(query="registration", limit=5)
    search_latency_probe_ms = probe_res["latency_ms"]

    return {
        "scope": "GLOBAL" if is_sys_admin else f"DEPARTMENT:{user.department.department_code}",
        "generated_at": timezone.localtime().isoformat(),
        "timezone": str(timezone.get_current_timezone()),
        "date_from": date_from.isoformat() if date_from else None,
        "date_to": date_to.isoformat() if date_to else None,
        "overview": {
            "total_questions": total_questions,
            "open_questions": open_questions,
            "closed_questions": closed_questions,
            "hidden_questions": hidden_questions,
            "total_answers": total_answers,
            "unanswered_questions": unanswered_questions,
            "accepted_questions": accepted_questions,
            "accepted_rate_pct": accepted_rate,
            "verified_answers": verified_count,
            "needs_review_answers": needs_review_count,
            "expired_answers": expired_count,
            "revoked_answers": revoked_count,
            "active_users": active_users,
            "pending_users": pending_users,
            "users_by_role": users_by_role,
            "active_notices": active_notices,
            "pending_flags": pending_flags,
        },
        "top_tags": top_tags,
        "unanswered_tags": unanswered_tags,
        "top_courses": top_courses,
        "departments": dept_breakdown,
        "activity_trend": activity_trend,
        "system_health": {
            "database_status": "connected" if db_ok else "unavailable",
            "pg_version": pg_version,
            "database_size": db_size,
            "table_count": table_count,
            "extensions": extensions,
            "search_mode": "hybrid_semantic" if semantic_enabled else "keyword_trigram",
            "semantic_enabled": semantic_enabled,
            "search_latency_probe_ms": search_latency_probe_ms,
            "embedded_questions": embedded_questions,
            "total_questions_global": total_all_questions,
            "embedding_coverage_pct": embedding_pct,
            "telegram_configured": bool(getattr(settings, "TELEGRAM_BOT_TOKEN", "")),
            "telegram_deliveries": tg_counts,
            "audit_log_total": audit_log_total,
        },
        "recent_audit": recent_audit,
    }
