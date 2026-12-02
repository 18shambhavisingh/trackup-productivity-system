"""Task workflows: CRUD, filtering, search, CSV import and seeding."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import pytest

from taskpulse import config
from taskpulse.exceptions import (
    DuplicateTaskError,
    TaskNotFoundError,
    TaskPulseError,
    ValidationError,
)
from taskpulse.models import Task
from taskpulse.task_manager import TaskManager

TODAY = date.today()


def add(manager: TaskManager, title: str = "Write report", **overrides) -> Task:
    payload = {
        "title": title,
        "category": "Study",
        "priority": "Medium",
        "due_date": TODAY + timedelta(days=5),
    }
    payload.update(overrides)
    return manager.add_task(**payload)


def test_add_assigns_sequential_ids(manager: TaskManager):
    first = add(manager, "First task")
    second = add(manager, "Second task")
    assert (first.task_id, second.task_id) == ("T0001", "T0002")


def test_add_persists_to_json(manager: TaskManager):
    add(manager)
    payload = json.loads(manager.store.path.read_text(encoding="utf-8"))
    assert payload["task_count"] == 1


def test_duplicate_explicit_id_is_rejected(manager: TaskManager):
    add(manager, task_id="T0500")
    with pytest.raises(DuplicateTaskError, match="already exists"):
        add(manager, "Another task", task_id="T0500")


def test_invalid_input_does_not_mutate_the_store(manager: TaskManager):
    add(manager)
    before = manager.count
    with pytest.raises(ValidationError):
        add(manager, "ab")
    assert manager.count == before


def test_get_unknown_id_raises(manager: TaskManager):
    with pytest.raises(TaskNotFoundError, match="T9999"):
        manager.get_task("T9999")


def test_update_changes_valid_fields(manager: TaskManager):
    task = add(manager)
    updated = manager.update_task(
        task.task_id,
        title="Updated title",
        priority="High",
        tags="exam, revision",
    )
    assert updated.title == "Updated title"
    assert updated.priority == "High"
    assert updated.tags == ["exam", "revision"]


def test_update_rejects_unknown_fields(manager: TaskManager):
    task = add(manager)
    with pytest.raises(TaskPulseError, match="Cannot update"):
        manager.update_task(task.task_id, status_code="Completed")


def test_invalid_update_is_atomic(manager: TaskManager):
    task = add(manager, "Original title")
    with pytest.raises(ValidationError):
        manager.update_task(task.task_id, title="ab", priority="High")
    assert manager.get_task(task.task_id).title == "Original title"


def test_complete_sets_timestamp_and_actual_minutes(manager: TaskManager):
    task = add(manager)
    completed = manager.complete_task(task.task_id, actual_minutes=45)
    assert completed.status == "Completed"
    assert completed.completed_at is not None
    assert completed.actual_minutes == 45
    assert manager.get_task(task.task_id).status == "Completed"


def test_completing_twice_is_rejected(manager: TaskManager):
    task = add(manager)
    manager.complete_task(task.task_id)
    with pytest.raises(TaskPulseError, match="already"):
        manager.complete_task(task.task_id)


def test_reopen_clears_completion_data(manager: TaskManager):
    task = add(manager)
    manager.complete_task(task.task_id, actual_minutes=30)
    reopened = manager.reopen_task(task.task_id)
    assert reopened.status == "Pending"
    assert reopened.completed_at is None
    assert reopened.actual_minutes is None


def test_reopen_pending_task_is_rejected(manager: TaskManager):
    task = add(manager)
    with pytest.raises(TaskPulseError, match="not completed"):
        manager.reopen_task(task.task_id)


def test_update_to_completed_sets_timestamp(manager: TaskManager):
    task = add(manager)
    updated = manager.update_task(task.task_id, status="Completed")
    assert updated.completed_at is not None


def test_delete_soft_archives_record(manager: TaskManager):
    task = add(manager)
    manager.delete_task(task.task_id)
    assert manager.count == 0
    archived = json.loads(manager.store.archive_path.read_text(encoding="utf-8"))
    assert archived["tasks"][0]["task_id"] == task.task_id


def test_delete_hard_skips_archive(manager: TaskManager):
    task = add(manager)
    manager.delete_task(task.task_id, hard=True)
    assert manager.count == 0
    assert not manager.store.archive_path.exists()


def test_search_matches_title_tag_and_id(manager: TaskManager):
    add(manager, "Revise database normalisation", tags=["exam"])
    add(manager, "Buy groceries")
    assert len(manager.search_tasks("database")) == 1
    assert len(manager.search_tasks("exam")) == 1
    assert len(manager.search_tasks("T0002")) == 1
    assert len(manager.search_tasks("nothing-matches")) == 0


def test_filters_by_status_category_priority_and_overdue(manager: TaskManager):
    add(manager, "Study high", category="Study", priority="High")
    add(manager, "Work low", category="Work", priority="Low")
    add(
        manager,
        "Overdue item",
        category="Work",
        priority="High",
        due_date=TODAY - timedelta(days=3),
    )
    assert len(manager.list_tasks(category="Study")) == 1
    assert len(manager.list_tasks(priority="High")) == 2
    assert len(manager.list_tasks(status="Pending")) == 3
    assert len(manager.list_tasks(overdue_only=True)) == 1


def test_invalid_filter_value_is_rejected(manager: TaskManager):
    with pytest.raises(ValidationError, match="valid category"):
        manager.list_tasks(category="Cooking")


def test_sort_by_due_date_is_ascending(manager: TaskManager):
    add(manager, "Later", due_date=TODAY + timedelta(days=9))
    add(manager, "Sooner", due_date=TODAY + timedelta(days=1))
    tasks = manager.list_tasks(sort="due")
    assert [task.title for task in tasks] == ["Sooner", "Later"]


def test_today_focus_respects_limit_and_rank(manager: TaskManager):
    for index in range(8):
        add(manager, f"Task {index}", priority="Low", due_date=TODAY + timedelta(days=8))
    add(manager, "Critical", priority="High", due_date=TODAY - timedelta(days=1))
    focus = manager.today_focus(limit=3)
    assert len(focus) == 3
    assert focus[0].title == "Critical"


def test_seed_creates_expected_volume_and_unique_ids(manager: TaskManager):
    created = manager.seed_demo(count=40, seed=11)
    assert created == 40
    assert manager.count == 40
    ids = [task.task_id for task in manager.tasks]
    assert len(ids) == len(set(ids))
    assert manager.store.path.exists()


def test_seed_is_deterministic(store, tmp_path):
    second_store = type(store)(
        tmp_path / "other" / "tasks.json",
        tmp_path / "other" / "backup" / "backup.json",
        tmp_path / "other" / "archive.json",
    )
    first = TaskManager(store)
    second = TaskManager(second_store)
    first.seed_demo(count=15, seed=5)
    second.seed_demo(count=15, seed=5)
    assert [task.to_dict() for task in first.tasks] == [
        task.to_dict() for task in second.tasks
    ]


def test_import_csv_keeps_valid_rows_and_reports_bad_ones(manager: TaskManager, tmp_path):
    path = tmp_path / "import.csv"
    path.write_text(
        "task_id,title,category,priority,due_date,status\n"
        "T0500,Imported valid task,Study,High,2026-12-15,Pending\n"
        "T0501,Bad category task,Cooking,High,2026-12-15,Pending\n",
        encoding="utf-8",
    )
    added, errors = manager.import_csv(path)
    assert len(added) == 1
    assert added[0].task_id == "T0500"
    assert len(errors) == 1
    assert errors[0][0] == 3
    assert manager.count == 1


def test_export_csv_can_be_read_back(manager: TaskManager, tmp_path):
    add(manager, "Export me", tags=["report"])
    destination = manager.export_csv(tmp_path / "out.csv")
    rows = manager.store.read_csv(destination)
    assert rows[0]["title"] == "Export me"
    assert rows[0]["tags"] == "report"


def test_loader_skips_invalid_stored_records(store, tmp_path):
    good = Task(
        task_id="T0001",
        title="Valid stored task",
        category="Work",
        priority="Low",
        due_date=date(2026, 12, 1),
    ).to_dict()
    bad = dict(good)
    bad["task_id"] = "T0002"
    bad["category"] = "Cooking"
    store.save([good, bad])
    manager = TaskManager(store)
    assert manager.count == 1
    assert len(manager.load_errors) == 1


def test_reset_clears_tasks_and_files(manager: TaskManager):
    add(manager)
    manager.reset()
    assert manager.count == 0
    assert not manager.store.path.exists()
