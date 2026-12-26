from django.urls import path

from .views import (
    AntiAbuseSummaryView,
    ContentFlagCreateView,
    ModerationFlagExportView,
    ModerationFlagListView,
    ModerationFlagReviewView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
    OfficialNoticeDetailView,
    OfficialNoticeListCreateView,
    RecalculateReputationView,
)

urlpatterns = [
    path("notices/", OfficialNoticeListCreateView.as_view(), name="notice-list-create"),
    path("notices/<int:notice_id>/", OfficialNoticeDetailView.as_view(), name="notice-detail"),
    path("flags/", ContentFlagCreateView.as_view(), name="flag-create"),
    path("moderation/flags/", ModerationFlagListView.as_view(), name="moderation-flags"),
    path("moderation/flags/export/", ModerationFlagExportView.as_view(), name="moderation-flags-export"),
    path("moderation/flags/<int:flag_id>/review/", ModerationFlagReviewView.as_view(), name="moderation-flag-review"),
    path("moderation/anti-abuse/", AntiAbuseSummaryView.as_view(), name="moderation-anti-abuse"),
    path(
        "moderation/users/<int:user_id>/recalculate-reputation/",
        RecalculateReputationView.as_view(),
        name="moderation-recalc-rep",
    ),
    path("notifications/", NotificationListView.as_view(), name="notification-list"),
    path("notifications/read-all/", NotificationMarkAllReadView.as_view(), name="notification-read-all"),
    path("notifications/<int:notification_id>/read/", NotificationMarkReadView.as_view(), name="notification-mark-read"),
]
