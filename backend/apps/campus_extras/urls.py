from django.urls import path

from .views import (
    CourseResourceDownloadView,
    CourseResourceListCreateView,
    CourseResourceReviewView,
    CourseResourceWithdrawView,
    DeadlineDetailView,
    DeadlineListCreateView,
    DeadlineSubscribeReminderView,
    DispatchRemindersView,
    ExperienceDeleteView,
    ExperienceListCreateView,
    ExperienceUpvoteView,
    FormSubmissionCheckView,
    FormSubmissionListCreateView,
    FormTemplateListCreateView,
    FormVerifyLookupView,
    FormVerifyQrView,
    MyRemindersView,
    PlannerCourseUpdateView,
    PlannerOverviewView,
    PrerequisiteEdgeManageView,
)

urlpatterns = [
    # Module 1: Experience Memory Bank
    path("experiences/", ExperienceListCreateView.as_view(), name="experience-list-create"),
    path("experiences/<int:experience_id>/", ExperienceDeleteView.as_view(), name="experience-delete"),
    path("experiences/<int:experience_id>/upvote/", ExperienceUpvoteView.as_view(), name="experience-upvote"),
    # Module 2: Course Resources
    path("resources/", CourseResourceListCreateView.as_view(), name="resource-list-create"),
    path("resources/<int:resource_id>/download/", CourseResourceDownloadView.as_view(), name="resource-download"),
    path("resources/<int:resource_id>/review/", CourseResourceReviewView.as_view(), name="resource-review"),
    path("resources/<int:resource_id>/withdraw/", CourseResourceWithdrawView.as_view(), name="resource-withdraw"),
    # Module 3: Guided Forms & UUID Verification
    path("forms/templates/", FormTemplateListCreateView.as_view(), name="form-templates"),
    path("forms/submissions/", FormSubmissionListCreateView.as_view(), name="form-submissions"),
    path("forms/verify/<uuid:reference_id>/", FormVerifyLookupView.as_view(), name="form-verify"),
    path("forms/verify/<uuid:reference_id>/qr/", FormVerifyQrView.as_view(), name="form-verify-qr"),
    path("forms/submissions/<uuid:reference_id>/check/", FormSubmissionCheckView.as_view(), name="form-check"),
    # Module 4: Academic Deadlines & Reminders
    path("deadlines/", DeadlineListCreateView.as_view(), name="deadline-list-create"),
    path("deadlines/<int:deadline_id>/", DeadlineDetailView.as_view(), name="deadline-detail"),
    path("deadlines/<int:deadline_id>/remind/", DeadlineSubscribeReminderView.as_view(), name="deadline-remind"),
    path("reminders/mine/", MyRemindersView.as_view(), name="reminders-mine"),
    path("admin/reminders/dispatch/", DispatchRemindersView.as_view(), name="admin-reminders-dispatch"),
    # Module 5: Prerequisite Visualizer & Semester Planner
    path("planner/", PlannerOverviewView.as_view(), name="planner-overview"),
    path("planner/courses/<int:course_id>/", PlannerCourseUpdateView.as_view(), name="planner-course-update"),
    path("planner/prerequisites/", PrerequisiteEdgeManageView.as_view(), name="planner-prerequisites"),
]
