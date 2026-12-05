"""Validation and the task operations used by the menu.

Tasks are plain dictionaries. Keeping them as dictionaries makes it easy to
save the whole list to JSON and to read it back later.
"""

from datetime import date, datetime

from .config import (
    CATEGORIES,
    DATE_FORMAT,
    PRIORITIES,
    STATUSES,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
)


class ValidationError(Exception):
    """Raised when the user enters something that is not allowed."""


class TaskNotFoundError(Exception):
    """Raised when no task matches the given task ID."""


def parse_date(text):
    """Turn a YYYY-MM-DD string into a date, or raise ValidationError."""
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except (ValueError, AttributeError) as error:
        raise ValidationError(
            "Invalid date. Please use YYYY-MM-DD, for example 2026-12-05."
        ) from error


def validate_title(title):
    """Return a cleaned title or raise ValidationError."""
    title = " ".join(str(title).split())
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError(
            f"Title must be at least {TITLE_MIN_LENGTH} characters long."
        )
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError(
            f"Title must be {TITLE_MAX_LENGTH} characters or fewer."
        )
    return title


def validate_choice(value, options, label):
    """Match *value* to one of *options* (ignoring case) and return it."""
    for option in options:
        if str(value).strip().lower() == option.lower():
            return option
    raise ValidationError(f"{label} must be one of: {', '.join(options)}.")


def next_task_id(tasks):
    """Return the next free ID, such as T001 or T016."""
    numbers = []
    for task in tasks:
        number = str(task.get("task_id", ""))[1:]
        if number.isdigit():
            numbers.append(int(number))
    return f"T{max(numbers, default=0) + 1:03d}"


def add_task(tasks, title, description, category, priority, due_date, status):
    """Create a task, add it to *tasks* and return it."""
    title = validate_title(title)
    category = validate_choice(category, CATEGORIES, "Category")
    priority = validate_choice(priority, PRIORITIES, "Priority")
    status = validate_choice(status, STATUSES, "Status")
    if isinstance(due_date, str):
        due_date = parse_date(due_date)

    now = datetime.now().replace(microsecond=0)
    task = {
        "task_id": next_task_id(tasks),
        "title": title,
        "description": str(description).strip(),
        "category": category,
        "priority": priority,
        "due_date": due_date.isoformat(),
        "status": status,
        "created_at": now.isoformat(),
        "completed_at": now.isoformat() if status == "Completed" else None,
    }
    tasks.append(task)
    return task


def find_task(tasks, task_id):
    """Return the task with *task_id* or raise TaskNotFoundError."""
    wanted = str(task_id).strip().upper()
    for task in tasks:
        if str(task.get("task_id", "")).upper() == wanted:
            return task
    raise TaskNotFoundError(f"No task found with ID {task_id}.")


def update_task(tasks, task_id, **changes):
    """Change one or more fields of a task and return the updated task."""
    task = find_task(tasks, task_id)

    if "title" in changes:
        task["title"] = validate_title(changes["title"])
    if "description" in changes:
        task["description"] = str(changes["description"]).strip()
    if "category" in changes:
        task["category"] = validate_choice(
            changes["category"], CATEGORIES, "Category"
        )
    if "priority" in changes:
        task["priority"] = validate_choice(
            changes["priority"], PRIORITIES, "Priority"
        )
    if "due_date" in changes:
        due_date = changes["due_date"]
        if isinstance(due_date, str):
            due_date = parse_date(due_date)
        task["due_date"] = due_date.isoformat()
    if "status" in changes:
        status = validate_choice(changes["status"], STATUSES, "Status")
        task["status"] = status
        if status == "Completed":
            if not task.get("completed_at"):
                task["completed_at"] = datetime.now().replace(
                    microsecond=0
                ).isoformat()
        else:
            task["completed_at"] = None
    return task


def delete_task(tasks, task_id):
    """Remove a task from *tasks* and return it."""
    task = find_task(tasks, task_id)
    tasks.remove(task)
    return task


def search_tasks(tasks, keyword):
    """Return every task that contains *keyword* in one of its text fields."""
    keyword = str(keyword).strip().lower()
    if not keyword:
        return []
    results = []
    for task in tasks:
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


def is_overdue(task, today=None):
    """Return True when a task is not completed and its due date has passed."""
    if task.get("status") == "Completed":
        return False
    try:
        due_date = date.fromisoformat(str(task.get("due_date", "")))
    except ValueError:
        return False
    today = today or date.today()
    return due_date < today


def sort_tasks(tasks):
    """Sort tasks by due date and then by priority (High first)."""
    priority_order = {name: index for index, name in enumerate(PRIORITIES)}
    return sorted(
        tasks,
        key=lambda task: (
            str(task.get("due_date", "")),
            priority_order.get(task.get("priority"), len(PRIORITIES)),
        ),
    )
