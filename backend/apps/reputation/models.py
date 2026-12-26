"""Models mapping to vote, reputation_log, and verification in sql/001_schema.sql."""
from django.db import models

from apps.accounts.models import AppUser
from apps.qa.models import Answer


class VoteType(models.TextChoices):
    UP = "UP", "Upvote"
    DOWN = "DOWN", "Downvote"


class VerificationStatus(models.TextChoices):
    VERIFIED = "VERIFIED", "Verified"
    NEEDS_REVIEW = "NEEDS_REVIEW", "Needs Review"
    EXPIRED = "EXPIRED", "Expired"
    REVOKED = "REVOKED", "Revoked"


class Vote(models.Model):
    vote_id = models.BigAutoField(primary_key=True)
    vote_type = models.CharField(max_length=10, choices=VoteType.choices)
    is_counted = models.BooleanField(default=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="votes",
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        db_column="answer_id",
        related_name="votes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "vote"
        unique_together = (("user", "answer"),)


class ReputationLog(models.Model):
    log_id = models.BigAutoField(primary_key=True)
    points_change = models.IntegerField()
    reason = models.CharField(max_length=50)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="reputation_logs",
    )
    vote = models.ForeignKey(
        Vote,
        on_delete=models.SET_NULL,
        db_column="vote_id",
        null=True,
        blank=True,
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.SET_NULL,
        db_column="answer_id",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "reputation_log"
        ordering = ["-created_at"]


class Verification(models.Model):
    verification_id = models.BigAutoField(primary_key=True)
    status = models.CharField(max_length=20, choices=VerificationStatus.choices)
    verification_date = models.DateTimeField(auto_now_add=True)
    review_due_date = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=300, null=True, blank=True)
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        db_column="answer_id",
        related_name="verifications",
    )
    verifier = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="verifier_id",
        related_name="performed_verifications",
    )

    class Meta:
        managed = False
        db_table = "verification"
        ordering = ["-verification_date"]
