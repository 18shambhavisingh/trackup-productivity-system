"""Storage layer: JSON integrity, backup recovery and CSV interchange."""

from __future__ import annotations

import json
from datetime import date

import pytest

from taskpulse.exceptions import StorageError
from taskpulse.models import Task
from taskpulse.storage import JsonTaskStore


def make_task(task_id: str = "T0001", title: str = "Stored task") -> Task:
    return Task(
        task_id=task_id,
        title=title,
        category="Study",
        priority="Medium",
        due_date=date(2026, 12, 20),
        tags=["storage"],
    )


def test_missing_file_loads_as_empty(store: JsonTaskStore):
    assert store.load() == []


def test_save_then_load_round_trip(store: JsonTaskStore):
    task = make_task()
    store.save([task.to_dict()])
    records = store.load()
    assert len(records) == 1
    assert records[0]["title"] == "Stored task"


def test_payload_contains_schema_metadata(store: JsonTaskStore):
    store.save([make_task().to_dict()])
    payload = json.loads(store.path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["task_count"] == 1
    assert "saved_at" in payload


def test_second_save_creates_backup_of_previous_version(store: JsonTaskStore):
    store.save([make_task("T0001", "First version").to_dict()])
    store.save([make_task("T0002", "Second version").to_dict()])
    assert store.backup_path.exists()
    backup = json.loads(store.backup_path.read_text(encoding="utf-8"))
    assert backup["tasks"][0]["task_id"] == "T0001"


def test_corrupted_primary_file_recovers_from_backup(store: JsonTaskStore):
    store.save([make_task().to_dict()])
    store.save([make_task("T0002", "Newer").to_dict()])
    store.path.write_text("{ this is not json", encoding="utf-8")

    recovered = JsonTaskStore(store.path, store.backup_path, store.archive_path)
    records = recovered.load()
    assert records[0]["task_id"] == "T0001"
    assert recovered.last_recovery_note is not None
    # The recovered payload is written back so the next load is clean.
    assert json.loads(store.path.read_text(encoding="utf-8"))["task_count"] == 1


def test_corrupted_primary_and_backup_raises_storage_error(store: JsonTaskStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text("broken", encoding="utf-8")
    store.backup_path.parent.mkdir(parents=True, exist_ok=True)
    store.backup_path.write_text("also broken", encoding="utf-8")
    with pytest.raises(StorageError, match="not valid JSON"):
        store.load()


def test_unexpected_structure_is_rejected(store: JsonTaskStore):
    store.path.parent.mkdir(parents=True, exist_ok=True)
    store.path.write_text(json.dumps({"wrong": []}), encoding="utf-8")
    with pytest.raises(StorageError, match="unexpected structure"):
        store.load()


def test_csv_round_trip_preserves_unicode_and_tags(store: JsonTaskStore, tmp_path):
    task = make_task()
    task.title = "Résumé review – café notes"
    store.save([task.to_dict()])
    csv_path = store.write_csv(store.load(), tmp_path / "export.csv")
    rows = store.read_csv(csv_path)
    assert rows[0]["title"] == "Résumé review – café notes"
    assert rows[0]["tags"] == "storage"


def test_csv_missing_required_column_is_rejected(store: JsonTaskStore, tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("task_id,title\nT0001,Hello\n", encoding="utf-8")
    with pytest.raises(StorageError, match="missing required column"):
        store.read_csv(path)


def test_csv_missing_file_is_rejected(store: JsonTaskStore, tmp_path):
    with pytest.raises(StorageError, match="not found"):
        store.read_csv(tmp_path / "does_not_exist.csv")


def test_archive_appends_deleted_records(store: JsonTaskStore):
    store.archive([make_task("T0001", "Deleted one").to_dict()])
    store.archive([make_task("T0002", "Deleted two").to_dict()])
    payload = json.loads(store.archive_path.read_text(encoding="utf-8"))
    assert [item["task_id"] for item in payload["tasks"]] == ["T0001", "T0002"]


def test_reset_removes_store_and_archive(store: JsonTaskStore):
    store.save([make_task().to_dict()])
    store.archive([make_task().to_dict()])
    store.reset()
    assert not store.path.exists()
    assert not store.archive_path.exists()


def test_backup_copy_is_written(store: JsonTaskStore):
    store.save([make_task().to_dict()])
    destination = store.create_backup_copy()
    assert destination.exists()
    assert destination.parent.name == "backup"
