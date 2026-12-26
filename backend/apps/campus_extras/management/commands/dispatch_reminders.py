from django.core.management.base import BaseCommand

from apps.campus_extras.helpers import dispatch_due_reminders


class Command(BaseCommand):
    help = "Dispatch all due PENDING deadline reminders (in-app & Telegram fallback)."

    def handle(self, *args, **options):
        summary = dispatch_due_reminders()
        self.stdout.write(
            f"Reminder dispatch complete: processed={summary['processed']}, "
            f"sent={summary['sent']}, failed={summary['failed']}."
        )
