#!/usr/bin/env python3
"""Track Up - Productivity Management System.

Run from the project root:

    python main.py

The program opens a menu where you can add, view, update, delete and search
tasks, view a productivity report and generate charts.
"""

from trackup.app import main

if __name__ == "__main__":
    raise SystemExit(main())
