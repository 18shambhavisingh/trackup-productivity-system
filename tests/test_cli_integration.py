"""End-to-end CLI tests using real subprocess runs and isolated data folders."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAIN = PROJECT_ROOT / "main.py"


def run_cli(tmp_path: Path, args: list[str], stdin: str = "") -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["TASKPULSE_DATA_DIR"] = str(tmp_path / "data")
    env["TASKPULSE_OUTPUT_DIR"] = str(tmp_path / "output")
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_COLOR"] = "1"
    return subprocess.run(
        [sys.executable, str(MAIN), *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        cwd=PROJECT_ROOT,
        env=env,
    )


def test_exit_from_main_menu(tmp_path: Path):
    result = run_cli(tmp_path, [], stdin="0\n")
    assert result.returncode == 0
    assert "Goodbye" in result.stdout


def test_add_task_through_the_interactive_menu(tmp_path: Path):
    stdin = "\n".join(
        [
            "1",              # task management
            "1",              # add task
            "Integration test task",  # title
            "",               # description
            "1",              # category: Study
            "2",              # priority: Medium
            "2026-12-20",     # due date
            "30",             # estimate
            "",               # tags
            "0",              # back
            "0",              # exit
            "",
        ]
    )
    result = run_cli(tmp_path, [], stdin=stdin)
    assert result.returncode == 0, result.stderr
    data_file = tmp_path / "data" / "tasks.json"
    assert data_file.exists()
    payload = json.loads(data_file.read_text(encoding="utf-8"))
    assert payload["task_count"] == 1
    assert payload["tasks"][0]["title"] == "Integration test task"
    assert payload["tasks"][0]["category"] == "Study"
    assert "Task T0001 created" in result.stdout


def test_invalid_title_retries_then_succeeds(tmp_path: Path):
    stdin = "\n".join(
        [
            "1",
            "1",
            "ab",                     # invalid, must be retried
            "Valid title after retry",
            "",
            "1",
            "1",
            "2026-12-20",
            "",
            "",
            "0",
            "0",
            "",
        ]
    )
    result = run_cli(tmp_path, [], stdin=stdin)
    assert result.returncode == 0
    assert "at least 3 characters" in result.stdout
    payload = json.loads((tmp_path / "data" / "tasks.json").read_text(encoding="utf-8"))
    assert payload["task_count"] == 1
    assert payload["tasks"][0]["title"] == "Valid title after retry"


def test_seed_and_report_generates_charts_and_markdown(tmp_path: Path):
    result = run_cli(tmp_path, ["--seed", "--count", "24", "--report"])
    assert result.returncode == 0, result.stderr
    charts = sorted((tmp_path / "output" / "charts").glob("*.png"))
    assert len(charts) == 8
    reports = list((tmp_path / "output" / "reports").glob("*.md"))
    assert reports, "a Markdown report should be generated"
    assert (tmp_path / "output" / "reports" / "metrics.csv").exists()


def test_reset_removes_the_task_store(tmp_path: Path):
    seeded = run_cli(tmp_path, ["--seed", "--count", "5"])
    assert seeded.returncode == 0
    data_file = tmp_path / "data" / "tasks.json"
    assert data_file.exists()

    reset = run_cli(tmp_path, ["--reset"])
    assert reset.returncode == 0
    assert not data_file.exists()
