"""Capture real console sessions as text files and screenshot-style PNGs.

Run from the project root:

    python scripts/capture_evidence.py

Every image is produced from a real run of the application, so the saved
transcripts in ``output/traces`` always match the screenshots.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
for folder in (PROJECT_ROOT, SCRIPT_DIR):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from generate_sample_data import build_sample_tasks  # noqa: E402
from reports import draw_charts, render_console_png, write_report  # noqa: E402
from storage import save  # noqa: E402

TRACES_DIR = PROJECT_ROOT / "output" / "traces"
SCREENSHOTS_DIR = PROJECT_ROOT / "docs" / "screenshots"

SESSIONS = [
    ("01_main_menu", "8\n", 40),
    ("02_view_tasks", "2\n8\n", 60),
    (
        "03_add_task_validation",
        "\n".join(
            [
                "1",  # add a task
                "ab",  # title too short
                "Submit English assignment",
                "Complete the grammar worksheet",
                "9",  # invalid category number
                "1",  # Academic
                "Urgent",  # invalid priority
                "1",  # High
                "2026-02-30",  # impossible date
                "2026-12-20",  # valid date
                "1",  # Pending
                "8",  # exit
            ]
        )
        + "\n",
        95,
    ),
    ("04_search", "5\npython\n8\n", 55),
    ("05_update_task", "3\nT002\n6\n3\n8\n", 75),
    ("06_report", "6\n8\n", 45),
    ("07_charts", "7\n8\n", 45),
    ("08_invalid_choice", "99\n8\n", 40),
]


def run_app(user_input):
    """Run the program with one set of piped answers."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    with tempfile.TemporaryDirectory() as temp_dir:
        data_file = Path(temp_dir) / "tasks.json"
        save(build_sample_tasks(), data_file)

        result = subprocess.run(
            [
                sys.executable,
                str(PROJECT_ROOT / "main.py"),
                "--data",
                str(data_file),
                "--charts",
                str(PROJECT_ROOT / "output" / "charts"),
            ],
            input=user_input,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=PROJECT_ROOT,
            env=env,
            timeout=300,
        )

    output = result.stdout
    if result.stderr.strip():
        output += "\n[stderr]\n" + result.stderr
    return output, result.returncode


def main():
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    for old_file in TRACES_DIR.glob("*.txt"):
        old_file.unlink()
    for old_file in SCREENSHOTS_DIR.glob("*.png"):
        old_file.unlink()

    print("Capturing console sessions...")
    for name, user_input, max_lines in SESSIONS:
        output, code = run_app(user_input)
        if code != 0:
            raise SystemExit(f"Session {name} failed with exit code {code}")

        trace_path = TRACES_DIR / f"{name}.txt"
        trace_path.write_text(output, encoding="utf-8")
        title = "Track Up - " + name[3:].replace("_", " ").title()
        render_console_png(
            output,
            SCREENSHOTS_DIR / f"{name}.png",
            title=title,
            max_lines=max_lines,
        )
        print(f"  {name}: {len(output.splitlines())} lines")

    print("Rebuilding the clean sample data, charts and report...")
    rows = build_sample_tasks()
    save(rows)

    chart_paths = draw_charts(rows)
    write_report(rows, chart_paths=chart_paths)
    print(f"  {len(chart_paths)} charts written to {PROJECT_ROOT / 'output' / 'charts'}")
    print(f"  report written to {PROJECT_ROOT / 'output' / 'reports' / 'latest_report.md'}")

    print("\nDone.")
    print(f"  traces      : {TRACES_DIR}")
    print(f"  screenshots : {SCREENSHOTS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
