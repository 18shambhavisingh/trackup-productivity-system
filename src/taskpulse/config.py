"""Central configuration for TaskPulse.

Every tunable business rule lives here so that the design described in the
report is traceable to a single source of truth.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "TaskPulse"
APP_SUBTITLE = "Integrated Productivity Management System"
VERSION = "1.0.0"

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parents[1]


def _path_from_env(variable: str, default: Path) -> Path:
    """Allow tests and CI to redirect data/output folders via environment."""
    raw = os.environ.get(variable, "").strip()
    if not raw:
        return default
    return Path(raw).expanduser().resolve()


DATA_DIR = _path_from_env("TASKPULSE_DATA_DIR", PROJECT_ROOT / "data")
OUTPUT_DIR = _path_from_env("TASKPULSE_OUTPUT_DIR", PROJECT_ROOT / "output")

TASKS_FILE = DATA_DIR / "tasks.json"
ARCHIVE_FILE = DATA_DIR / "archived_tasks.json"
BACKUP_FILE = DATA_DIR / "backup" / "tasks_backup.json"
SAMPLE_CSV = DATA_DIR / "sample_tasks.csv"

CHARTS_DIR = OUTPUT_DIR / "charts"
REPORTS_DIR = OUTPUT_DIR / "reports"
TRACES_DIR = OUTPUT_DIR / "traces"
LOGS_DIR = OUTPUT_DIR / "logs"
LOG_FILE = LOGS_DIR / "taskpulse.log"
SCREENSHOTS_DIR = PROJECT_ROOT / "docs" / "screenshots"

SCHEMA_VERSION = 1

# --- Controlled vocabularies -------------------------------------------------
CATEGORIES = ("Study", "Work", "Personal", "Health", "Finance", "Other")
PRIORITIES = ("High", "Medium", "Low")
STATUSES = ("Pending", "In Progress", "Completed", "Cancelled")
ACTIVE_STATUSES = ("Pending", "In Progress")

PRIORITY_WEIGHTS = {"High": 3, "Medium": 2, "Low": 1}
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
STATUS_ORDER = {"In Progress": 0, "Pending": 1, "Completed": 2, "Cancelled": 3}

SORT_OPTIONS = {
    "smart": "Smart priority (recommended)",
    "due": "Due date (earliest first)",
    "created": "Newest created first",
    "priority": "Priority (High first)",
    "title": "Title (A-Z)",
    "status": "Status",
}

# --- Field rules -------------------------------------------------------------
DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%dT%H:%M:%S"

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 80
DESCRIPTION_MAX_LENGTH = 300
MAX_TAGS = 5
TAG_MAX_LENGTH = 20
MIN_ESTIMATE = 5
MAX_ESTIMATE = 1440
DEFAULT_ESTIMATE_MINUTES = 60

MIN_YEAR = 2000
MAX_YEAR = 2100

# score threshold, bucket name (highest first)
SMART_PRIORITY_BUCKETS = ((8, "Critical"), (6, "High"), (4, "Medium"), (0, "Low"))

TODAY_FOCUS_LIMIT = 5
WEEKDAY_ORDER = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
