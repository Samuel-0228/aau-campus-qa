import re
import unicodedata

from rest_framework import serializers

from apps.core.models import Department

from .models import AppUser, LanguageCode, UserPreference, UserRole, YearLevel

AAU_EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@aau\.edu\.et$")
_ALLOWED_NAME_PUNCT = {" ", "-", "'", "/"}


def is_valid_full_name(name: str) -> bool:
    """FRM-01 (SAD p.57-58): Unicode letters (incl. Ethiopic), combining marks, spaces, -, ', / only."""
    for ch in name:
        if ch in _ALLOWED_NAME_PUNCT:
            continue
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "M"):
            continue
        return False
    return True


def validate_aau_email(value: str) -> str:
    email = value.strip().lower()
    if not AAU_EMAIL_REGEX.match(email):
        raise serializers.ValidationError("Only valid @aau.edu.et email addresses are allowed.")
    return email


def validate_strong_password(value: str) -> str:
    if len(value) < 8:
        raise serializers.ValidationError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Z]", value):
        raise serializers.ValidationError("Password must include at least one uppercase letter.")
    if not re.search(r"\d", value):
        raise serializers.ValidationError("Password must include at least one number.")
    return value


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(min_length=3, max_length=100)
    email = serializers.EmailField(max_length=120)
    role = serializers.ChoiceField(
        choices=[UserRole.STUDENT, UserRole.INSTRUCTOR, UserRole.DEPT_ADMIN],
        default=UserRole.STUDENT,
    )
    department_id = serializers.IntegerField()
    year_level = serializers.ChoiceField(choices=YearLevel.choices, required=False, allow_null=True, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_full_name(self, value: str) -> str:
        name = value.strip()
        if len(name) < 3:
            raise serializers.ValidationError("Full name must be at least 3 characters.")
        if not is_valid_full_name(name):
            raise serializers.ValidationError(
                "Full name may only contain letters (English or Amharic), spaces, hyphens, apostrophes, and '/'."
            )
        return name

    def validate_email(self, value: str) -> str:
        email = validate_aau_email(value)
        if AppUser.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this @aau.edu.et email already exists.")
        return email

    def validate_department_id(self, value: int) -> int:
        if not Department.objects.filter(department_id=value, is_active=True).exists():
            raise serializers.ValidationError("Selected department is not active.")
        return value

    def validate_password(self, value: str) -> str:
        return validate_strong_password(value)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        if attrs["role"] == UserRole.STUDENT and not attrs.get("year_level"):
            raise serializers.ValidationError({"year_level": "Year level is required for student accounts."})
        if attrs["role"] != UserRole.STUDENT:
            attrs["year_level"] = attrs.get("year_level") or None
        return attrs


class VerifyOtpSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)
    otp_code = serializers.RegexField(regex=r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."})

    def validate_email(self, value: str) -> str:
        return validate_aau_email(value)


class ResendOtpSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)
    purpose = serializers.ChoiceField(choices=["REGISTRATION", "PASSWORD_RESET"], default="REGISTRATION")

    def validate_email(self, value: str) -> str:
        return validate_aau_email(value)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)
    password = serializers.CharField(write_only=True)
    remember_me = serializers.BooleanField(default=False)

    def validate_email(self, value: str) -> str:
        return value.strip().lower()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)

    def validate_email(self, value: str) -> str:
        return validate_aau_email(value)


class ResetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=120)
    otp_code = serializers.RegexField(regex=r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."})
    new_password = serializers.CharField(write_only=True, min_length=8, max_length=128)
    confirm_password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_email(self, value: str) -> str:
        return validate_aau_email(value)

    def validate_new_password(self, value: str) -> str:
        return validate_strong_password(value)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        return attrs


class UserPublicSerializer(serializers.ModelSerializer):
    department_code = serializers.CharField(source="department.department_code", read_only=True)
    department_name = serializers.CharField(source="department.department_name", read_only=True)

    class Meta:
        model = AppUser
        fields = [
            "user_id",
            "full_name",
            "email",
            "role",
            "account_status",
            "year_level",
            "is_email_verified",
            "reputation_points",
            "department_id",
            "department_code",
            "department_name",
            "created_at",
        ]


class UserPreferenceSerializer(serializers.ModelSerializer):
    department_id = serializers.IntegerField(required=False)
    year_level = serializers.ChoiceField(
        choices=YearLevel.choices, required=False, allow_null=True, allow_blank=True
    )
    preferred_language = serializers.ChoiceField(choices=LanguageCode.choices, required=False)

    class Meta:
        model = UserPreference
        fields = [
            "preferred_language",
            "telegram_chat_id",
            "telegram_linked_at",
            "alert_answer",
            "alert_accepted_verified",
            "alert_official_notice",
            "department_id",
            "year_level",
        ]
        read_only_fields = ["telegram_linked_at"]

    def validate_department_id(self, value: int) -> int:
        if not Department.objects.filter(department_id=value, is_active=True).exists():
            raise serializers.ValidationError("Selected department is not active.")
        return value


class TelegramLinkSerializer(serializers.Serializer):
    telegram_chat_id = serializers.CharField(min_length=4, max_length=50)


class AdminReviewUserSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["APPROVE", "REJECT", "SUSPEND", "ACTIVATE"])
    role = serializers.ChoiceField(choices=UserRole.choices, required=False)
    note = serializers.CharField(max_length=250, required=False, allow_blank=True)
