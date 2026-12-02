"""Capture real console sessions as text traces and PNG evidence.

Run from the project root:

    python scripts/capture_evidence.py

The script seeds the sample dataset, drives the application with piped input,
stores the raw output in ``output/traces`` and renders console-style PNG
"screenshots" in ``docs/screenshots``.  Every image comes from a genuine run,
which is why the traces are also kept alongside them.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from trackup import config  # noqa: E402
from trackup.reports import render_console_png  # noqa: E402
from trackup.task_manager import TaskManager  # noqa: E402

ENV = os.environ.copy()
ENV["PYTHONIOENCODING"] = "utf-8"
ENV["NO_COLOR"] = "1"
ENV.pop("TRACKUP_DATA_DIR", None)
ENV.pop("TRACKUP_OUTPUT_DIR", None)


def run_app(args: list[str], stdin: str = "") -> str:
    command = [sys.executable, str(PROJECT_ROOT / "main.py"), *args]
    result = subprocess.run(
        command,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=PROJECT_ROOT,
        env=ENV,
        timeout=300,
    )
    output = result.stdout
    if result.stderr.strip():
        output += "\n[stderr]\n" + result.stderr
    print(f"  ran {' '.join(args) or '(menu)'} -> exit {result.returncode}, "
          f"{len(output.splitlines())} lines")
    if result.returncode != 0:
        raise SystemExit(f"Session failed: {args}")
    return output


def save_trace(name: str, text: str) -> Path:
    path = config.TRACES_DIR / f"{name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def save_png(name: str, text: str, *, max_lines: int = 90) -> Path:
    path = config.SCREENSHOTS_DIR / f"{name}.png"
    return render_console_png(
        text,
        path,
        title=f"Track Up - {name.replace('_', ' ')}",
        max_lines=max_lines,
    )


SESSIONS: list[tuple[str, list[str], str, int]] = [
    (
        "01_help",
        ["--help"],
        "",
        70,
    ),
    (
        "02_task_list",
        [],
        "\n".join(["1", "2", "2", "1", "0", "0"]) + "\n",
        80,
    ),
    (
        "03_search",
        [],
        "\n".join(["1", "3", "exam", "0", "0"]) + "\n",
        70,
    ),
    (
        "04_validation_and_add",
        [],
        "\n".join(
            [
                "1",  # task management
                "1",  # add a task
                "ab",  # invalid title
                "",  # still blank
                "Fix the database backup",  # valid title
                "",  # description
                "9",  # invalid category number
                "Cooking",  # invalid category name
                "2",  # Work
                "Urgent",  # invalid priority
                "1",  # High
                "2026-02-30",  # impossible date
                "2026-12-18",  # valid date
                "5000",  # out-of-range estimate
                "45",  # valid estimate
                "",  # tags
                "0",  # back
                "0",  # exit
            ]
        )
        + "\n",
        110,
    ),
    (
        "05_analytics_summary",
        [],
        "\n".join(["2", "1", "0", "0"]) + "\n",
        95,
    ),
    (
        "06_analytics_insights",
        [],
        "\n".join(["2", "2", "3", "4", "0", "0"]) + "\n",
        110,
    ),
    (
        "07_report_generation",
        [],
        "\n".join(["3", "2", "0", "0"]) + "\n",
        80,
    ),
]


def main() -> int:
    config.TRACES_DIR.mkdir(parents=True, exist_ok=True)
    config.SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    print("1. Resetting and seeding 140 sample tasks...")
    run_app(["--reset", "--seed", "--count", "140"])

    print("2. Exporting the sample CSV...")
    manager = TaskManager()
    export_path = manager.export_csv(config.SAMPLE_CSV)
    print(f"   sample CSV -> {export_path.relative_to(PROJECT_ROOT)}")

    print("3. Capturing interactive sessions...")
    for name, args, stdin, max_lines in SESSIONS:
        text = run_app(args, stdin)
        save_trace(name, text)
        save_png(name, text, max_lines=max_lines)

    print("4. Capturing the scripted demo...")
    demo = run_app(["--demo"])
    save_trace("08_demo_full", demo)
    marker = "--- Phase 4"
    if marker in demo:
        before, after = demo.split(marker, 1)
        after = marker + after
    else:  # pragma: no cover - defensive
        before, after = demo, ""
    save_png("08_demo_phases_1_to_3", before, max_lines=90)
    if after.strip():
        save_png("09_demo_phases_4_to_5", after, max_lines=80)

    print("5. Restoring the clean sample dataset and rebuilding outputs...")
    run_app(["--reset", "--seed", "--count", "140"])
    run_app(["--report"])

    print("\nDone. Evidence written to:")
    print(f"  traces      : {config.TRACES_DIR.relative_to(PROJECT_ROOT)}")
    print(f"  screenshots : {config.SCREENSHOTS_DIR.relative_to(PROJECT_ROOT)}")
    print(f"  charts      : {config.CHARTS_DIR.relative_to(PROJECT_ROOT)}")
    print(f"  reports     : {config.REPORTS_DIR.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
