"""Tests for reading and writing the JSON task file."""

import json

import pytest

from trackup.storage import StorageError, load_tasks, save_tasks


def sample_task(task_id="T001", title="Read a chapter"):
    return {
        "task_id": task_id,
        "title": title,
        "description": "",
        "category": "Academic",
        "priority": "High",
        "due_date": "2026-12-05",
        "status": "Pending",
        "created_at": "2026-11-25T09:00:00",
        "completed_at": None,
    }


def test_missing_file_returns_empty_list(tmp_path):
    assert load_tasks(tmp_path / "missing.json") == []


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "tasks.json"
    tasks = [sample_task()]

    save_tasks(tasks, path)

    assert load_tasks(path) == tasks


def test_bad_json_raises_storage_error(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text("{this is not json", encoding="utf-8")

    with pytest.raises(StorageError):
        load_tasks(path)


def test_non_list_file_raises_storage_error(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text(json.dumps({"tasks": []}), encoding="utf-8")

    with pytest.raises(StorageError):
        load_tasks(path)


def test_invalid_records_are_skipped(tmp_path):
    path = tmp_path / "tasks.json"
    good = sample_task()
    data = [good, {"task_id": "T002"}, "not a task", {"title": 5}]
    path.write_text(json.dumps(data), encoding="utf-8")

    assert load_tasks(path) == [good]
