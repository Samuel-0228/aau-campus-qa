"""Models mapping to the 8 Phase 8 tables in sql/001_schema.sql (all managed = False)."""
import uuid

from django.db import models

from apps.accounts.models import AppUser, YearLevel
from apps.community.models import DeliveryStatus
from apps.core.models import Course, Department
from apps.qa.models import SemesterType


class ResourceType(models.TextChoices):
    PAST_EXAM = "PAST_EXAM", "Past Exam"
    LAB_MANUAL = "LAB_MANUAL", "Lab Manual"
    SYLLABUS = "SYLLABUS", "Syllabus"
    NOTE = "NOTE", "Note"


class ReviewStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    VERIFIED = "VERIFIED", "Verified"
    REJECTED = "REJECTED", "Rejected"
    WITHDRAWN = "WITHDRAWN", "Withdrawn"


class ReminderChannel(models.TextChoices):
    IN_APP = "IN_APP", "In-App"
    TELEGRAM = "TELEGRAM", "Telegram"


class PlanStatus(models.TextChoices):
    COMPLETED = "COMPLETED", "Completed"
    PLANNED = "PLANNED", "Planned"


class AcademicExperience(models.Model):
    experience_id = models.BigAutoField(primary_key=True)
    category = models.CharField(max_length=40)
    content = models.TextField()
    academic_year = models.CharField(max_length=9)
    semester = models.CharField(max_length=10, choices=SemesterType.choices)
    upvote_count = models.IntegerField(default=0)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="experiences",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.RESTRICT,
        db_column="course_id",
        related_name="experiences",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "academic_experience"
        ordering = ["-upvote_count", "-created_at"]


class CourseResource(models.Model):
    resource_id = models.BigAutoField(primary_key=True)
    resource_type = models.CharField(max_length=20, choices=ResourceType.choices)
    title = models.CharField(max_length=150)
    file_url = models.CharField(max_length=255)
    academic_year = models.CharField(max_length=9, null=True, blank=True)
    semester = models.CharField(max_length=10, choices=SemesterType.choices, null=True, blank=True)
    version_no = models.SmallIntegerField(default=1)
    verification_status = models.CharField(
        max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.PENDING
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.RESTRICT,
        db_column="course_id",
        related_name="resources",
    )
    uploaded_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="uploaded_by",
        related_name="uploaded_resources",
    )
    verified_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="verified_by",
        null=True,
        blank=True,
        related_name="verified_resources",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "course_resource"
        ordering = ["-created_at"]


class FormTemplate(models.Model):
    template_id = models.BigAutoField(primary_key=True)
    form_name = models.CharField(max_length=100)
    version_no = models.SmallIntegerField(default=1)
    file_url = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        null=True,
        blank=True,
        related_name="form_templates",
    )

    class Meta:
        managed = False
        db_table = "form_template"
        ordering = ["form_name", "-version_no"]


class FormSubmission(models.Model):
    submission_id = models.BigAutoField(primary_key=True)
    reference_id = models.UUIDField(default=uuid.uuid4, unique=True)
    form_data = models.JSONField()
    status = models.CharField(max_length=20, default="PREPARED")
    template = models.ForeignKey(
        FormTemplate,
        on_delete=models.RESTRICT,
        db_column="template_id",
        related_name="submissions",
    )
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="form_submissions",
    )
    checked_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="checked_by",
        null=True,
        blank=True,
        related_name="forms_checked",
    )
    checked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "form_submission"
        ordering = ["-created_at"]


class Deadline(models.Model):
    deadline_id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=120)
    deadline_type = models.CharField(max_length=30)
    due_at = models.DateTimeField()
    year_level = models.CharField(max_length=10, choices=YearLevel.choices, null=True, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        related_name="deadlines",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.RESTRICT,
        db_column="course_id",
        null=True,
        blank=True,
        related_name="deadlines",
    )
    created_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="created_by",
        related_name="deadlines_created",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "deadline"
        ordering = ["due_at"]


class Reminder(models.Model):
    reminder_id = models.BigAutoField(primary_key=True)
    channel = models.CharField(max_length=20, choices=ReminderChannel.choices)
    scheduled_for = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING
    )
    attempts = models.SmallIntegerField(default=0)
    sent_at = models.DateTimeField(null=True, blank=True)
    deadline = models.ForeignKey(
        Deadline,
        on_delete=models.CASCADE,
        db_column="deadline_id",
        related_name="reminders",
    )
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="reminders",
    )

    class Meta:
        managed = False
        db_table = "reminder"
        ordering = ["scheduled_for"]


class CoursePrerequisite(models.Model):
    # Composite PK in PostgreSQL (course_id, prerequisite_id, curriculum_version);
    # read/write mutations use parameterized SQL where composite PK deletes/inserts matter.
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        db_column="course_id",
        primary_key=True,
        related_name="prereq_edges",
    )
    prerequisite = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        db_column="prerequisite_id",
        related_name="unlocks_edges",
    )
    curriculum_version = models.CharField(max_length=20)

    class Meta:
        managed = False
        db_table = "course_prerequisite"


class SemesterPlan(models.Model):
    plan_id = models.BigAutoField(primary_key=True)
    plan_status = models.CharField(max_length=20, choices=PlanStatus.choices)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="semester_plans",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.RESTRICT,
        db_column="course_id",
        related_name="semester_plans",
    )

    class Meta:
        managed = False
        db_table = "semester_plan"
