"""The Task domain model.

A ``Task`` knows how to validate itself, serialise to a dictionary and derive
the productivity metrics used by the analysis layer.  Keeping these
calculations on the model means the JSON store, the CSV importer and the CLI
all agree on what "overdue" or "smart priority" means.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Mapping

from . import config, validators
from .exceptions import ValidationError

REQUIRED_FIELDS = ("task_id", "title", "category", "priority", "due_date")


@dataclass
class Task:
    """A single unit of work tracked by TaskPulse."""

    task_id: str
    title: str
    category: str
    priority: str
    due_date: date
    created_at: datetime = field(default_factory=datetime.now)
    status: str = "Pending"
    description: str = ""
    completed_at: datetime | None = None
    estimated_minutes: int = config.DEFAULT_ESTIMATE_MINUTES
    actual_minutes: int | None = None
    tags: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ stats
    @property
    def is_completed(self) -> bool:
        return self.status == "Completed"

    def days_until_due(self, today: date | None = None) -> int:
        today = today or date.today()
        return (self.due_date - today).days

    @property
    def is_overdue(self) -> bool:
        return (
            self.status in config.ACTIVE_STATUSES
            and self.due_date < date.today()
        )

    @property
    def completion_lag_days(self) -> int | None:
        """Whole days between creation and completion."""
        if self.completed_at is None:
            return None
        return (self.completed_at.date() - self.created_at.date()).days

    @property
    def was_on_time(self) -> bool | None:
        if self.completed_at is None:
            return None
        return self.completed_at.date() <= self.due_date

    @property
    def smart_score(self) -> int:
        """0-10 urgency score used by the 'Today's focus' list.

        priority weight x2  +  overdue boost  +  due-soon boost  +  in-progress
        """
        score = config.PRIORITY_WEIGHTS[self.priority] * 2
        if self.status in config.ACTIVE_STATUSES:
            days = self.days_until_due()
            if days < 0:
                score += 3
            elif days <= 2:
                score += 2
            if self.status == "In Progress":
                score += 1
        return min(score, 10)

    @property
    def smart_bucket(self) -> str:
        for threshold, label in config.SMART_PRIORITY_BUCKETS:
            if self.smart_score >= threshold:
                return label
        return "Low"

    # ---------------------------------------------------------- serialisation
    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "created_at": self.created_at.replace(microsecond=0).isoformat(),
            "due_date": self.due_date.isoformat(),
            "completed_at": (
                self.completed_at.replace(microsecond=0).isoformat()
                if self.completed_at
                else None
            ),
            "estimated_minutes": self.estimated_minutes,
            "actual_minutes": self.actual_minutes,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(
        cls, raw: Mapping[str, Any] | Any, context: str = "record"
    ) -> "Task":
        """Build a Task from parsed JSON/CSV data, validating every field."""
        if not isinstance(raw, Mapping):
            raise ValidationError(
                f"{context}: expected an object, got {type(raw).__name__}."
            )
        missing = [
            name
            for name in REQUIRED_FIELDS
            if raw.get(name) in (None, "")
        ]
        if missing:
            raise ValidationError(
                f"{context}: missing required field(s): {', '.join(missing)}."
            )
        try:
            created_at = validators.validate_datetime(
                raw.get("created_at"),
                "created_at",
                allow_future=False,
            ) or datetime.now().replace(microsecond=0)
            return cls(
                task_id=validators.validate_task_id(raw["task_id"]),
                title=validators.validate_title(raw["title"]),
                description=validators.validate_description(
                    raw.get("description", "")
                ),
                category=validators.validate_category(raw["category"]),
                priority=validators.validate_priority(raw["priority"]),
                status=validators.validate_status(raw.get("status") or "Pending"),
                created_at=created_at,
                due_date=validators.validate_date(raw["due_date"], "due_date"),
                completed_at=validators.validate_datetime(
                    raw.get("completed_at"), "completed_at"
                ),
                estimated_minutes=validators.validate_minutes(
                    raw.get("estimated_minutes"),
                    "estimated_minutes",
                    required=True,
                )
                or config.DEFAULT_ESTIMATE_MINUTES,
                actual_minutes=validators.validate_minutes(
                    raw.get("actual_minutes"),
                    "actual_minutes",
                    minimum=0,
                ),
                tags=validators.validate_tags(raw.get("tags")),
            )
        except ValidationError as exc:
            raise ValidationError(f"{context}: {exc.message}", exc.field) from None

    # ------------------------------------------------------------- converters
    def csv_row(self) -> dict[str, str]:
        row = self.to_dict()
        row["tags"] = "|".join(self.tags)
        row["due_date"] = self.due_date.isoformat()
        row["created_at"] = self.created_at.replace(microsecond=0).isoformat()
        if self.completed_at:
            row["completed_at"] = self.completed_at.replace(
                microsecond=0
            ).isoformat()
        for key in ("actual_minutes", "completed_at"):
            if row.get(key) is None:
                row[key] = ""
        return {key: "" if value is None else str(value) for key, value in row.items()}
