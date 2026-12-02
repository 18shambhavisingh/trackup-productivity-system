"""Task workflows: add, update, delete, search, complete and bulk import.

``TaskManager`` is the only class allowed to mutate the collection.  It keeps
an in-memory list for fast queries and writes through to :mod:`storage` after
every change, so the JSON file is always the source of truth.
"""

from __future__ import annotations

import logging
import random
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import config, validators
from .exceptions import (
    DuplicateTaskError,
    TaskNotFoundError,
    TaskPulseError,
    ValidationError,
)
from .models import Task
from .storage import JsonTaskStore

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Sample dataset (deterministic, dated relative to "today")
# --------------------------------------------------------------------------- #
TITLE_POOL: dict[str, tuple[str, ...]] = {
    "Study": (
        "Revise DBMS normalization",
        "Solve 10 aptitude questions",
        "Read Operating Systems chapter 4",
        "Practise Python list comprehensions",
        "Complete statistics assignment",
        "Review data structures notes",
        "Watch lecture on graph algorithms",
        "Prepare for the unit test",
        "Summarise the research paper",
        "Solve the previous year paper",
        "Make flashcards for SQL joins",
        "Study network protocols",
        "Rewrite class notes neatly",
        "Attempt a mock aptitude test",
        "Read the chapter on transactions",
        "Practise recursion problems",
        "Revise probability formulas",
        "Plan the semester revision schedule",
    ),
    "Work": (
        "Prepare client status deck",
        "Update the sprint board",
        "Review pull request backlog",
        "Draft the weekly report",
        "Fix the login page bug",
        "Write API documentation",
        "Refactor the CSV export module",
        "Respond to support tickets",
        "Plan the next sprint",
        "Sync with the design team",
        "Clean up test fixtures",
        "Automate the deployment script",
        "Review the analytics dashboard",
        "Prepare a stakeholder demo",
        "Update the project timeline",
        "Write meeting minutes",
        "Triage new bug reports",
        "Optimise the database query",
    ),
    "Personal": (
        "Renew library books",
        "Call the insurance provider",
        "Plan the weekend trip",
        "Organise the study desk",
        "Buy groceries for the week",
        "Update the budget spreadsheet",
        "Write a journal entry",
        "Sort old photographs",
        "Fix the bicycle brake",
        "Schedule a dentist appointment",
        "Reply to pending emails",
        "Back up laptop files",
        "Clean the downloads folder",
        "Register for the online course",
        "Return the parcel to the courier",
        "Plan a birthday gift",
        "Renew the gym membership",
        "Water the plants",
    ),
    "Health": (
        "Morning run 5 km",
        "Strength training session",
        "Stretch for 15 minutes",
        "Prepare a healthy lunch",
        "Track water intake",
        "Sleep before 11 pm",
        "Evening walk",
        "Doctor check-up",
        "Meditation session",
        "Buy vitamin supplements",
        "Meal prep for three days",
        "Cycle to college",
        "Physiotherapy exercises",
        "Log calorie intake",
        "Rest day stretching",
        "Weekly health review",
        "Book an eye test",
        "Practise yoga",
    ),
    "Finance": (
        "Pay the electricity bill",
        "Review monthly expenses",
        "Transfer savings to RD",
        "Compare internet plans",
        "File tax documents",
        "Update the investment tracker",
        "Pay the credit card bill",
        "Set up the SIP reminder",
        "Check the bank statement",
        "Plan the monthly budget",
        "Renew health insurance",
        "Track subscription costs",
        "Reconcile UPI expenses",
        "Review the emergency fund",
        "Pay hostel fees",
        "Calculate exam travel cost",
        "Collect pending reimbursement",
        "Sort receipts for taxes",
    ),
    "Other": (
        "Fix the wardrobe hinge",
        "Format the external hard drive",
        "Update emergency contacts",
        "Research laptop warranty options",
        "Clean the kitchen shelves",
        "Take clothes for repair",
        "Print the assignment",
        "Submit the library form",
        "Renew the ID card",
        "Track the courier delivery",
        "Organise digital certificates",
        "Update the resume",
        "Prepare the document folder",
        "Charge the power bank",
        "Refill printer ink",
        "Collect the parcel from the post office",
        "Update phone software",
        "Plan Sunday chores",
    ),
}

TAG_POOL: dict[str, tuple[str, ...]] = {
    "Study": ("exam", "revision", "notes", "assignment", "practice"),
    "Work": ("client", "deadline", "meeting", "review", "documentation"),
    "Personal": ("errand", "home", "planning", "email", "family"),
    "Health": ("fitness", "sleep", "nutrition", "exercise", "routine"),
    "Finance": ("bill", "budget", "savings", "tax", "paperwork"),
    "Other": ("admin", "maintenance", "digital", "household", "misc"),
}


class TaskManager:
    """Coordinates the task collection and persistence."""

    def __init__(self, store: JsonTaskStore | None = None) -> None:
        self.store = store or JsonTaskStore()
        self.tasks: list[Task] = []
        self.load_errors: list[str] = []
        self._load()

    # ------------------------------------------------------------- lifecycle
    def _load(self) -> None:
        for index, record in enumerate(self.store.load(), start=1):
            try:
                self.tasks.append(
                    Task.from_dict(record, context=f"Stored record {index}")
                )
            except ValidationError as exc:
                self.load_errors.append(str(exc))
                logger.warning("Skipping invalid stored record %s: %s", index, exc)

    @property
    def recovery_note(self) -> str | None:
        return self.store.last_recovery_note

    @property
    def count(self) -> int:
        return len(self.tasks)

    def _persist(self) -> None:
        self.store.save([task.to_dict() for task in self.tasks])

    # ------------------------------------------------------------- lookups
    def next_task_id(self) -> str:
        highest = 0
        for task in self.tasks:
            match = re.fullmatch(r"T(\d+)", task.task_id)
            if match:
                highest = max(highest, int(match.group(1)))
        return f"T{highest + 1:04d}"

    def get_task(self, task_id: str) -> Task:
        wanted = (task_id or "").strip().upper()
        if not wanted:
            raise ValidationError("Task ID is required.", "task_id")
        for task in self.tasks:
            if task.task_id == wanted:
                return task
        raise TaskNotFoundError(
            f"No task found with ID '{task_id}'. Use 'List tasks' to see valid IDs."
        )

    # --------------------------------------------------------------- create
    def add_task(
        self,
        title: str,
        category: str,
        priority: str,
        due_date: object,
        *,
        description: str = "",
        estimated_minutes: object = config.DEFAULT_ESTIMATE_MINUTES,
        tags: object = None,
        status: str = "Pending",
        task_id: str | None = None,
        created_at: object = None,
        completed_at: object = None,
        actual_minutes: object = None,
    ) -> Task:
        task = self._make_task(
            title=title,
            category=category,
            priority=priority,
            due_date=due_date,
            description=description,
            estimated_minutes=estimated_minutes,
            tags=tags,
            status=status,
            task_id=task_id,
            created_at=created_at,
            completed_at=completed_at,
            actual_minutes=actual_minutes,
        )
        self.tasks.append(task)
        self._persist()
        return task

    def _make_task(
        self,
        *,
        title: object,
        category: object,
        priority: object,
        due_date: object,
        description: object = "",
        estimated_minutes: object = config.DEFAULT_ESTIMATE_MINUTES,
        tags: object = None,
        status: object = "Pending",
        task_id: str | None = None,
        created_at: object = None,
        completed_at: object = None,
        actual_minutes: object = None,
    ) -> Task:
        clean_title = validators.validate_title(title)
        clean_category = validators.validate_category(category)
        clean_priority = validators.validate_priority(priority)
        clean_due = validators.validate_date(due_date, "due_date")
        clean_status = validators.validate_status(status or "Pending")
        clean_description = validators.validate_description(description)
        clean_estimate = validators.validate_minutes(
            estimated_minutes, "estimated_minutes", required=True
        )
        clean_tags = validators.validate_tags(tags)
        clean_actual = validators.validate_minutes(
            actual_minutes, "actual_minutes", minimum=0
        )

        new_id = validators.validate_task_id(task_id) if task_id else self.next_task_id()
        if any(existing.task_id == new_id for existing in self.tasks):
            raise DuplicateTaskError(f"A task with ID {new_id} already exists.")

        clean_created = validators.validate_datetime(
            created_at, "created_at", allow_future=False
        ) or datetime.now().replace(microsecond=0)

        clean_completed: datetime | None = None
        if clean_status == "Completed":
            clean_completed = validators.validate_datetime(
                completed_at, "completed_at", allow_future=False
            ) or datetime.now().replace(microsecond=0)
            if clean_completed < clean_created:
                clean_completed = clean_created
        else:
            clean_actual = None

        return Task(
            task_id=new_id,
            title=clean_title,
            description=clean_description,
            category=clean_category,
            priority=clean_priority,
            status=clean_status,
            created_at=clean_created,
            due_date=clean_due,
            completed_at=clean_completed,
            estimated_minutes=clean_estimate or config.DEFAULT_ESTIMATE_MINUTES,
            actual_minutes=clean_actual,
            tags=clean_tags,
        )

    # --------------------------------------------------------------- update
    def update_task(self, task_id: str, **changes: Any) -> Task:
        task = self.get_task(task_id)
        allowed = {
            "title",
            "description",
            "category",
            "priority",
            "due_date",
            "estimated_minutes",
            "tags",
            "status",
            "actual_minutes",
        }
        unknown = sorted(set(changes) - allowed)
        if unknown:
            raise TaskPulseError("Cannot update field(s): " + ", ".join(unknown))

        updates: dict[str, Any] = {}
        if "title" in changes:
            updates["title"] = validators.validate_title(changes["title"])
        if "description" in changes:
            updates["description"] = validators.validate_description(changes["description"])
        if "category" in changes:
            updates["category"] = validators.validate_category(changes["category"])
        if "priority" in changes:
            updates["priority"] = validators.validate_priority(changes["priority"])
        if "due_date" in changes:
            updates["due_date"] = validators.validate_date(changes["due_date"], "due_date")
        if "estimated_minutes" in changes:
            updates["estimated_minutes"] = validators.validate_minutes(
                changes["estimated_minutes"], "estimated_minutes", required=True
            )
        if "tags" in changes:
            updates["tags"] = validators.validate_tags(changes["tags"])
        if "actual_minutes" in changes:
            updates["actual_minutes"] = validators.validate_minutes(
                changes["actual_minutes"], "actual_minutes", minimum=0
            )

        target_status = (
            validators.validate_status(changes["status"])
            if "status" in changes
            else task.status
        )
        if target_status != task.status:
            updates["status"] = target_status
            if target_status == "Completed":
                updates["completed_at"] = datetime.now().replace(microsecond=0)
            else:
                updates["completed_at"] = None
                updates["actual_minutes"] = None

        for field_name, value in updates.items():
            setattr(task, field_name, value)
        self._persist()
        logger.info("Updated task %s (%s)", task.task_id, ", ".join(updates) or "no changes")
        return task

    def complete_task(self, task_id: str, actual_minutes: object = None) -> Task:
        task = self.get_task(task_id)
        if task.status == "Completed":
            raise TaskPulseError(f"{task.task_id} is already marked as completed.")
        extra = {} if actual_minutes in (None, "") else {"actual_minutes": actual_minutes}
        return self.update_task(task_id, status="Completed", **extra)

    def reopen_task(self, task_id: str) -> Task:
        task = self.get_task(task_id)
        if task.status != "Completed":
            raise TaskPulseError(f"{task.task_id} is not completed, so it cannot be reopened.")
        return self.update_task(task_id, status="Pending")

    def delete_task(self, task_id: str, *, hard: bool = False) -> Task:
        task = self.get_task(task_id)
        self.tasks.remove(task)
        if not hard:
            self.store.archive([task.to_dict()])
        self._persist()
        logger.info("Deleted task %s (hard=%s)", task.task_id, hard)
        return task

    # --------------------------------------------------------------- queries
    def _apply_filters(
        self,
        pool: Iterable[Task],
        *,
        status: object = None,
        category: object = None,
        priority: object = None,
        overdue_only: bool = False,
    ) -> list[Task]:
        result = list(pool)
        if status not in (None, "", "all", "All"):
            status = validators.validate_status(status)
            result = [task for task in result if task.status == status]
        if category not in (None, "", "all", "All"):
            category = validators.validate_category(category)
            result = [task for task in result if task.category == category]
        if priority not in (None, "", "all", "All"):
            priority = validators.validate_priority(priority)
            result = [task for task in result if task.priority == priority]
        if overdue_only:
            today = date.today()
            result = [
                task
                for task in result
                if task.status in config.ACTIVE_STATUSES and task.due_date < today
            ]
        return result

    @staticmethod
    def _sorted(pool: list[Task], sort: str = "smart", limit: int | None = None) -> list[Task]:
        result = list(pool)
        if sort == "due":
            result.sort(key=lambda task: (task.due_date, -task.smart_score))
        elif sort == "created":
            result.sort(key=lambda task: task.created_at, reverse=True)
        elif sort == "priority":
            result.sort(key=lambda task: (config.PRIORITY_ORDER[task.priority], task.due_date))
        elif sort == "title":
            result.sort(key=lambda task: task.title.casefold())
        elif sort == "status":
            result.sort(key=lambda task: (config.STATUS_ORDER[task.status], -task.smart_score))
        else:  # "smart" and any unknown value
            result.sort(key=lambda task: (-task.smart_score, task.due_date, task.created_at))
        if limit is not None:
            result = result[: max(limit, 0)]
        return result

    def list_tasks(
        self,
        *,
        status: object = None,
        category: object = None,
        priority: object = None,
        overdue_only: bool = False,
        sort: str = "smart",
        limit: int | None = None,
    ) -> list[Task]:
        pool = self._apply_filters(
            self.tasks,
            status=status,
            category=category,
            priority=priority,
            overdue_only=overdue_only,
        )
        return self._sorted(pool, sort=sort, limit=limit)

    def search_tasks(self, keyword: str = "", **filters: Any) -> list[Task]:
        needle = (keyword or "").strip().casefold()
        if needle:
            pool = [
                task
                for task in self.tasks
                if needle in task.task_id.casefold()
                or needle in task.title.casefold()
                or needle in task.description.casefold()
                or any(needle in tag for tag in task.tags)
            ]
        else:
            pool = list(self.tasks)
        pool = self._apply_filters(
            pool,
            status=filters.get("status"),
            category=filters.get("category"),
            priority=filters.get("priority"),
            overdue_only=filters.get("overdue_only", False),
        )
        return self._sorted(pool, sort=filters.get("sort", "smart"), limit=filters.get("limit"))

    def today_focus(self, limit: int = config.TODAY_FOCUS_LIMIT) -> list[Task]:
        active = [task for task in self.tasks if task.status in config.ACTIVE_STATUSES]
        return self._sorted(active, sort="smart", limit=limit)

    def overdue_tasks(self) -> list[Task]:
        return self.list_tasks(overdue_only=True, sort="due")

    # ------------------------------------------------------------ CSV bridge
    def export_csv(self, path: str | Path) -> Path:
        return self.store.write_csv([task.to_dict() for task in self.tasks], path)

    def import_csv(self, path: str | Path) -> tuple[list[Task], list[tuple[int, str]]]:
        """Import rows, keeping valid rows and reporting the invalid ones."""
        rows = self.store.read_csv(path)
        added: list[Task] = []
        errors: list[tuple[int, str]] = []
        for line_number, row in enumerate(rows, start=2):
            try:
                kwargs = _csv_row_to_kwargs(row)
                task = self._make_task(**kwargs)
                self.tasks.append(task)  # keep IDs advancing within the batch
                added.append(task)
            except TaskPulseError as exc:
                errors.append((line_number, str(exc)))
                logger.warning("CSV line %s rejected: %s", line_number, exc)
        if added:
            self._persist()
        return added, errors

    # ------------------------------------------------------------- utilities
    def reset(self) -> None:
        self.tasks.clear()
        self.load_errors.clear()
        self.store.reset()

    def backup_now(self) -> Path:
        self._persist()
        return self.store.create_backup_copy()

    def seed_demo(
        self,
        count: int = 140,
        weeks: int = 10,
        seed: int = 2026,
        *,
        replace: bool = True,
    ) -> int:
        """Create a realistic, deterministic dataset for demos and charts."""
        if count < 1:
            raise ValidationError("Sample size must be at least 1 task.", "count")
        if replace:
            self.tasks.clear()
        rng = random.Random(seed)
        today = date.today()
        start_day = today - timedelta(days=weeks * 7)
        generated: list[Task] = []
        used_titles: set[str] = set()

        for _ in range(count):
            created_day = start_day + timedelta(days=rng.randint(0, weeks * 7 - 1))
            created_at = datetime.combine(
                created_day,
                time(hour=rng.randint(6, 22), minute=rng.choice((0, 10, 20, 30, 40, 50))),
            )
            category = rng.choices(config.CATEGORIES, weights=(28, 26, 18, 12, 8, 8))[0]
            priority = rng.choices(config.PRIORITIES, weights=(25, 45, 30))[0]
            estimate = rng.choice((15, 20, 25, 30, 45, 60, 90, 120, 150, 180))
            due_day = created_day + timedelta(days=rng.randint(0, 14))

            title = rng.choice(TITLE_POOL[category])
            counter = 2
            base_title = title
            while title in used_titles:
                title = f"{base_title} - week {counter}"
                counter += 1
            used_titles.add(title)

            age_days = (today - created_day).days
            roll = rng.random()
            if age_days >= 4:
                status = "Completed" if roll < 0.78 else "Pending" if roll < 0.96 else "Cancelled"
            elif age_days >= 1:
                status = "Completed" if roll < 0.45 else "Pending"
            else:
                status = "Completed" if roll < 0.15 else "Pending"
            if age_days >= 1 and status == "Pending" and rng.random() < 0.35:
                status = "In Progress"

            completed_at: datetime | None = None
            actual: int | None = None
            if status == "Completed":
                lag = rng.randint(0, 9)
                completed_day = min(created_day + timedelta(days=lag), today)
                completed_at = datetime.combine(
                    completed_day,
                    time(hour=rng.randint(7, 23), minute=rng.choice((0, 10, 20, 30, 40, 50))),
                )
                if completed_at < created_at:
                    completed_at = created_at + timedelta(hours=rng.randint(1, 6))
                    if completed_at.date() > today:
                        completed_at = datetime.combine(today, time(hour=20))
                actual = max(5, int(round(estimate * rng.uniform(0.55, 1.65) / 5) * 5))

            tags = rng.sample(TAG_POOL[category], k=rng.randint(0, 2))
            generated.append(
                Task(
                    task_id="T0000",  # replaced below
                    title=title,
                    description="",
                    category=category,
                    priority=priority,
                    status=status,
                    created_at=created_at,
                    due_date=due_day,
                    completed_at=completed_at,
                    estimated_minutes=estimate,
                    actual_minutes=actual,
                    tags=tags,
                )
            )

        generated.sort(key=lambda task: task.created_at)
        for index, task in enumerate(generated, start=1):
            task.task_id = f"T{index:04d}"

        self.tasks.extend(generated)
        self._persist()
        logger.info("Seeded %s demo tasks", len(generated))
        return len(generated)


def _csv_row_to_kwargs(row: Mapping[str, Any]) -> dict[str, Any]:
    def clean(key: str) -> str:
        value = row.get(key, "")
        return "" if value is None else str(value).strip()

    raw_tags = clean("tags")
    tags = [part for part in re.split(r"[|,]", raw_tags) if part.strip()] if raw_tags else []

    return {
        "task_id": clean("task_id") or None,
        "title": clean("title"),
        "description": clean("description"),
        "category": clean("category"),
        "priority": clean("priority"),
        "status": clean("status") or "Pending",
        "due_date": clean("due_date"),
        "created_at": clean("created_at") or None,
        "completed_at": clean("completed_at") or None,
        "estimated_minutes": clean("estimated_minutes") or config.DEFAULT_ESTIMATE_MINUTES,
        "actual_minutes": clean("actual_minutes") or None,
        "tags": tags,
    }
