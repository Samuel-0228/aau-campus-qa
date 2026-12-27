from django.urls import path

from .views import (
    AdminReviewUserView,
    AdminUsersListView,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MeView,
    PreferencesView,
    RegisterView,
    ResendOtpView,
    ResetPasswordView,
    TelegramConnectView,
    TelegramLinkView,
    TelegramWebhookView,
    VerifyOtpView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("verify-otp/", VerifyOtpView.as_view(), name="auth-verify-otp"),
    path("resend-otp/", ResendOtpView.as_view(), name="auth-resend-otp"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("preferences/", PreferencesView.as_view(), name="auth-preferences"),
    path("preferences/telegram/", TelegramLinkView.as_view(), name="auth-telegram"),
    path("preferences/telegram/connect/", TelegramConnectView.as_view(), name="auth-telegram-connect"),
    path("telegram/webhook/", TelegramWebhookView.as_view(), name="auth-telegram-webhook"),
    path("admin/users/", AdminUsersListView.as_view(), name="auth-admin-users"),
    path("admin/users/<int:user_id>/review/", AdminReviewUserView.as_view(), name="auth-admin-review"),
]
