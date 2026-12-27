"""Signed token authentication & OTP utilities (NFR-09, NFR-10)."""
import html
import logging
import secrets
import smtplib
import time
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core import signing
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone
from rest_framework import authentication, exceptions

from .models import AccountStatus, AppUser, EmailOtp, OtpPurpose

logger = logging.getLogger(__name__)


class EmailDeliveryError(exceptions.APIException):
    """Returned as clean JSON 503 when upstream email delivery fails or times out."""

    status_code = 503
    default_detail = "Unable to send the verification email right now. Please try again shortly."
    default_code = "email_unavailable"

TOKEN_SALT = "campus-qa-auth-v1"
AUTH_COOKIE_NAME = "campus_qa_session"
OTP_EXPIRY_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
DEFAULT_TOKEN_MAX_AGE = 60 * 60 * 24  # 24 hours
REMEMBER_TOKEN_MAX_AGE = 60 * 60 * 24 * 14  # 14 days


def issue_auth_token(user: AppUser, remember_me: bool = False) -> str:
    """Create a cryptographically signed, revocable token identifying an active user."""
    payload = {
        "uid": user.user_id,
        "role": user.role,
        "rem": bool(remember_me),
        "jti": secrets.token_hex(16),
        "iat": time.time(),
    }
    return signing.dumps(payload, salt=TOKEN_SALT)


def revoke_auth_token(token: str) -> None:
    """Revoke a single signed token by storing its jti in the shared cache until expiry."""
    if not token:
        return
    try:
        payload = signing.loads(token, salt=TOKEN_SALT, max_age=REMEMBER_TOKEN_MAX_AGE)
    except (signing.SignatureExpired, signing.BadSignature):
        return
    jti = payload.get("jti")
    if jti:
        ttl = REMEMBER_TOKEN_MAX_AGE if payload.get("rem") else DEFAULT_TOKEN_MAX_AGE
        cache.set(f"revoked_jti:{jti}", 1, timeout=ttl)


def revoke_all_user_tokens(user_id: int) -> None:
    """Invalidate all tokens issued for `user_id` before now (password reset / suspension)."""
    cache.set(f"user_revoked_before:{user_id}", time.time(), timeout=REMEMBER_TOKEN_MAX_AGE)


def decode_auth_token(token: str) -> AppUser:
    """Validate signature, expiration, and revocation status, then load the active AppUser."""
    try:
        # First verify signature without max_age to read remember_me flag safely
        raw = signing.loads(token, salt=TOKEN_SALT, max_age=REMEMBER_TOKEN_MAX_AGE)
        max_age = REMEMBER_TOKEN_MAX_AGE if raw.get("rem") else DEFAULT_TOKEN_MAX_AGE
        payload = signing.loads(token, salt=TOKEN_SALT, max_age=max_age)
    except signing.SignatureExpired as exc:
        raise exceptions.AuthenticationFailed("Session expired. Please sign in again.") from exc
    except signing.BadSignature as exc:
        raise exceptions.AuthenticationFailed("Invalid authentication token.") from exc

    jti = payload.get("jti")
    user_id = payload.get("uid")
    keys = [f"user_revoked_before:{user_id}"]
    if jti:
        keys.append(f"revoked_jti:{jti}")
    cached = cache.get_many(keys)
    if jti and cached.get(f"revoked_jti:{jti}"):
        raise exceptions.AuthenticationFailed("Session has been signed out. Please sign in again.")

    revoked_before = cached.get(f"user_revoked_before:{user_id}")
    iat = payload.get("iat")
    if revoked_before is not None and (iat is None or float(iat) < float(revoked_before)):
        raise exceptions.AuthenticationFailed("Session expired due to security update. Please sign in again.")

    try:
        user = AppUser.objects.select_related("department").get(pk=user_id)
    except AppUser.DoesNotExist as exc:
        raise exceptions.AuthenticationFailed("Account not found.") from exc

    if user.account_status != AccountStatus.ACTIVE:
        raise exceptions.AuthenticationFailed("Account is not active.")
    return user


class SignedTokenAuthentication(authentication.BaseAuthentication):
    """DRF authentication backend reading Bearer token or HttpOnly session cookie."""

    def authenticate(self, request):
        token = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        elif AUTH_COOKIE_NAME in request.COOKIES:
            token = request.COOKIES.get(AUTH_COOKIE_NAME)

        if not token:
            return None

        user = decode_auth_token(token)
        return (user, token)


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit numeric OTP code."""
    return f"{secrets.randbelow(1_000_000):06d}"


def create_and_send_otp(user: AppUser, purpose: str) -> EmailOtp:
    """Invalidate previous unused OTPs for this purpose, store hashed OTP, and send email."""
    now = timezone.now()
    EmailOtp.objects.filter(user=user, purpose=purpose, used_at__isnull=True).update(used_at=now)

    code = generate_otp_code()
    otp = EmailOtp.objects.create(
        user=user,
        otp_hash=make_password(code),
        purpose=purpose,
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
        attempts=0,
    )

    is_reg = purpose == OtpPurpose.REGISTRATION
    subject = (
        f"{code} is your AAU Campus Q&A verification code"
        if is_reg
        else f"{code} is your AAU Campus Q&A password reset code"
    )
    heading = "Verify your email" if is_reg else "Reset your password"
    lead = (
        "Use this code to finish signing up for AAU Campus Q&A."
        if is_reg
        else "Use this code to reset your AAU Campus Q&A password."
    )
    text_body = (
        f"Hello {user.full_name},\n\n"
        f"{lead}\n\n"
        f"{code}\n\n"
        f"This code expires in {OTP_EXPIRY_MINUTES} minutes.\n"
        f"If you did not request this, you can safely ignore this email.\n\n"
        f"— AAU Campus Q&A"
    )
    safe_name = html.escape(user.full_name)
    html_body = (
        "<!doctype html><html><body style=\"margin:0;padding:32px 16px;background:#f5f5f7;"
        "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;"
        "color:#1d1d1f;\">"
        "<div style=\"max-width:460px;margin:0 auto;background:#ffffff;border-radius:16px;"
        "border:1px solid #e5e5ea;padding:32px 28px;\">"
        "<p style=\"margin:0 0 8px;font-size:12px;font-weight:600;letter-spacing:0.06em;"
        "text-transform:uppercase;color:#6e6e73;\">AAU Campus Q&amp;A</p>"
        f"<h1 style=\"margin:0 0 12px;font-size:22px;font-weight:600;letter-spacing:-0.02em;\">{heading}</h1>"
        f"<p style=\"margin:0 0 24px;font-size:15px;line-height:1.5;color:#424245;\">"
        f"Hi {safe_name}, {lead}</p>"
        "<div style=\"background:#f5f5f7;border:1px solid #e5e5ea;border-radius:12px;"
        "padding:18px 16px;text-align:center;margin:0 0 20px;\">"
        "<span style=\"font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace;"
        "font-size:32px;font-weight:700;letter-spacing:8px;color:#1d1d1f;"
        f"-webkit-user-select:all;user-select:all;\">{code}</span>"
        "</div>"
        f"<p style=\"margin:0 0 6px;font-size:13px;color:#6e6e73;\">"
        f"Expires in {OTP_EXPIRY_MINUTES} minutes. Click or tap the code to select and copy.</p>"
        "<p style=\"margin:0;font-size:13px;color:#86868b;\">"
        "If you didn't request this, you can safely ignore this email.</p>"
        "</div></body></html>"
    )
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@aau.edu.et"),
        to=[user.email],
    )
    msg.attach_alternative(html_body, "text/html")
    try:
        msg.send(fail_silently=False)
    except (smtplib.SMTPException, OSError, TimeoutError, RuntimeError) as exc:
        logger.error("Failed to send OTP email (%s) to %s: %s", purpose, user.email, exc)
        raise EmailDeliveryError() from exc
    return otp


def verify_otp_code(user: AppUser, purpose: str, submitted_code: str) -> tuple[bool, str]:
    """Check submitted 6-digit OTP against latest active hashed record (max 5 attempts, 10 min)."""
    otp = (
        EmailOtp.objects.filter(user=user, purpose=purpose, used_at__isnull=True)
        .order_by("-expires_at")
        .first()
    )
    if not otp:
        return False, "No active verification code found. Please request a new code."

    if timezone.now() > otp.expires_at:
        return False, "This verification code has expired. Please request a new code."

    if otp.attempts >= OTP_MAX_ATTEMPTS:
        return False, "Maximum verification attempts exceeded. Please request a new code."

    if not check_password(submitted_code, otp.otp_hash):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        remaining = max(0, OTP_MAX_ATTEMPTS - otp.attempts)
        return False, f"Invalid verification code. {remaining} attempt(s) remaining."

    otp.used_at = timezone.now()
    otp.save(update_fields=["used_at"])
    return True, "Verification successful."
