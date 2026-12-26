from django.urls import path

from .views import (
    AnalyticsDashboardView,
    AnalyticsExportCsvView,
    FaqBulkImportView,
    FaqTemplateDownloadView,
)

urlpatterns = [
    path("admin/faqs/template/", FaqTemplateDownloadView.as_view(), name="admin-faq-template"),
    path("admin/faqs/import/", FaqBulkImportView.as_view(), name="admin-faq-import"),
    path("admin/analytics/", AnalyticsDashboardView.as_view(), name="admin-analytics"),
    path("admin/analytics/export/", AnalyticsExportCsvView.as_view(), name="admin-analytics-export"),
]
