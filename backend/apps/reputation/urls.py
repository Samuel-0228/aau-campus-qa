from django.urls import path

from .views import (
    AnswerVerificationHistoryView,
    AnswerVerifyView,
    AnswerVoteView,
    ProfileSummaryView,
)

urlpatterns = [
    path("answers/<int:answer_id>/vote/", AnswerVoteView.as_view(), name="answer-vote"),
    path("answers/<int:answer_id>/verify/", AnswerVerifyView.as_view(), name="answer-verify"),
    path(
        "answers/<int:answer_id>/verifications/",
        AnswerVerificationHistoryView.as_view(),
        name="answer-verifications",
    ),
    path("profile/summary/", ProfileSummaryView.as_view(), name="profile-summary"),
]
