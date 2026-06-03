from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"

FILES = [
    "users.json",
    "stores.json",
    "assignments.json",
    "assignment_submissions.json",
    "quizzes.json",
    "quiz_attempts.json",
    "targets.json",
    "attendance.json",
    "attendance_corrections.json",
    "documents.json",
    "todos.json",
    "announcements.json",
    "reminders.json",
    "tickets.json",
    "checklists.json",
    "checklist_responses.json",
    "notifications.json",
    "courses.json",
    "course_progress.json",
    "learning_paths.json",
    "learning_path_progress.json",
    "duties.json",
    "certificates.json",
    "audit_logs.json",
]

STORAGE_DIR.mkdir(exist_ok=True)

for filename in FILES:
    path = STORAGE_DIR / filename
    if not path.exists():
        path.write_text(json.dumps([], indent=2), encoding="utf-8")
        print(f"Created: {filename}")
    else:
        print(f"Exists:  {filename}")

print("\nStorage setup complete.")
