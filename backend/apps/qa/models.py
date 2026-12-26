"""Models mapping to question, answer, question_tag, question_follow, and post_revision."""
from django.db import models

from apps.accounts.models import AppUser
from apps.core.models import Course, Department, Tag


class QuestionStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    CLOSED = "CLOSED", "Closed"
    HIDDEN = "HIDDEN", "Hidden"


class SemesterType(models.TextChoices):
    I = "I", "Semester I"
    II = "II", "Semester II"
    SUMMER = "SUMMER", "Summer"


class Question(models.Model):
    question_id = models.BigAutoField(primary_key=True)
    title = models.CharField(max_length=150)
    body_markdown = models.TextField()
    attachment_url = models.CharField(max_length=255, null=True, blank=True)
    is_anonymous = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20, choices=QuestionStatus.choices, default=QuestionStatus.OPEN
    )
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="questions",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        related_name="questions",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        db_column="course_id",
        null=True,
        blank=True,
        related_name="questions",
    )
    search_text = models.TextField(null=True, blank=True)
    date_posted = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    tags = models.ManyToManyField(
        Tag,
        through="QuestionTag",
        related_name="questions",
    )

    class Meta:
        managed = False
        db_table = "question"
        ordering = ["-date_posted"]

    def __str__(self) -> str:
        return self.title


class Answer(models.Model):
    answer_id = models.BigAutoField(primary_key=True)
    body_markdown = models.TextField()
    attachment_url = models.CharField(max_length=255, null=True, blank=True)
    academic_year = models.CharField(max_length=9, null=True, blank=True)
    semester = models.CharField(max_length=10, choices=SemesterType.choices, null=True, blank=True)
    is_accepted = models.BooleanField(default=False)
    rank_score = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        db_column="question_id",
        related_name="answers",
    )
    user = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="user_id",
        related_name="answers",
    )
    date_posted = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = "answer"
        ordering = ["-is_accepted", "-rank_score", "-date_posted"]


class QuestionTag(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, db_column="question_id", primary_key=True
    )
    tag = models.ForeignKey(Tag, on_delete=models.RESTRICT, db_column="tag_id")

    class Meta:
        managed = False
        db_table = "question_tag"
        unique_together = (("question", "tag"),)


class QuestionFollow(models.Model):
    user = models.ForeignKey(
        AppUser, on_delete=models.CASCADE, db_column="user_id", primary_key=True
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE, db_column="question_id")
    followed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "question_follow"
        unique_together = (("user", "question"),)


class PostRevision(models.Model):
    revision_id = models.BigAutoField(primary_key=True)
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        db_column="question_id",
        null=True,
        blank=True,
        related_name="revisions",
    )
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        db_column="answer_id",
        null=True,
        blank=True,
        related_name="revisions",
    )
    body_markdown = models.TextField()
    edit_summary = models.CharField(max_length=200, null=True, blank=True)
    edited_by = models.ForeignKey(
        AppUser,
        on_delete=models.RESTRICT,
        db_column="edited_by",
        related_name="edits",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "post_revision"
        ordering = ["-created_at"]
