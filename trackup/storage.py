"""Read and write task records in a JSON file."""

import json
from pathlib import Path

from .config import DATA_FILE


class StorageError(Exception):
    """Raised when the task file cannot be read or written."""


# These keys must be present in every saved task.
REQUIRED_KEYS = {"task_id", "title", "category", "priority", "due_date", "status"}


def load_tasks(path=DATA_FILE):
    """Return the list of tasks stored at *path*.

    A missing file is not an error: it simply means that the user has not
    created any tasks yet. A damaged file raises StorageError so that the menu
    can show a friendly message. Individual records that are missing required
    fields are skipped instead of stopping the whole application.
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

    tasks = []
    for record in data:
        if _is_valid_record(record):
            tasks.append(record)
    return tasks


def save_tasks(tasks, path=DATA_FILE):
    """Save *tasks* to *path* as readable JSON and return the path."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(tasks, indent=2, ensure_ascii=False)
        path.write_text(text + "\n", encoding="utf-8")
    except OSError as error:
        raise StorageError(f"Could not save the task file: {error}") from error
    return path


def _is_valid_record(record):
    """A record is usable only when it is a dictionary with the main fields."""
    if not isinstance(record, dict):
        return False
    if not REQUIRED_KEYS.issubset(record):
        return False
    title = record.get("title")
    return isinstance(title, str) and title.strip() != ""
