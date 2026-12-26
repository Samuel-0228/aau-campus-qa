from django.core.management.base import BaseCommand
from django.db import transaction

from apps.core.models import Course, Department, Tag

PILOT_COURSES = [
    ("INFS1011", "Introduction to Information Science"),
    ("INFS2011", "Fundamentals of Programming I"),
    ("INFS2012", "Data Structures and Algorithms"),
    ("INFS2021", "Fundamentals of Database Systems"),
    ("INFS3011", "Systems Analysis and Design"),
    ("INFS3021", "Computer Networking and Security"),
    ("INFS3031", "Web Programming and Design"),
    ("INFS4011", "Information Retrieval Systems"),
]

PILOT_TAGS = [
    "Registration",
    "AddDrop",
    "Prerequisites",
    "Exams",
    "Clearance",
    "Graduation",
    "LabManual",
    "Grading",
    "Portal",
    "Scholarship",
]


class Command(BaseCommand):
    help = "Idempotently seed the School of Information Science pilot department, courses, and tags."

    @transaction.atomic
    def handle(self, *args, **options):
        dept, created = Department.objects.get_or_create(
            department_code="IS",
            defaults={"department_name": "School of Information Science", "is_active": True},
        )
        self.stdout.write(
            f"{'Created' if created else 'Existing'} department: {dept.department_code} — {dept.department_name}"
        )

        course_created_count = 0
        for code, name in PILOT_COURSES:
            _, c_created = Course.objects.get_or_create(
                course_code=code,
                defaults={"course_name": name, "department": dept},
            )
            if c_created:
                course_created_count += 1
        self.stdout.write(f"Courses seeded: {course_created_count} new, {len(PILOT_COURSES)} total pilot courses.")

        tag_created_count = 0
        for tag_name in PILOT_TAGS:
            _, t_created = Tag.objects.get_or_create(tag_name=tag_name)
            if t_created:
                tag_created_count += 1
        self.stdout.write(f"Tags seeded: {tag_created_count} new, {len(PILOT_TAGS)} total pilot tags.")
