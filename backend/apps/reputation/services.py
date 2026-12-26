"""Atomic voting, daily +200 reputation cap, time-decay rank_score, and verification helpers."""
import math
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import AppUser
from apps.qa.models import Answer

from .models import ReputationLog, Verification, VerificationStatus, Vote, VoteType

ACCOUNT_MIN_AGE_HOURS = 48
DAILY_POSITIVE_REP_CAP = 200
UPVOTE_POINTS = 10
DOWNVOTE_POINTS = -2
ACCEPTED_POINTS = 15
DECAY_HALF_LIFE_DAYS = 90.0


def get_daily_positive_earned(user_id: int) -> int:
    """Return net positive reputation points earned today (Africa/Addis_Ababa).

    Uses the net sum of today's ReputationLog rows (clamped at 0) so that
    reversed votes or unaccepted answers properly restore daily cap headroom.
    """
    now_local = timezone.localtime()
    start_of_day = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    total = (
        ReputationLog.objects.filter(
            user_id=user_id,
            created_at__gte=start_of_day,
        ).aggregate(s=Sum("points_change"))["s"]
        or 0
    )
    return max(0, int(total))


def award_reputation_capped(
    *,
    user: AppUser,
    points_change: int,
    reason: str,
    answer: Answer | None = None,
    vote: Vote | None = None,
) -> int:
    """Record a ReputationLog entry and update AppUser.reputation_points inside a transaction.

    Enforces the +200 positive points per day cap (FR-14, NFR-13).
    Returns the actual points applied.
    """
    actual = points_change
    if points_change > 0:
        earned_today = get_daily_positive_earned(user.user_id)
        remaining = max(0, DAILY_POSITIVE_REP_CAP - earned_today)
        actual = min(points_change, remaining)
        if actual == 0:
            return 0

    ReputationLog.objects.create(
        user=user,
        points_change=actual,
        reason=reason,
        answer=answer,
        vote=vote,
    )
    new_total = user.reputation_points + actual
    user.reputation_points = new_total
    user.save(update_fields=["reputation_points"])
    return actual


def recompute_answer_rank_score(answer: Answer) -> Decimal:
    """Compute time-decayed vote score + logarithmic author reputation boost (FR-12)."""
    now = timezone.now()
    counted_votes = Vote.objects.filter(answer=answer, is_counted=True).values("vote_type", "created_at")

    score = 0.0
    for v in counted_votes:
        age_days = max(0.0, (now - v["created_at"]).total_seconds() / 86400.0)
        decay = math.exp(-age_days / DECAY_HALF_LIFE_DAYS)
        score += (1.0 if v["vote_type"] == VoteType.UP else -1.0) * decay

    rep = max(0, answer.user.reputation_points)
    rep_boost = 0.15 * math.log10(1 + rep)
    final_score = Decimal(f"{(score + rep_boost):.4f}")

    answer.rank_score = final_score
    answer.save(update_fields=["rank_score", "updated_at"])
    return final_score


@transaction.atomic
def apply_answer_vote(*, voter: AppUser, answer: Answer, vote_type: str) -> dict:
    """Cast, toggle off, or switch an UP/DOWN vote atomically (FR-11, FR-14, NFR-13)."""
    is_counted = (timezone.now() - voter.created_at) >= timedelta(hours=ACCOUNT_MIN_AGE_HOURS)
    existing = Vote.objects.filter(user=voter, answer=answer).first()

    action = "CAST"
    current_vote = vote_type
    points_delta_applied = 0

    if existing and existing.vote_type == vote_type:
        # Toggle off
        if existing.is_counted:
            rev = -UPVOTE_POINTS if vote_type == VoteType.UP else -DOWNVOTE_POINTS
            points_delta_applied = award_reputation_capped(
                user=answer.user,
                points_change=rev,
                reason="VOTE_REVERSAL",
                answer=answer,
            )
        existing.delete()
        action = "REMOVED"
        current_vote = None
    elif existing:
        # Switch UP <-> DOWN
        if existing.is_counted:
            rev = -UPVOTE_POINTS if existing.vote_type == VoteType.UP else -DOWNVOTE_POINTS
            award_reputation_capped(
                user=answer.user,
                points_change=rev,
                reason="VOTE_REVERSAL",
                answer=answer,
                vote=existing,
            )
        existing.vote_type = vote_type
        existing.is_counted = is_counted
        existing.created_at = timezone.now()
        existing.save(update_fields=["vote_type", "is_counted", "created_at"])
        if is_counted:
            pts = UPVOTE_POINTS if vote_type == VoteType.UP else DOWNVOTE_POINTS
            points_delta_applied = award_reputation_capped(
                user=answer.user,
                points_change=pts,
                reason="UPVOTE" if vote_type == VoteType.UP else "DOWNVOTE",
                answer=answer,
                vote=existing,
            )
        action = "SWITCHED"
    else:
        vote = Vote.objects.create(
            user=voter,
            answer=answer,
            vote_type=vote_type,
            is_counted=is_counted,
        )
        if is_counted:
            pts = UPVOTE_POINTS if vote_type == VoteType.UP else DOWNVOTE_POINTS
            points_delta_applied = award_reputation_capped(
                user=answer.user,
                points_change=pts,
                reason="UPVOTE" if vote_type == VoteType.UP else "DOWNVOTE",
                answer=answer,
                vote=vote,
            )

    new_rank = recompute_answer_rank_score(answer)
    up_count = Vote.objects.filter(answer=answer, vote_type=VoteType.UP, is_counted=True).count()
    down_count = Vote.objects.filter(answer=answer, vote_type=VoteType.DOWN, is_counted=True).count()

    return {
        "action": action,
        "current_vote": current_vote,
        "is_counted": is_counted,
        "points_delta": points_delta_applied,
        "up_count": up_count,
        "down_count": down_count,
        "vote_score": up_count - down_count,
        "rank_score": str(new_rank),
        "message": (
            "Vote recorded."
            if is_counted
            else "Vote saved, but accounts younger than 48 hours do not affect ranking or reputation."
        ),
    }


def get_latest_verification_payload(answer_id: int) -> dict | None:
    """Return latest verification status, flagging overdue procedural answers as EXPIRED (FR-27..29)."""
    latest = (
        Verification.objects.filter(answer_id=answer_id)
        .select_related("verifier")
        .order_by("-verification_date")
        .first()
    )
    if not latest:
        return None

    effective_status = latest.status
    is_overdue = False
    if (
        latest.status == VerificationStatus.VERIFIED
        and latest.review_due_date
        and timezone.localdate() > latest.review_due_date
    ):
        effective_status = VerificationStatus.EXPIRED
        is_overdue = True

    return {
        "verification_id": latest.verification_id,
        "status": effective_status,
        "recorded_status": latest.status,
        "is_overdue": is_overdue,
        "verification_date": latest.verification_date.isoformat(),
        "review_due_date": latest.review_due_date.isoformat() if latest.review_due_date else None,
        "notes": latest.notes,
        "verifier_name": latest.verifier.full_name,
        "verifier_role": latest.verifier.role,
    }
