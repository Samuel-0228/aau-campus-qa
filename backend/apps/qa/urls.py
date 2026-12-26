from django.urls import path

from .views import (
    AnswerAcceptView,
    AnswerCreateView,
    AnswerEditView,
    AnswerRevisionsView,
    QuestionDetailView,
    QuestionFollowToggleView,
    QuestionListCreateView,
    QuestionRevisionsView,
)

urlpatterns = [
    path("questions/", QuestionListCreateView.as_view(), name="question-list-create"),
    path("questions/<int:question_id>/", QuestionDetailView.as_view(), name="question-detail"),
    path("questions/<int:question_id>/follow/", QuestionFollowToggleView.as_view(), name="question-follow"),
    path("questions/<int:question_id>/revisions/", QuestionRevisionsView.as_view(), name="question-revisions"),
    path("questions/<int:question_id>/answers/", AnswerCreateView.as_view(), name="answer-create"),
    path("answers/<int:answer_id>/", AnswerEditView.as_view(), name="answer-edit"),
    path("answers/<int:answer_id>/accept/", AnswerAcceptView.as_view(), name="answer-accept"),
    path("answers/<int:answer_id>/revisions/", AnswerRevisionsView.as_view(), name="answer-revisions"),
]
