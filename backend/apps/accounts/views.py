"""Authentication, OTP verification, RBAC approvals, and User Preferences API views."""
import hmac
import secrets

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import Department, record_audit

from .auth import (
    AUTH_COOKIE_NAME,
    DEFAULT_TOKEN_MAX_AGE,
    REMEMBER_TOKEN_MAX_AGE,
    SignedTokenAuthentication,
    create_and_send_otp,
    issue_auth_token,
    revoke_all_user_tokens,
    revoke_auth_token,
    verify_otp_code,
)
from .models import AccountStatus, AppUser, OtpPurpose, UserPreference, UserRole
from .permissions import IsActiveAppUser, IsSystemAdmin
from .serializers import (
    AdminReviewUserSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    ResendOtpSerializer,
    ResetPasswordSerializer,
    TelegramLinkSerializer,
    UserPreferenceSerializer,
    UserPublicSerializer,
    VerifyOtpSerializer,
)


def _client_ip(request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _is_rate_limited(key: str, max_attempts: int = 10, window_seconds: int = 300) -> bool:
    count = cache.get(key, 0)
    if count >= max_attempts:
        return True
    cache.set(key, count + 1, timeout=window_seconds)
    return False


class RegisterView(APIView):
    """FRM-01: Register with @aau.edu.et email and send 6-digit OTP."""

    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = AppUser.objects.create(
            full_name=data["full_name"],
            email=data["email"],
            password_hash=make_password(data["password"]),
            role=data["role"],
            account_status=AccountStatus.PENDING,
            year_level=data.get("year_level") or None,
            is_email_verified=False,
            department_id=data["department_id"],
        )
        UserPreference.objects.create(user=user)
        create_and_send_otp(user, OtpPurpose.REGISTRATION)

        return Response(
            {
                "message": "Registration received. Enter the 6-digit code sent to your @aau.edu.et email.",
                "email": user.email,
                "role": user.role,
                "requires_admin_approval": user.role != UserRole.STUDENT,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyOtpView(APIView):
    """FRM-01: Verify email OTP. Students become ACTIVE; staff stay PENDING for admin approval."""

    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        ip = _client_ip(request)
        if _is_rate_limited(f"otp_verify:{ip}", max_attempts=15, window_seconds=300):
            return Response(
                {"detail": "Too many verification attempts. Please wait a few minutes."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = VerifyOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        code = serializer.validated_data["otp_code"]

        try:
            user = AppUser.objects.select_related("department").get(email=email)
        except AppUser.DoesNotExist:
            return Response({"detail": "Invalid email or verification code."}, status=status.HTTP_400_BAD_REQUEST)

        ok, msg = verify_otp_code(user, OtpPurpose.REGISTRATION, code)
        if not ok:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        user.is_email_verified = True
        if user.role == UserRole.STUDENT:
            user.account_status = AccountStatus.ACTIVE
            user.save(update_fields=["is_email_verified", "account_status"])
            message = "Email verified! Your student account is now active and ready to sign in."
        else:
            user.save(update_fields=["is_email_verified"])
            message = (
                "Email verified! Because you requested a staff role, your account remains pending "
                "until a System Administrator approves it."
            )

        return Response(
            {
                "message": message,
                "account_status": user.account_status,
                "is_email_verified": user.is_email_verified,
            },
            status=status.HTTP_200_OK,
        )


class ResendOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ip = _client_ip(request)
        if _is_rate_limited(f"otp_resend:{ip}", max_attempts=5, window_seconds=300):
            return Response(
                {"detail": "Too many code requests. Please wait a few minutes."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = ResendOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        purpose = serializer.validated_data["purpose"]

        user = AppUser.objects.filter(email=email).first()
        if user and not (purpose == OtpPurpose.REGISTRATION and user.is_email_verified):
            create_and_send_otp(user, purpose)

        # Generic response prevents user enumeration
        return Response(
            {"message": "If an eligible account exists for that email, a new 6-digit code has been sent."},
            status=status.HTTP_200_OK,
        )


class LoginView(APIView):
    """FRM-02: Authenticate active user with generic error on invalid credentials."""

    permission_classes = [AllowAny]

    def post(self, request):
        ip = _client_ip(request)
        if _is_rate_limited(f"login:{ip}", max_attempts=12, window_seconds=300):
            return Response(
                {"detail": "Too many failed sign-in attempts. Please wait a few minutes."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        remember_me = serializer.validated_data["remember_me"]

        user = AppUser.objects.select_related("department").filter(email=email).first()
        if not user or not check_password(password, user.password_hash):
            return Response({"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_email_verified:
            return Response(
                {"detail": "Please verify your @aau.edu.et email address before signing in.", "code": "EMAIL_UNVERIFIED"},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.account_status == AccountStatus.PENDING:
            return Response(
                {"detail": "Your staff account is pending approval by a System Administrator.", "code": "PENDING_APPROVAL"},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.account_status in (AccountStatus.SUSPENDED, AccountStatus.REJECTED):
            return Response(
                {"detail": "This account is not permitted to sign in.", "code": user.account_status},
                status=status.HTTP_403_FORBIDDEN,
            )

        token = issue_auth_token(user, remember_me=remember_me)
        max_age = REMEMBER_TOKEN_MAX_AGE if remember_me else DEFAULT_TOKEN_MAX_AGE
        response = Response(
            {
                "token": token,
                "user": UserPublicSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
        response.set_cookie(
            AUTH_COOKIE_NAME,
            token,
            max_age=max_age,
            httponly=True,
            samesite=settings.SESSION_COOKIE_SAMESITE,
            secure=settings.SESSION_COOKIE_SECURE,
        )
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            revoke_auth_token(auth_header[7:].strip())
        cookie_token = request.COOKIES.get(AUTH_COOKIE_NAME)
        if cookie_token:
            revoke_auth_token(cookie_token)
        response = Response({"message": "Signed out."}, status=status.HTTP_200_OK)
        response.delete_cookie(AUTH_COOKIE_NAME, samesite=settings.SESSION_COOKIE_SAMESITE)
        return response


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        ip = _client_ip(request)
        if _is_rate_limited(f"forgot:{ip}", max_attempts=5, window_seconds=300):
            return Response(
                {"detail": "Too many reset requests. Please wait a few minutes."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = AppUser.objects.filter(email=email).first()
        if user:
            create_and_send_otp(user, OtpPurpose.PASSWORD_RESET)

        return Response(
            {"message": "If an account exists for that email, a 6-digit password reset code has been sent."},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        code = serializer.validated_data["otp_code"]
        new_password = serializer.validated_data["new_password"]

        user = AppUser.objects.filter(email=email).first()
        if not user:
            return Response({"detail": "Invalid email or reset code."}, status=status.HTTP_400_BAD_REQUEST)

        ok, msg = verify_otp_code(user, OtpPurpose.PASSWORD_RESET, code)
        if not ok:
            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)

        user.password_hash = make_password(new_password)
        user.save(update_fields=["password_hash"])
        revoke_all_user_tokens(user.user_id)
        return Response({"message": "Password updated. You can now sign in."}, status=status.HTTP_200_OK)


class MeView(APIView):
    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsActiveAppUser]

    def get(self, request):
        return Response(UserPublicSerializer(request.user).data)


class PreferencesView(APIView):
    """FR-03 & FRM-09: Update department, year level, language, and alert preferences."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsActiveAppUser]

    def get(self, request):
        pref, _ = UserPreference.objects.get_or_create(user=request.user)
        return Response(
            {
                "preferred_language": pref.preferred_language,
                "telegram_chat_id": pref.telegram_chat_id,
                "telegram_linked_at": pref.telegram_linked_at,
                "alert_answer": pref.alert_answer,
                "alert_accepted_verified": pref.alert_accepted_verified,
                "alert_official_notice": pref.alert_official_notice,
                "department_id": request.user.department_id,
                "year_level": request.user.year_level,
                "telegram_bot_username": settings.TELEGRAM_BOT_USERNAME or None,
            }
        )

    @transaction.atomic
    def patch(self, request):
        pref, _ = UserPreference.objects.get_or_create(user=request.user)
        serializer = UserPreferenceSerializer(pref, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user_updates = []
        if "department_id" in data:
            request.user.department = Department.objects.get(pk=data.pop("department_id"))
            user_updates.append("department")
        if "year_level" in data:
            request.user.year_level = data.pop("year_level") or None
            if request.user.role == UserRole.STUDENT and not request.user.year_level:
                return Response(
                    {"year_level": ["Year level is required for student accounts."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user_updates.append("year_level")
        if user_updates:
            request.user.save(update_fields=user_updates)

        for field in ("preferred_language", "alert_answer", "alert_accepted_verified", "alert_official_notice"):
            if field in data:
                setattr(pref, field, data[field])
        pref.save()

        return Response(
            {
                "message": "Preferences saved.",
                "preferred_language": pref.preferred_language,
                "telegram_chat_id": pref.telegram_chat_id,
                "telegram_linked_at": pref.telegram_linked_at,
                "alert_answer": pref.alert_answer,
                "alert_accepted_verified": pref.alert_accepted_verified,
                "alert_official_notice": pref.alert_official_notice,
                "department_id": request.user.department_id,
                "year_level": request.user.year_level,
                "telegram_bot_username": settings.TELEGRAM_BOT_USERNAME or None,
            }
        )


class TelegramLinkView(APIView):
    """FRM-09: Link or unlink a Telegram chat ID for bot push alerts (RPT-06)."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsActiveAppUser]

    def post(self, request):
        serializer = TelegramLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        chat_id = serializer.validated_data["telegram_chat_id"].strip()

        if UserPreference.objects.filter(telegram_chat_id=chat_id).exclude(user=request.user).exists():
            return Response(
                {"detail": "That Telegram account is already linked to another user."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pref, _ = UserPreference.objects.get_or_create(user=request.user)
        pref.telegram_chat_id = chat_id
        pref.telegram_linked_at = timezone.now()
        pref.save(update_fields=["telegram_chat_id", "telegram_linked_at"])
        return Response(
            {
                "message": "Telegram account linked.",
                "telegram_chat_id": pref.telegram_chat_id,
                "telegram_linked_at": pref.telegram_linked_at,
            }
        )

    def delete(self, request):
        pref, _ = UserPreference.objects.get_or_create(user=request.user)
        pref.telegram_chat_id = None
        pref.telegram_linked_at = None
        pref.save(update_fields=["telegram_chat_id", "telegram_linked_at"])
        return Response({"message": "Telegram account unlinked."})


class TelegramConnectView(APIView):
    """Issue a one-time 10-minute deep link (t.me/<bot>?start=<code>) for automatic linking."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsActiveAppUser]

    def post(self, request):
        bot_username = (getattr(settings, "TELEGRAM_BOT_USERNAME", "") or "").lstrip("@").strip()
        if not bot_username:
            return Response(
                {"detail": "Telegram bot username is not configured on the server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        code = secrets.token_urlsafe(24)  # 32 URL-safe chars, within Telegram's 64-char start payload limit
        cache.set(f"tg_link:{code}", request.user.user_id, timeout=600)
        return Response(
            {
                "url": f"https://t.me/{bot_username}?start={code}",
                "bot_username": bot_username,
                "expires_in": 600,
            }
        )


class TelegramWebhookView(APIView):
    """Receive Telegram Bot API updates securely and auto-link /start <code> sessions."""

    permission_classes = [AllowAny]
    throttle_classes = []

    def post(self, request):
        expected_secret = (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not expected_secret or not hmac.compare_digest(received_secret, expected_secret):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        message = request.data.get("message") or request.data.get("edited_message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if chat_id is None or chat.get("type") != "private":
            return Response({"ok": True})

        text = (message.get("text") or "").strip()
        if not text.startswith("/start"):
            return Response({"ok": True})

        from apps.community.services import send_telegram_message

        parts = text.split(maxsplit=1)
        chat_id_str = str(chat_id)
        base_url = getattr(settings, "FRONTEND_BASE_URL", "http://localhost:3000").rstrip("/")

        if len(parts) == 2 and parts[1].strip():
            code = parts[1].strip()
            cache_key = f"tg_link:{code}"
            user_id = cache.get(cache_key)
            if not user_id:
                send_telegram_message(
                    chat_id_str,
                    "This link has expired or was already used.\n"
                    f"Open {base_url}/settings and tap Connect Telegram again.",
                )
                return Response({"ok": True})

            cache.delete(cache_key)
            if UserPreference.objects.filter(telegram_chat_id=chat_id_str).exclude(user_id=user_id).exists():
                send_telegram_message(
                    chat_id_str,
                    "This Telegram account is already linked to another AAU Campus Q&A account. "
                    "Unlink it in Settings first.",
                )
                return Response({"ok": True})

            UserPreference.objects.update_or_create(
                user_id=user_id,
                defaults={
                    "telegram_chat_id": chat_id_str,
                    "telegram_linked_at": timezone.now(),
                },
            )
            send_telegram_message(
                chat_id_str,
                "Connected! You'll now receive AAU Campus Q&A alerts here whenever someone answers "
                f"your questions, accepts or verifies your answers, or posts official notices.\n\n"
                f"Manage alerts: {base_url}/settings",
            )
            return Response({"ok": True})

        send_telegram_message(
            chat_id_str,
            "Welcome to AAU Campus Q&A Alerts!\n"
            f"To connect automatically, open {base_url}/settings and tap Connect Telegram.\n\n"
            f"Your Chat ID: {chat_id_str}",
        )
        return Response({"ok": True})


class AdminUsersListView(APIView):
    """FRM-10: List pending staff approvals (or all users with ?status=ALL)."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsSystemAdmin]

    def get(self, request):
        status_filter = request.query_params.get("status", "PENDING").upper()
        qs = AppUser.objects.select_related("department").all()
        if status_filter != "ALL":
            qs = qs.filter(account_status=status_filter)
        return Response(UserPublicSerializer(qs, many=True).data)


class AdminReviewUserView(APIView):
    """FRM-10: Approve, reject, suspend, or change role for a user account (writes audit_log)."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsSystemAdmin]

    @transaction.atomic
    def post(self, request, user_id: int):
        try:
            target = AppUser.objects.select_related("department").get(pk=user_id)
        except AppUser.DoesNotExist:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminReviewUserSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = serializer.validated_data["action"]
        new_role = serializer.validated_data.get("role")
        note = serializer.validated_data.get("note", "")

        old_role = target.role
        old_status = target.account_status

        if action in ("APPROVE", "ACTIVATE"):
            target.account_status = AccountStatus.ACTIVE
        elif action == "REJECT":
            target.account_status = AccountStatus.REJECTED
        elif action == "SUSPEND":
            target.account_status = AccountStatus.SUSPENDED

        update_fields = ["account_status"]
        if new_role:
            target.role = new_role
            update_fields.append("role")

        target.save(update_fields=update_fields)
        if action in ("REJECT", "SUSPEND"):
            revoke_all_user_tokens(target.user_id)

        record_audit(
            action="ROLE_CHANGE" if (new_role and new_role != old_role) else f"ACCOUNT_{action}",
            target_table="app_user",
            target_id=target.user_id,
            result="SUCCESS",
            actor_id=request.user.user_id,
            details={
                "old_role": old_role,
                "new_role": target.role,
                "old_status": old_status,
                "new_status": target.account_status,
                "note": note,
            },
        )

        return Response(
            {
                "message": f"Account updated ({target.account_status}, {target.role}).",
                "user": UserPublicSerializer(target).data,
            }
        )
