"""Domain model behaviour: serialisation and derived metrics."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from taskpulse.exceptions import ValidationError
from taskpulse.models import Task


def make_task(**overrides) -> Task:
    base = {
        "task_id": "T0001",
        "title": "Sample task",
        "category": "Study",
        "priority": "High",
        "due_date": date.today() + timedelta(days=2),
    }
    base.update(overrides)
    return Task(**base)


def test_round_trip_through_dictionary():
    task = make_task(status="Completed", completed_at=datetime.now().replace(microsecond=0), actual_minutes=40)
    restored = Task.from_dict(task.to_dict())
    assert restored.to_dict() == task.to_dict()


def test_from_dict_reports_missing_required_fields():
    raw = make_task().to_dict()
    raw.pop("title")
    with pytest.raises(ValidationError, match="missing required field"):
        Task.from_dict(raw)


def test_from_dict_rejects_invalid_category_with_context():
    raw = make_task().to_dict()
    raw["category"] = "Cooking"
    with pytest.raises(ValidationError, match="Stored record 1.*Cooking"):
        Task.from_dict(raw, context="Stored record 1")


def test_overdue_only_applies_to_active_tasks():
    yesterday = date.today() - timedelta(days=1)
    assert make_task(due_date=yesterday).is_overdue is True
    assert make_task(due_date=yesterday, status="Completed").is_overdue is False
    assert make_task(due_date=date.today()).is_overdue is False


def test_completion_lag_and_on_time_flags():
    created = datetime(2026, 1, 1, 9, 0)
    completed = datetime(2026, 1, 4, 18, 0)
    task = make_task(
        created_at=created,
        completed_at=completed,
        due_date=date(2026, 1, 5),
        status="Completed",
    )
    assert task.completion_lag_days == 3
    assert task.was_on_time is True
    late = make_task(
        created_at=created,
        completed_at=completed,
        due_date=date(2026, 1, 2),
        status="Completed",
    )
    assert late.was_on_time is False


def test_smart_score_reaches_critical_for_overdue_in_progress_high_task():
    task = make_task(
        due_date=date.today() - timedelta(days=3),
        status="In Progress",
    )
    assert task.smart_score == 10
    assert task.smart_bucket == "Critical"


def test_smart_score_for_low_priority_due_soon():
    task = make_task(priority="Low", due_date=date.today() + timedelta(days=1))
    assert task.smart_score == 4
    assert task.smart_bucket == "Medium"


def test_completed_task_gets_no_urgency_bonus():
    task = make_task(status="Completed", due_date=date.today() + timedelta(days=1))
    assert task.smart_score == 6


def test_csv_row_flattens_tags_and_blank_optionals():
    task = make_task(tags=["exam", "revision"])
    row = task.csv_row()
    assert row["tags"] == "exam|revision"
    assert row["actual_minutes"] == ""
    assert row["completed_at"] == ""
