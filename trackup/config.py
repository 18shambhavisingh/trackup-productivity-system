"""Settings and folder locations used by the application."""

import os
from pathlib import Path

APP_NAME = "Track Up"
VERSION = "1.0.0"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# The task file can be overridden with an environment variable. Tests use this
# so that they never change the real sample data.
DATA_FILE = Path(
    os.environ.get("TRACKUP_DATA_FILE", PROJECT_ROOT / "data" / "tasks.json")
)
CHARTS_DIR = PROJECT_ROOT / "output" / "charts"
REPORTS_DIR = PROJECT_ROOT / "output" / "reports"

# The values the user is allowed to enter.
CATEGORIES = ["Academic", "Personal", "Project", "Health", "Other"]
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Pending", "In Progress", "Completed"]

DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%dT%H:%M:%S"

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 80
