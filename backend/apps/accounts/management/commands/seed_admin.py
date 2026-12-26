from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import AccountStatus, AppUser, UserPreference, UserRole
from apps.core.models import Department


class Command(BaseCommand):
    help = "Create or update a local pilot SYSTEM_ADMIN account for testing FRM-10 approvals."

    def add_arguments(self, parser):
        parser.add_argument("--email", default="admin@aau.edu.et")
        parser.add_argument("--name", default="Pilot System Admin")
        parser.add_argument("--password", default="AdminPass123")

    @transaction.atomic
    def handle(self, *args, **options):
        dept, _ = Department.objects.get_or_create(
            department_code="IS",
            defaults={"department_name": "School of Information Science", "is_active": True},
        )
        email = options["email"].strip().lower()
        user, created = AppUser.objects.update_or_create(
            email=email,
            defaults={
                "full_name": options["name"],
                "password_hash": make_password(options["password"]),
                "role": UserRole.SYSTEM_ADMIN,
                "account_status": AccountStatus.ACTIVE,
                "is_email_verified": True,
                "department": dept,
            },
        )
        UserPreference.objects.get_or_create(user=user)
        self.stdout.write(
            f"{'Created' if created else 'Updated'} SYSTEM_ADMIN account: {user.email}"
        )
