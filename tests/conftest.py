"""Shared pytest fixtures.

The tests import the package from ``src`` without installation, mirroring how
``main.py`` bootstraps the application.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from taskpulse.storage import JsonTaskStore  # noqa: E402
from taskpulse.task_manager import TaskManager  # noqa: E402


@pytest.fixture()
def store(tmp_path: Path) -> JsonTaskStore:
    return JsonTaskStore(
        path=tmp_path / "data" / "tasks.json",
        backup_path=tmp_path / "data" / "backup" / "tasks_backup.json",
        archive_path=tmp_path / "data" / "archived_tasks.json",
    )


@pytest.fixture()
def manager(store: JsonTaskStore) -> TaskManager:
    return TaskManager(store)
