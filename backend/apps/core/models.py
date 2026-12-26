"""Core domain models mapping directly to sql/001_schema.sql.

These models use `managed = False` because PostgreSQL-specific ENUMs,
GENERATED ALWAYS AS IDENTITY keys, TSVECTOR generated columns, pgvector
VECTOR(384) columns, and partial indexes are owned by sql/001_schema.sql.
"""
from django.db import models


class Department(models.Model):
    department_id = models.BigAutoField(primary_key=True)
    department_code = models.CharField(max_length=20, unique=True)
    department_name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "department"
        ordering = ["department_name"]

    def __str__(self) -> str:
        return f"{self.department_code} — {self.department_name}"


class Course(models.Model):
    course_id = models.BigAutoField(primary_key=True)
    course_code = models.CharField(max_length=20, unique=True)
    course_name = models.CharField(max_length=150)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        related_name="courses",
    )

    class Meta:
        managed = False
        db_table = "course"
        ordering = ["course_code"]

    def __str__(self) -> str:
        return f"{self.course_code}: {self.course_name}"


class Tag(models.Model):
    tag_id = models.BigAutoField(primary_key=True)
    tag_name = models.CharField(max_length=50, unique=True)

    class Meta:
        managed = False
        db_table = "tag"
        ordering = ["tag_name"]

    def __str__(self) -> str:
        return f"#{self.tag_name}"


class AuditLog(models.Model):
    """Immutable audit trail for verifications, rollbacks, role changes, form checks, and deadlines (NFR-16)."""

    audit_id = models.BigAutoField(primary_key=True)
    action = models.CharField(max_length=50)
    target_table = models.CharField(max_length=50)
    target_id = models.BigIntegerField()
    result = models.CharField(max_length=50)
    details = models.JSONField(null=True, blank=True)
    actor_id = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "audit_log"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} on {self.target_table}:{self.target_id} ({self.result})"


def record_audit(
    *,
    action: str,
    target_table: str,
    target_id: int,
    result: str,
    actor_id: int,
    details: dict | None = None,
) -> AuditLog:
    """Persist an audit_log record for restricted actions (NFR-16)."""
    return AuditLog.objects.create(
        action=action,
        target_table=target_table,
        target_id=target_id,
        result=result,
        actor_id=actor_id,
        details=details or {},
    )
