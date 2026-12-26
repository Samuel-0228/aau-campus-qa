from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import AppUser, UserRole
from apps.admin_tools.faq_import import CsvValidationError, import_faqs_from_csv_bytes


class Command(BaseCommand):
    help = "Seed pilot FAQ dataset from UTF-8 CSV (defaults to sql/pilot_faqs_100.csv)."

    def add_arguments(self, parser):
        default_csv = Path(settings.BASE_DIR).parent / "sql" / "pilot_faqs_100.csv"
        parser.add_argument("--file", default=str(default_csv), help="Path to UTF-8 CSV FAQ file.")
        parser.add_argument("--email", default="admin@aau.edu.et", help="SYSTEM_ADMIN author email.")
        parser.add_argument("--dry-run", action="store_true", help="Validate without inserting rows.")

    def handle(self, *args, **options):
        csv_path = Path(options["file"])
        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        actor = AppUser.objects.filter(
            email=options["email"].strip().lower(),
            role=UserRole.SYSTEM_ADMIN,
        ).first()
        if not actor:
            raise CommandError(
                f"SYSTEM_ADMIN account '{options['email']}' not found. Run `python manage.py seed_admin` first."
            )

        try:
            result = import_faqs_from_csv_bytes(
                raw_bytes=csv_path.read_bytes(),
                actor=actor,
                dry_run=bool(options["dry_run"]),
                filename=csv_path.name,
            )
        except CsvValidationError as exc:
            raise CommandError(str(exc)) from exc

        if result["dry_run"]:
            self.stdout.write(
                f"Dry run complete: {result['total_rows']} rows checked, "
                f"{result['would_import_count']} ready, "
                f"{result['skipped_duplicates']} duplicates, "
                f"{result['error_count']} errors."
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"FAQ import complete: {result['imported_count']} imported, "
                    f"{result['skipped_duplicates']} duplicates skipped, "
                    f"{result['error_count']} errors (total {result['total_rows']} rows)."
                )
            )
        if result["errors"]:
            for err in result["errors"][:10]:
                self.stderr.write(f"  Row {err['row']}: {'; '.join(err['errors'])}")
