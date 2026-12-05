"""Integration tests that run the real program through the command line."""

import os
import subprocess
import sys
from pathlib import Path

from trackup.storage import load_tasks, save_tasks

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAIN_FILE = PROJECT_ROOT / "main.py"


def run_app(data_file, user_input):
    """Run main.py with piped input and return the completed process."""
    env = os.environ.copy()
    env["TRACKUP_DATA_FILE"] = str(data_file)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(MAIN_FILE)],
        input=user_input,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=PROJECT_ROOT,
        env=env,
        timeout=120,
    )


def test_exit_choice(tmp_path):
    result = run_app(tmp_path / "tasks.json", "8\n")

    assert result.returncode == 0
    assert "Goodbye" in result.stdout


def test_invalid_menu_choice_is_handled(tmp_path):
    result = run_app(tmp_path / "tasks.json", "9\n8\n")

    assert result.returncode == 0
    assert "Invalid choice" in result.stdout


def test_add_task_flow(tmp_path):
    data_file = tmp_path / "tasks.json"
    user_input = "\n".join(
        ["1", "Finish report", "", "1", "2", "2026-12-30", "1", "8"]
    ) + "\n"

    result = run_app(data_file, user_input)

    assert result.returncode == 0
    tasks = load_tasks(data_file)
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Finish report"
    assert tasks[0]["category"] == "Academic"
    assert tasks[0]["priority"] == "Medium"


def test_invalid_date_is_asked_again(tmp_path):
    data_file = tmp_path / "tasks.json"
    user_input = "\n".join(
        [
            "1",
            "Finish report",
            "",
            "1",
            "1",
            "2026-02-30",
            "2026-12-30",
            "1",
            "8",
        ]
    ) + "\n"

    result = run_app(data_file, user_input)

    assert result.returncode == 0
    assert "Invalid date" in result.stdout
    assert len(load_tasks(data_file)) == 1


def test_report_option(tmp_path):
    data_file = tmp_path / "tasks.json"
    save_tasks([], data_file)

    result = run_app(data_file, "6\n8\n")

    assert result.returncode == 0
    assert "PRODUCTIVITY REPORT" in result.stdout


def test_delete_unknown_task_shows_error(tmp_path):
    result = run_app(tmp_path / "tasks.json", "4\nT999\n8\n")

    assert result.returncode == 0
    assert "No task found" in result.stdout
