"""Sample data used by the project and by the evidence scripts."""

import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from trackup.storage import save_tasks  # noqa: E402
def build_sample_tasks():
    """Return a small, realistic set of student tasks."""
    raw = [
        # id, title, description, category, priority, due, status, completed
        ("T001", "Complete Python assignment", "Loops and functions worksheet",
         "Academic", "High", "2026-12-05", "Completed", "2026-12-03T18:30:00"),
        ("T002", "Prepare for Maths test", "Revise chapters 4 and 5",
         "Academic", "High", "2026-12-06", "Pending", None),
        ("T003", "Complete ML project", "Finish data cleaning and report",
         "Project", "Medium", "2026-12-08", "In Progress", None),
        ("T004", "Read a book", "Read two chapters of the novel",
         "Personal", "Low", "2026-12-10", "Pending", None),
        ("T005", "Revise SQL", "Practice SELECT and JOIN queries",
         "Academic", "Medium", "2026-12-07", "Completed", "2026-12-04T20:15:00"),
        ("T006", "Submit DBMS lab record", "Get the record signed by the teacher",
         "Academic", "High", "2026-12-02", "Completed", "2026-11-30T16:00:00"),
        ("T007", "Morning walk", "Walk for 30 minutes",
         "Health", "Low", "2026-12-05", "Completed", "2026-12-04T07:10:00"),
        ("T008", "Build portfolio page", "Add projects and contact section",
         "Project", "Medium", "2026-12-12", "In Progress", None),
        ("T009", "Buy stationery", "Notebook, pens and graph paper",
         "Personal", "Low", "2026-12-03", "Pending", None),
        ("T010", "Practice Python loops", "Solve ten loop exercises",
         "Academic", "Medium", "2026-11-29", "Completed", "2026-11-28T19:00:00"),
        ("T011", "Clean study table", "Organise books and notes",
         "Personal", "Low", "2026-11-30", "Completed", "2026-11-29T11:30:00"),
        ("T012", "Prepare seminar slides", "Make slides for the class seminar",
         "Project", "High", "2026-12-11", "Pending", None),
        ("T013", "Drink 8 glasses of water", "Track water intake for the day",
         "Health", "Medium", "2026-12-05", "Completed", "2026-12-03T21:00:00"),
        ("T014", "Revise English grammar", "Practise tenses and prepositions",
         "Academic", "Low", "2026-12-09", "Pending", None),
        ("T015", "Backup laptop files", "Copy important files to a pen drive",
         "Other", "Medium", "2026-12-01", "Completed", "2026-11-27T17:45:00"),
    ]

    tasks = []
    for row in raw:
        task_id, title, description, category, priority, due, status, completed = row
        created = datetime(2026, 11, 25, 9, 0)
        tasks.append(
            {
                "task_id": task_id,
                "title": title,
                "description": description,
                "category": category,
                "priority": priority,
                "due_date": due,
                "status": status,
                "created_at": created.isoformat(),
                "completed_at": completed,
            }
        )
    return tasks


def main():
    """Write the sample tasks to data/tasks.json."""
    path = save_tasks(build_sample_tasks())
    print(f"Created {len(build_sample_tasks())} sample tasks in {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
