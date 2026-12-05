"""Tests for task validation and task operations."""

from datetime import date

import pytest

from trackup.manager import (
    TaskNotFoundError,
    ValidationError,
    add_task,
    delete_task,
    find_task,
    is_overdue,
    next_task_id,
    search_tasks,
    sort_tasks,
    update_task,
    validate_title,
)


def make_task(**changes):
    values = {
        "title": "Finish assignment",
        "description": "Chapter 3",
        "category": "Academic",
        "priority": "High",
        "due_date": "2026-12-10",
        "status": "Pending",
    }
    values.update(changes)
    return values


def test_add_task_assigns_first_id():
    tasks = []
    task = add_task(tasks, **make_task())

    assert task["task_id"] == "T001"
    assert tasks == [task]
    assert task["completed_at"] is None


def test_add_task_assigns_next_id():
    tasks = []
    add_task(tasks, **make_task())
    second = add_task(tasks, **make_task(title="Read book"))

    assert second["task_id"] == "T002"


def test_next_task_id_ignores_bad_ids():
    tasks = [{"task_id": "T004"}, {"task_id": "bad"}, {}]
    assert next_task_id(tasks) == "T005"


def test_completed_task_gets_completion_date():
    task = add_task([], **make_task(status="Completed"))
    assert task["completed_at"] is not None


def test_short_title_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(title="ab"))


def test_long_title_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(title="x" * 81))


def test_title_spaces_are_cleaned():
    assert validate_title("  Read   a book  ") == "Read a book"


def test_invalid_date_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(due_date="2026-02-30"))


def test_invalid_category_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(category="Cooking"))


def test_invalid_priority_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(priority="Urgent"))


def test_invalid_status_is_rejected():
    with pytest.raises(ValidationError):
        add_task([], **make_task(status="Done"))


def test_choice_is_not_case_sensitive():
    task = add_task([], **make_task(category="academic", priority="high"))
    assert task["category"] == "Academic"
    assert task["priority"] == "High"


def test_find_task_raises_for_unknown_id():
    with pytest.raises(TaskNotFoundError):
        find_task([], "T999")


def test_update_task_changes_fields():
    tasks = []
    add_task(tasks, **make_task())

    update_task(tasks, "T001", title="New title", priority="Low")

    assert tasks[0]["title"] == "New title"
    assert tasks[0]["priority"] == "Low"


def test_update_status_to_completed_sets_date():
    tasks = []
    add_task(tasks, **make_task())

    update_task(tasks, "T001", status="Completed")

    assert tasks[0]["status"] == "Completed"
    assert tasks[0]["completed_at"] is not None


def test_update_status_back_to_pending_clears_date():
    tasks = []
    add_task(tasks, **make_task(status="Completed"))

    update_task(tasks, "T001", status="Pending")

    assert tasks[0]["completed_at"] is None


def test_delete_task_removes_it():
    tasks = []
    add_task(tasks, **make_task())

    removed = delete_task(tasks, "T001")

    assert removed["task_id"] == "T001"
    assert tasks == []


def test_delete_unknown_task_raises():
    with pytest.raises(TaskNotFoundError):
        delete_task([], "T999")


def test_search_is_case_insensitive():
    tasks = []
    add_task(tasks, **make_task(title="Prepare Maths test"))
    add_task(tasks, **make_task(title="Read a book", category="Personal"))

    results = search_tasks(tasks, "maths")

    assert len(results) == 1
    assert results[0]["title"] == "Prepare Maths test"


def test_empty_search_returns_nothing():
    tasks = []
    add_task(tasks, **make_task())
    assert search_tasks(tasks, "   ") == []


def test_is_overdue():
    task = {"status": "Pending", "due_date": "2026-12-01"}
    assert is_overdue(task, today=date(2026, 12, 5)) is True
    assert is_overdue(task, today=date(2026, 11, 30)) is False
    task["status"] = "Completed"
    assert is_overdue(task, today=date(2026, 12, 5)) is False


def test_sort_tasks_by_due_date():
    tasks = [
        {"task_id": "T002", "due_date": "2026-12-10", "priority": "High"},
        {"task_id": "T001", "due_date": "2026-12-01", "priority": "Low"},
    ]
    assert [task["task_id"] for task in sort_tasks(tasks)] == ["T001", "T002"]
