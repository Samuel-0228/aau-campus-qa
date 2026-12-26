"""Models mapping to app_user, email_otp, and user_preference in sql/001_schema.sql."""
from django.db import models

from apps.core.models import Department


class UserRole(models.TextChoices):
    STUDENT = "STUDENT", "Student"
    INSTRUCTOR = "INSTRUCTOR", "Instructor"
    DEPT_ADMIN = "DEPT_ADMIN", "Department Administrator"
    SYSTEM_ADMIN = "SYSTEM_ADMIN", "System Administrator"


class AccountStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACTIVE = "ACTIVE", "Active"
    SUSPENDED = "SUSPENDED", "Suspended"
    REJECTED = "REJECTED", "Rejected"


class YearLevel(models.TextChoices):
    FIRST = "1ST", "1st Year"
    SECOND = "2ND", "2nd Year"
    THIRD = "3RD", "3rd Year"
    FOURTH = "4TH", "4th Year"
    PG = "PG", "Postgraduate"


class OtpPurpose(models.TextChoices):
    REGISTRATION = "REGISTRATION", "Registration"
    PASSWORD_RESET = "PASSWORD_RESET", "Password Reset"


class LanguageCode(models.TextChoices):
    EN = "en", "English"
    AM = "am", "Amharic"


class AppUser(models.Model):
    user_id = models.BigAutoField(primary_key=True)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=120, unique=True)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.STUDENT)
    account_status = models.CharField(
        max_length=20, choices=AccountStatus.choices, default=AccountStatus.PENDING
    )
    year_level = models.CharField(max_length=10, choices=YearLevel.choices, null=True, blank=True)
    is_email_verified = models.BooleanField(default=False)
    reputation_points = models.IntegerField(default=0)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id",
        related_name="users",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = "app_user"
        ordering = ["-created_at"]

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_staff_role(self) -> bool:
        return self.role in (UserRole.INSTRUCTOR, UserRole.DEPT_ADMIN, UserRole.SYSTEM_ADMIN)

    def __str__(self) -> str:
        return f"{self.full_name} ({self.email})"


class EmailOtp(models.Model):
    otp_id = models.BigAutoField(primary_key=True)
    otp_hash = models.CharField(max_length=255)
    purpose = models.CharField(max_length=20, choices=OtpPurpose.choices)
    expires_at = models.DateTimeField()
    attempts = models.SmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    user = models.ForeignKey(
        AppUser,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="otps",
    )

    class Meta:
        managed = False
        db_table = "email_otp"
        ordering = ["-expires_at"]


class UserPreference(models.Model):
    user = models.OneToOneField(
        AppUser,
        primary_key=True,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="preference",
    )
    preferred_language = models.CharField(
        max_length=5, choices=LanguageCode.choices, default=LanguageCode.EN
    )
    telegram_chat_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    telegram_linked_at = models.DateTimeField(null=True, blank=True)
    alert_answer = models.BooleanField(default=True)
    alert_accepted_verified = models.BooleanField(default=True)
    alert_official_notice = models.BooleanField(default=True)

    class Meta:
        managed = False
        db_table = "user_preference"
