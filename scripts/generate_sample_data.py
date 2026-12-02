"""Regenerate the sample dataset and CSV export.

Usage:
    python scripts/generate_sample_data.py [count]

Writes ``data/tasks.json`` (live store) and ``data/sample_tasks.csv``.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from taskpulse import config  # noqa: E402
from taskpulse.task_manager import TaskManager  # noqa: E402


def main() -> int:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 140
    manager = TaskManager()
    created = manager.seed_demo(count=count, replace=True)
    csv_path = manager.export_csv(config.SAMPLE_CSV)
    print(f"Seeded {created} tasks into {config.TASKS_FILE}")
    print(f"Exported sample records to {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
