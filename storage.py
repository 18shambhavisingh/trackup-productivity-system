"""Read and write the task file."""

import json
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent / "data" / "tasks.json"

REQUIRED_KEYS = {"task_id", "title", "category", "priority", "due_date", "status"}


class StorageError(Exception):
    """Raised when the task file cannot be read or written."""


def load(path=DEFAULT_PATH):
    """Return the tasks saved at path.

    A missing file means the user has no tasks yet, so an empty list is
    returned. A damaged file raises StorageError. Individual records that are
    missing the main fields are skipped so the rest of the list still works.
    """
    path = Path(path)
    if not path.exists():
        return []

    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, json.JSONDecodeError) as error:
        raise StorageError(f"Could not read the task file: {error}") from error

    if not isinstance(data, list):
        raise StorageError("The task file must contain a list of tasks.")

    rows = []
    for item in data:
        if (
            isinstance(item, dict)
            and REQUIRED_KEYS.issubset(item)
            and str(item.get("title", "")).strip()
        ):
            rows.append(item)
    return rows


def save(rows, path=DEFAULT_PATH):
    """Write rows to path as readable JSON and return the path."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(rows, indent=2, ensure_ascii=False)
        path.write_text(text + "\n", encoding="utf-8")
    except OSError as error:
        raise StorageError(f"Could not save the task file: {error}") from error
    return path
