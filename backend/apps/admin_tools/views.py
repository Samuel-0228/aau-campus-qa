"""API views for CSV FAQ Bulk Import (FRM-08) and Analytics / System Health (RPT-05)."""
import csv

from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.auth import SignedTokenAuthentication
from apps.accounts.permissions import IsDeptOrSystemAdmin

from .analytics import get_analytics_payload
from .faq_import import (
    CsvValidationError,
    build_sample_csv,
    import_faqs_from_csv_bytes,
)


class FaqTemplateDownloadView(APIView):
    """GET: Download UTF-8 BOM sample CSV template for FRM-08 FAQ bulk import."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsDeptOrSystemAdmin]

    def get(self, request):
        content = build_sample_csv()
        response = HttpResponse(content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="aau-faq-import-template.csv"'
        return response


class FaqBulkImportView(APIView):
    """POST: Upload UTF-8 CSV (<=5MB, <=500 rows) to validate (dry_run) or import FAQs (FRM-08)."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsDeptOrSystemAdmin]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response(
                {"detail": "Please upload a CSV file using the 'file' form field."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        filename = getattr(upload, "name", "upload.csv") or "upload.csv"
        if not filename.lower().endswith(".csv"):
            return Response(
                {"detail": "Only .csv files are accepted for FAQ bulk import."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dry_run_raw = str(request.data.get("dry_run", "false")).strip().lower()
        dry_run = dry_run_raw in ("true", "1", "yes", "on")

        try:
            raw_bytes = upload.read()
            result = import_faqs_from_csv_bytes(
                raw_bytes=raw_bytes,
                actor=request.user,
                dry_run=dry_run,
                filename=filename,
            )
        except CsvValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        http_status = status.HTTP_200_OK if dry_run else status.HTTP_201_CREATED
        return Response(result, status=http_status)


class AnalyticsDashboardView(APIView):
    """GET: RPT-05 Analytics & System Health dashboard data."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsDeptOrSystemAdmin]

    def get(self, request):
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        payload = get_analytics_payload(
            user=request.user,
            date_from_raw=date_from,
            date_to_raw=date_to,
        )
        return Response(payload)


class AnalyticsExportCsvView(APIView):
    """GET: Export RPT-05 analytics summary as UTF-8 BOM CSV."""

    authentication_classes = [SignedTokenAuthentication]
    permission_classes = [IsDeptOrSystemAdmin]

    def get(self, request):
        data = get_analytics_payload(
            user=request.user,
            date_from_raw=request.query_params.get("date_from"),
            date_to_raw=request.query_params.get("date_to"),
        )
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="campus-qa-analytics.csv"'
        response.write("\ufeff")

        writer = csv.writer(response)
        writer.writerow(["section", "metric", "value"])
        writer.writerow(["meta", "scope", data["scope"]])
        writer.writerow(["meta", "generated_at", data["generated_at"]])
        writer.writerow(["meta", "date_from", data["date_from"] or "all"])
        writer.writerow(["meta", "date_to", data["date_to"] or "all"])
        for k, v in data["overview"].items():
            if not isinstance(v, dict):
                writer.writerow(["overview", k, v])
        for role, cnt in data["overview"]["users_by_role"].items():
            writer.writerow(["users_by_role", role, cnt])
        for t in data["top_tags"]:
            writer.writerow(["top_tags", t["tag_name"], t["question_count"]])
        for c in data["top_courses"]:
            writer.writerow(["top_courses", f"{c['course_code']} - {c['course_name']}", c["question_count"]])
        for row in data["activity_trend"]:
            writer.writerow(["activity_trend", row["date"], f"Q:{row['questions']} A:{row['answers']}"])
        writer.writerow(["system_health", "database_status", data["system_health"]["database_status"]])
        writer.writerow(["system_health", "database_size", data["system_health"]["database_size"]])
        writer.writerow(["system_health", "search_mode", data["system_health"]["search_mode"]])
        writer.writerow(["system_health", "embedding_coverage_pct", data["system_health"]["embedding_coverage_pct"]])
        return response
