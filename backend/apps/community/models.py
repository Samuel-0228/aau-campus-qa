"""Models mapping to official_notice, content_flag, notification, and telegram_delivery."""
from django.db import models

from apps.accounts.models import AppUser
from apps.core.models import Course, Department
from apps.qa.models import Answer, Question


class NoticeType(models.TextChoices):
    NOTICE = "NOTICE", "Notice"
    PROCEDURE_GUIDE = "PROCEDURE_GUIDE", "Procedure Guide"


class ScopeType(models.TextChoices):
    DEPARTMENT = "DEPARTMENT", "Department"
    COURSE = "COURSE", "Course"


class FlagReason(models.TextChoices):
    SPAM = "SPAM", "Spam"
    DUPLICATE = "DUPLICATE", "Duplicate"
    INACCURATE_PROCEDURE = "INACCURATE_PROCEDURE", "Inaccurate Procedure"
    HARASSMENT = "HARASSMENT", "Harassment"


class FlagStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    RESOLVED = "RESOLVED", "Resolved"
    DISMISSED = "DISMISSED", "Dismissed"
    ROLLED_BACK = "ROLLED_BACK", "Rolled Back"


class NotificationType(models.TextChoices):
    ANSWER = "ANSWER", "Answer"
    ACCEPTED = "ACCEPTED", "Accepted"
    VERIFIED = "VERIFIED", "Verified"
    OFFICIAL_NOTICE = "OFFICIAL_NOTICE", "Official Notice"
    REMINDER = "REMINDER", "Reminder"


class DeliveryStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SENT = "SENT", "Sent"
    FAILED = "FAILED", "Failed"


class OfficialNotice(models.Model):
    notice_id = models.BigAutoField(primary_key=True)
    notice_type = models.CharField(
        max_length=20, choices=NoticeType.choices, default=NoticeType.NOTICE
    )
    title = models.CharField(max_length=120)
    content = models.TextField()
    scope_type = models.CharField(max_length=20, choices=ScopeType.choices)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        null=True,
        blank=True,
        related_name="notices",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.RESTRICT,
        db_column="course_id",
        null=True,
        blank=True,
        related_name="notices",
    )
    is_pinned = models.BooleanField(default=True)
    send_telegram = models.BooleanField(default=False)
    expires_at = models.DateField()
    review_due_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="created_by",
        related_name="notices_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "official_notice"
        ordering = ["-is_pinned", "-created_at"]


class ContentFlag(models.Model):
    flag_id = models.BigAutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        db_column="question_id",
        null=True,
        blank=True,
        related_name="flags",
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        db_column="answer_id",
        null=True,
        blank=True,
        related_name="flags",
    )
    reason = models.CharField(max_length=30, choices=FlagReason.choices)
    notes = models.CharField(max_length=300, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=FlagStatus.choices, default=FlagStatus.PENDING
    )
    resolution = models.CharField(max_length=300, null=True, blank=True)
    flagged_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="flagged_by",
        related_name="flags_submitted",
    )
    reviewed_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="reviewed_by",
        null=True,
        blank=True,
        related_name="flags_reviewed",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "content_flag"
        ordering = ["-created_at"]


class Notification(models.Model):
    notification_id = models.BigAutoField(primary_key=True)
    notification_type = models.CharField(max_length=20, choices=NotificationType.choices)
    message = models.CharField(max_length=300)
    link_url = models.CharField(max_length=255, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="notifications",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "notification"
        ordering = ["-created_at"]


class TelegramDelivery(models.Model):
    delivery_id = models.BigAutoField(primary_key=True)
    notification = models.OneToOneField(
        Notification,
        on_delete=models.CASCADE,
        db_column="notification_id",
        related_name="telegram_delivery",
    )
    status = models.CharField(
        max_length=20, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING
    )
    attempts = models.SmallIntegerField(default=0)
    last_error = models.CharField(max_length=300, null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "telegram_delivery"
