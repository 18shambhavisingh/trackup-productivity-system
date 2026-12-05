"""Task rules and operations for Track Up."""

from datetime import date, datetime

CATEGORIES = ("Academic", "Personal", "Project", "Health", "Other")
PRIORITIES = ("High", "Medium", "Low")
STATUSES = ("Pending", "In Progress", "Completed")

DATE_FORMAT = "%Y-%m-%d"
TITLE_MIN = 3
TITLE_MAX = 80

# Prompts used by the update menu.
FIELD_PROMPTS = {
    "title": "Task name",
    "description": "Description",
    "category": "Category (" + "/".join(CATEGORIES) + ")",
    "priority": "Priority (" + "/".join(PRIORITIES) + ")",
    "due_date": "Due date (YYYY-MM-DD)",
    "status": "Status (" + "/".join(STATUSES) + ")",
}


class TaskError(Exception):
    """Raised when a task is invalid or cannot be found."""


def timestamp():
    """Return the current date and time without fractions of a second."""
    return datetime.now().replace(microsecond=0).isoformat()


def clean_title(value):
    """Return a tidy title or raise TaskError."""
    title = " ".join(str(value).split())
    if len(title) < TITLE_MIN:
        raise TaskError(f"Title must be at least {TITLE_MIN} characters long.")
    if len(title) > TITLE_MAX:
        raise TaskError(f"Title must be {TITLE_MAX} characters or fewer.")
    return title


def clean_date(value):
    """Return a real ISO date or raise TaskError."""
    try:
        day = datetime.strptime(str(value).strip(), DATE_FORMAT).date()
    except (TypeError, ValueError):
        raise TaskError("Use a real date in YYYY-MM-DD format.") from None
    return day.isoformat()


def clean_choice(value, options, label):
    """Match value to one of the allowed options and return its proper form."""
    for option in options:
        if str(value).strip().lower() == option.lower():
            return option
    raise TaskError(f"{label} must be one of: {', '.join(options)}.")


def next_id(rows):
    """Return the next free ID, such as T016."""
    used = [
        int(row["task_id"][1:])
        for row in rows
        if str(row.get("task_id", ""))[1:].isdigit()
    ]
    return f"T{max(used, default=0) + 1:03d}"


def validate(task):
    """Check a task dictionary and fill in the optional fields."""
    for field in ("task_id", "title", "category", "priority", "due_date", "status"):
        if field not in task:
            raise TaskError(f"Missing {field}.")

    task["title"] = clean_title(task["title"])
    task["category"] = clean_choice(task["category"], CATEGORIES, "Category")
    task["priority"] = clean_choice(task["priority"], PRIORITIES, "Priority")
    task["status"] = clean_choice(task["status"], STATUSES, "Status")
    task["due_date"] = clean_date(task["due_date"])
    task.setdefault("description", "")
    task.setdefault("created_at", timestamp())
    task.setdefault("completed_at", None)

    if task["status"] == "Completed" and not task["completed_at"]:
        task["completed_at"] = timestamp()
    if task["status"] != "Completed":
        task["completed_at"] = None
    return task


def create(
    rows,
    title,
    description="",
    category="Academic",
    priority="Medium",
    due_date=None,
    status="Pending",
):
    """Create a task, add it to rows and return it."""
    task = validate(
        {
            "task_id": next_id(rows),
            "title": title,
            "description": description,
            "category": category,
            "priority": priority,
            "due_date": due_date or date.today().isoformat(),
            "status": status,
            "created_at": timestamp(),
            "completed_at": timestamp() if status == "Completed" else None,
        }
    )
    rows.append(task)
    return task


def edit(task, **changes):
    """Change one or more fields of task and return the updated task."""
    updated = dict(task)
    updated.update(changes)
    if "status" in changes:
        if updated["status"] == "Completed" and not updated.get("completed_at"):
            updated["completed_at"] = timestamp()
        elif updated["status"] != "Completed":
            updated["completed_at"] = None
    updated = validate(updated)
    task.clear()
    task.update(updated)
    return task


def find(rows, task_id):
    """Return the task with task_id or raise TaskError."""
    wanted = str(task_id).strip().upper()
    for task in rows:
        if str(task.get("task_id", "")).upper() == wanted:
            return task
    raise TaskError(f"No task found with ID {task_id}.")


def remove(rows, task_id):
    """Delete a task from rows and return it."""
    task = find(rows, task_id)
    rows.remove(task)
    return task


def search(rows, keyword):
    """Return tasks that contain keyword in one of their text fields."""
    keyword = str(keyword).strip().lower()
    if not keyword:
        return []
    results = []
    for task in rows:
        text = " ".join(
            str(task.get(field, ""))
            for field in (
                "task_id",
                "title",
                "description",
                "category",
                "priority",
                "status",
            )
        ).lower()
        if keyword in text:
            results.append(task)
    return results


def overdue(task, today=None):
    """Return True when an unfinished task is past its due date."""
    if task.get("status") == "Completed":
        return False
    try:
        due = date.fromisoformat(str(task.get("due_date", "")))
    except ValueError:
        return False
    return due < (today or date.today())


def ordered(rows):
    """Sort tasks by status, due date, priority and title."""
    priority_order = {name: index for index, name in enumerate(PRIORITIES)}
    return sorted(
        rows,
        key=lambda task: (
            task.get("status") == "Completed",
            str(task.get("due_date", "")),
            priority_order.get(task.get("priority"), len(PRIORITIES)),
            str(task.get("title", "")).lower(),
        ),
    )
