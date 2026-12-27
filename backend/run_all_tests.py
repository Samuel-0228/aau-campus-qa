"""Unified automated test runner for Phases 1 through 9."""
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PYTHON = sys.executable

STEPS = [
    ("Django system check", [PYTHON, str(BASE / "manage.py"), "check"]),
    ("Phases 1–6 comprehensive suite", [PYTHON, str(BASE / "verify_all_phases_1_to_6.py")]),
    ("Phase 7 (FAQ Bulk Import & Analytics)", [PYTHON, str(BASE / "verify_phase_7.py")]),
    ("Phase 8 (5 Additional Campus Modules)", [PYTHON, str(BASE / "verify_phase_8.py")]),
    ("Phase 9 (Hardening, Integrity & Benchmarks)", [PYTHON, str(BASE / "verify_phase_9.py")]),
]


def main():
    # Isolate automated tests from external quotas (Apps Script relay, Telegram API, Upstash Redis)
    # while still running against the live PostgreSQL `campus_qa_app` role.
    test_env = os.environ.copy()
    test_env["EMAIL_BACKEND"] = "django.core.mail.backends.locmem.EmailBackend"
    test_env["EMAIL_RELAY_URL"] = ""
    test_env["EMAIL_RELAY_SECRET"] = ""
    test_env["TELEGRAM_BOT_TOKEN"] = ""
    test_env["TELEGRAM_WEBHOOK_SECRET"] = ""
    test_env["REDIS_URL"] = ""

    print("=================================================================")
    print("  AAU Campus Q&A Forum — Full Automated Test Runner (Phases 1–9)")
    print("=================================================================")
    failed = []
    for label, cmd in STEPS:
        print(f"\n>>> Running: {label}")
        res = subprocess.run(cmd, cwd=str(BASE), env=test_env)
        if res.returncode != 0:
            failed.append(label)
            print(f"!!! FAILED: {label} (exit {res.returncode})")

    print("\n=================================================================")
    if failed:
        print(f"  RESULT: FAILED ({len(failed)} step(s): {', '.join(failed)})")
        sys.exit(1)
    print(f"  RESULT: ALL {len(STEPS)} SUITES PASSED CLEANLY")
    print("=================================================================")


if __name__ == "__main__":
    main()
