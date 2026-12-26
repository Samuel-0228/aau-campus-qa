from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.utils import timezone

from apps.accounts.models import AppUser, UserRole
from apps.campus_extras.models import AcademicExperience, Deadline, FormTemplate
from apps.core.models import Course, Department


class Command(BaseCommand):
    help = "Idempotently seed pilot IS data for Phase 8 modules (templates, prerequisites, deadlines, experiences)."

    @transaction.atomic
    def handle(self, *args, **options):
        dept = Department.objects.filter(department_code="IS").first()
        admin = AppUser.objects.filter(role=UserRole.SYSTEM_ADMIN).first()
        if not dept or not admin:
            self.stderr.write("Ensure IS department and SYSTEM_ADMIN account exist first (seed_pilot & seed_admin).")
            return

        # 1. Guided Form Templates
        templates = [
            ("Add/Drop Course Form", 1, "/forms"),
            ("Semester & Graduation Clearance Checklist", 1, "/forms"),
            ("Makeup Final Exam Petition Form", 1, "/forms"),
            ("Prerequisite Waiver Request Form", 1, "/forms"),
        ]
        tpl_created = 0
        for name, ver, url in templates:
            _, created = FormTemplate.objects.get_or_create(
                form_name=name,
                version_no=ver,
                defaults={"file_url": url, "is_active": True, "department": dept},
            )
            tpl_created += int(created)

        # 2. IS Course Prerequisite Chain (curriculum 2026)
        courses = {c.course_code: c for c in Course.objects.filter(department=dept)}
        edges = [
            ("INFS2011", "INFS1011"),
            ("INFS2021", "INFS1011"),
            ("INFS2012", "INFS2011"),
            ("INFS3011", "INFS2021"),
            ("INFS3031", "INFS2011"),
            ("INFS3031", "INFS2021"),
            ("INFS4011", "INFS2012"),
            ("INFS4011", "INFS2021"),
        ]
        edge_created = 0
        with connection.cursor() as cur:
            for c_code, p_code in edges:
                if c_code in courses and p_code in courses:
                    cur.execute(
                        """
                        INSERT INTO course_prerequisite (course_id, prerequisite_id, curriculum_version)
                        VALUES (%s, %s, %s)
                        ON CONFLICT DO NOTHING;
                        """,
                        [courses[c_code].course_id, courses[p_code].course_id, "2026"],
                    )
                    edge_created += cur.rowcount

        # 3. Sample Upcoming Academic Deadlines
        now = timezone.now()
        deadlines = [
            ("Semester I Add/Drop Window Closes", "ADD_DROP", now + timedelta(days=7), None, None),
            ("INFS2021 ER & Normalization Lab Submission", "LAB", now + timedelta(days=12), "2ND", "INFS2021"),
            ("INFS3011 SAD Proposal Defense", "PROJECT", now + timedelta(days=21), "3RD", "INFS3011"),
            ("Final Exam Timetable Verification Cutoff", "EXAM", now + timedelta(days=35), None, None),
        ]
        dl_created = 0
        for title, dtype, due_at, yl, c_code in deadlines:
            if not Deadline.objects.filter(title=title, department=dept).exists():
                Deadline.objects.create(
                    title=title,
                    deadline_type=dtype,
                    due_at=due_at,
                    year_level=yl,
                    department=dept,
                    course=courses.get(c_code) if c_code else None,
                    created_by=admin,
                )
                dl_created += 1

        # 4. Starter Senior Experience Memory Bank entries
        experiences = [
            (
                "INFS2011",
                "STUDY_TIP",
                "Trace every loop and nested conditional on paper before running the code. Lab exams in INFS2011 check edge cases like empty lists and off-by-one bounds.",
            ),
            (
                "INFS2012",
                "EXAM_PREP",
                "Implement linked lists, stacks, queues, BST traversals, and BFS/DFS from scratch at least twice without autocomplete. Focus heavily on Big-O complexity proofs.",
            ),
            (
                "INFS2021",
                "LAB_ADVICE",
                "Build your ER diagram cleanly before touching SQL DDL. Always test CHECK constraints, foreign keys, and 3NF lossless joins directly in PostgreSQL using pgAdmin 4.",
            ),
            (
                "INFS3011",
                "PROJECT_TIP",
                "Keep requirement IDs (FR/NFR) consistent across your use-case specs, sequence diagrams, schema tables, and testing checklist so examiners can trace every deliverable.",
            ),
        ]
        exp_created = 0
        for c_code, cat, content in experiences:
            course = courses.get(c_code)
            if course and not AcademicExperience.objects.filter(course=course, content=content).exists():
                AcademicExperience.objects.create(
                    course=course,
                    user=admin,
                    category=cat,
                    content=content,
                    academic_year="2025/2026",
                    semester="I",
                )
                exp_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Phase 8 seed complete: {tpl_created} form templates, "
                f"{edge_created} prerequisite edges, {dl_created} deadlines, "
                f"{exp_created} experiences added."
            )
        )
