#!/usr/bin/env python3
"""TaskPulse launcher.

Run from the project root:

    python main.py            interactive menu
    python main.py --demo     scripted end-to-end demonstration
    python main.py --seed     create the sample dataset
    python main.py --report   regenerate charts and reports

The application code lives in ``src/taskpulse``; this file only puts that
folder on the import path so the project works without installation.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from taskpulse.cli import main  # noqa: E402  (path setup must run first)

if __name__ == "__main__":
    raise SystemExit(main())
