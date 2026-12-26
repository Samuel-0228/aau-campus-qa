from django.urls import path

from .views import CourseListView, DepartmentListView, TagListView, health_check

urlpatterns = [
    path("health/", health_check, name="api-health"),
    path("departments/", DepartmentListView.as_view(), name="department-list"),
    path("courses/", CourseListView.as_view(), name="course-list"),
    path("tags/", TagListView.as_view(), name="tag-list"),
]
