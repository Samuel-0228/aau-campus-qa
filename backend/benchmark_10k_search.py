"""NFR-01 / NFR-02 scale benchmark: tests search & similar latency with 10,000 stored questions.

Inserts 10,000 synthetic questions inside a single transaction, runs ANALYZE,
measures English, Amharic, Latin-Amharic, and similar-question p50/p95 latency,
and ROLLS BACK cleanly so the live campus_qa database is completely untouched!
"""
import os
import statistics
import sys
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import connection, transaction
from django.test.utils import setup_test_environment
from rest_framework.test import APIClient

from apps.accounts.models import AppUser
from apps.core.models import Course, Department
from apps.qa.models import Question

setup_test_environment()


def measure(fn, runs: int = 10):
    fn()  # warm-up
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    return round(statistics.median(times), 2), round(times[int(len(times) * 0.95) - 1], 2)


def main():
    admin = AppUser.objects.first()
    dept = Department.objects.get(department_code="IS")
    course = Course.objects.filter(department=dept).first()
    base_count = Question.objects.count()
    needed = max(0, 10000 - base_count)
    client = APIClient()

    print(f"Base corpus: {base_count} questions. Inserting {needed} temporary rows inside rollback txn...")

    class _Rollback(Exception):
        pass

    try:
        with transaction.atomic():
            with connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO question (title, body_markdown, status, user_id, department_id, course_id, search_text)
                    SELECT
                        'Synthetic bench question #' || g || ' topic ' ||
                        CASE WHEN g %% 3 = 0 THEN 'registration portal mezgeba'
                             WHEN g %% 3 = 1 THEN 'add drop prerequisite course'
                             ELSE 'exam clearance graduation lab' END,
                        'Benchmark payload text for row ' || g || ' covering INFS courses and AAU procedures.',
                        'OPEN'::question_status,
                        %s, %s, %s,
                        'synthetic bench question ' || g || ' ' ||
                        CASE WHEN g %% 3 = 0 THEN 'registration portal mezgeba ምዝገባ'
                             WHEN g %% 3 = 1 THEN 'add drop prerequisite course ቅድመ ሁኔታ'
                             ELSE 'exam clearance graduation lab ፈተና' END
                    FROM generate_series(1, %s) AS g;
                    """,
                    [admin.user_id, dept.department_id, course.course_id if course else None, needed],
                )
                cur.execute("SELECT COUNT(*) FROM question;")
                total = int(cur.fetchone()[0])
                print(f"Total rows during benchmark: {total}")

            en_p50, en_p95 = measure(lambda: client.get("/api/v1/search/?q=registration+portal"))
            am_p50, am_p95 = measure(lambda: client.get("/api/v1/search/?q=ምዝገባ"))
            lt_p50, lt_p95 = measure(lambda: client.get("/api/v1/search/?q=mezgeba"))
            sim_p50, sim_p95 = measure(lambda: client.get("/api/v1/search/similar/?title=how+to+complete+course+registration"))

            print("\n=== NFR-01 / NFR-02 Results at 10,000 Stored Questions ===")
            print(f"  English search  ('registration portal') : p50={en_p50:6.2f} ms | p95={en_p95:6.2f} ms (NFR-01 < 1000 ms)")
            print(f"  Amharic search  ('ምዝገባ')                 : p50={am_p50:6.2f} ms | p95={am_p95:6.2f} ms (NFR-01 < 1000 ms)")
            print(f"  Latin-Amharic   ('mezgeba')              : p50={lt_p50:6.2f} ms | p95={lt_p95:6.2f} ms (NFR-01 < 1000 ms)")
            print(f"  Similar check   (title suggestion)       : p50={sim_p50:6.2f} ms | p95={sim_p95:6.2f} ms (NFR-02 target < 50 ms)")

            ok = en_p95 < 1000 and am_p95 < 1000 and lt_p95 < 1000
            raise _Rollback() if ok else RuntimeError(f"NFR-01 latency exceeded 1000 ms: en={en_p95}, am={am_p95}, lt={lt_p95}")
    except _Rollback:
        pass

    after_count = Question.objects.count()
    print(f"\nRolled back cleanly. Question count restored: {after_count} (expected {base_count}).")
    sys.exit(0 if after_count == base_count else 1)


if __name__ == "__main__":
    main()
