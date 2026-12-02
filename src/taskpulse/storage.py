"""Persistence layer.

JSON is the system of record because it preserves types (lists of tags,
nullable completion timestamps) that a flat CSV would lose.  CSV is still
fully supported as an import/export format so records can be moved between
tools.

Writes are atomic (temporary file + ``os.replace``) and the previous good file
is copied to a backup before every save.  If the main file is ever truncated
or corrupted, ``load()`` transparently restores the backup.
"""

from __future__ import annotations

import csv
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import config
from .exceptions import StorageError

logger = logging.getLogger(__name__)

_CORRUPT = object()  # sentinel: file exists but cannot be parsed

CSV_FIELDS = (
    "task_id",
    "title",
    "description",
    "category",
    "priority",
    "status",
    "created_at",
    "due_date",
    "completed_at",
    "estimated_minutes",
    "actual_minutes",
    "tags",
)


class JsonTaskStore:
    """Reads and writes the task collection in ``data/tasks.json``."""

    def __init__(
        self,
        path: str | Path | None = None,
        backup_path: str | Path | None = None,
        archive_path: str | Path | None = None,
    ) -> None:
        self.path = Path(path) if path else config.TASKS_FILE
        self.backup_path = (
            Path(backup_path)
            if backup_path
            else self.path.parent / "backup" / "tasks_backup.json"
        )
        self.archive_path = (
            Path(archive_path) if archive_path else self.path.parent / "archived_tasks.json"
        )
        self.last_recovery_note: str | None = None

    # ------------------------------------------------------------- JSON core
    def _read_payload(self, path: Path) -> Any:
        """Return the parsed payload, ``None`` when missing, ``_CORRUPT`` on error."""
        if not path.exists():
            return None
        try:
            with path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except json.JSONDecodeError as exc:
            logger.warning("Corrupted JSON in %s: %s", path, exc)
            return _CORRUPT
        except OSError as exc:
            raise StorageError(f"Could not read {path.name}: {exc}") from exc

    def _write_payload(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            temporary.replace(path)
        except OSError as exc:
            if temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    pass
            raise StorageError(f"Could not save {path.name}: {exc}") from exc

    def load(self) -> list[dict[str, Any]]:
        """Load raw task dictionaries, recovering from the backup if needed."""
        payload = self._read_payload(self.path)

        if payload is _CORRUPT or payload is None:
            if payload is _CORRUPT:
                backup = self._read_payload(self.backup_path)
                if isinstance(backup, dict) and isinstance(backup.get("tasks"), list):
                    self.last_recovery_note = (
                        "tasks.json was unreadable; data was restored from the "
                        "last backup."
                    )
                    logger.warning(self.last_recovery_note)
                    self._write_payload(self.path, backup)
                    return list(backup["tasks"])
                raise StorageError(
                    "tasks.json is not valid JSON and no usable backup exists. "
                    "Run 'python main.py --reset' to start with an empty store."
                )
            return []

        collection = payload.get("tasks") if isinstance(payload, dict) else payload
        if not isinstance(collection, list):
            raise StorageError(
                "tasks.json has an unexpected structure (missing 'tasks' list)."
            )
        return collection

    def save(self, records: Iterable[Mapping[str, Any]]) -> None:
        records = list(records)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        # Keep the last known-good file as a recovery point.
        if self.path.exists():
            try:
                self.backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.path, self.backup_path)
            except OSError as exc:  # a failed backup must not lose new data
                logger.warning("Could not refresh backup: %s", exc)

        payload = {
            "schema_version": config.SCHEMA_VERSION,
            "application": config.APP_NAME,
            "saved_at": datetime.now().replace(microsecond=0).isoformat(),
            "task_count": len(records),
            "tasks": records,
        }
        self._write_payload(self.path, payload)

    def archive(self, records: Iterable[Mapping[str, Any]]) -> None:
        """Append deleted tasks to the archive file (soft delete)."""
        records = list(records)
        if not records:
            return
        payload = self._read_payload(self.archive_path)
        if not isinstance(payload, dict) or not isinstance(payload.get("tasks"), list):
            payload = {"schema_version": config.SCHEMA_VERSION, "tasks": []}
        payload["tasks"].extend(records)
        payload["archived_at"] = datetime.now().replace(microsecond=0).isoformat()
        payload["task_count"] = len(payload["tasks"])
        self._write_payload(self.archive_path, payload)

    def reset(self) -> None:
        """Remove the live store and archive, keeping the backup folder."""
        for path in (self.path, self.archive_path):
            try:
                if path.exists():
                    path.unlink()
            except OSError as exc:
                raise StorageError(f"Could not delete {path.name}: {exc}") from exc
        self.last_recovery_note = None

    def create_backup_copy(self) -> Path:
        """Copy the current store to a timestamped backup and return its path."""
        if not self.path.exists():
            raise StorageError("There is no data file to back up yet.")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = self.path.parent / "backup" / f"tasks_{stamp}.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copy2(self.path, destination)
        except OSError as exc:
            raise StorageError(f"Backup failed: {exc}") from exc
        return destination

    # -------------------------------------------------------------- CSV side
    def write_csv(self, records: Iterable[Mapping[str, Any]], path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = []
        for record in records:
            row = {field: record.get(field, "") for field in CSV_FIELDS}
            tags = record.get("tags") or []
            row["tags"] = "|".join(tags) if isinstance(tags, (list, tuple)) else str(tags)
            rows.append(
                {key: "" if value is None else value for key, value in row.items()}
            )
        try:
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
        except OSError as exc:
            raise StorageError(f"Could not write {path.name}: {exc}") from exc
        return path

    def read_csv(self, path: str | Path) -> list[dict[str, str]]:
        path = Path(path)
        if not path.exists():
            raise StorageError(f"CSV file not found: {path}")
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    raise StorageError("CSV file is empty or has no header row.")
                missing = [
                    column
                    for column in ("title", "category", "priority", "due_date")
                    if column not in reader.fieldnames
                ]
                if missing:
                    raise StorageError(
                        "CSV is missing required column(s): " + ", ".join(missing)
                    )
                return [
                    row
                    for row in reader
                    if any((value or "").strip() for value in row.values() if value)
                ]
        except UnicodeDecodeError:
            raise StorageError("CSV must be saved with UTF-8 encoding.") from None
        except OSError as exc:
            raise StorageError(f"Could not read {path.name}: {exc}") from exc
