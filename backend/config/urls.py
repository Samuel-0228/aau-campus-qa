from django.contrib import admin
from django.urls import include, path

from apps.qa.media_views import DiagramMediaView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.qa.urls")),
    path("api/v1/", include("apps.reputation.urls")),
    path("api/v1/", include("apps.search.urls")),
    path("api/v1/", include("apps.community.urls")),
    path("api/v1/", include("apps.admin_tools.urls")),
    path("api/v1/", include("apps.campus_extras.urls")),
    # Safe diagram serving works in both DEBUG=True and DEBUG=False without exposing resources/
    path("api/v1/media/diagrams/<str:filename>", DiagramMediaView.as_view(), name="diagram-media"),
]
