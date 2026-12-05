"""Tests for the text report and console screenshots."""

from trackup.reports import format_report, render_console_png, write_markdown_report


def sample_tasks():
    return [
        {
            "task_id": "T001",
            "title": "Finish assignment",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "due_date": "2026-12-01",
            "status": "Completed",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": "2026-12-01T18:00:00",
        },
        {
            "task_id": "T002",
            "title": "Read book",
            "description": "",
            "category": "Personal",
            "priority": "Low",
            "due_date": "2026-12-10",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
    ]


def test_format_report_contains_main_numbers():
    report = format_report(sample_tasks())

    assert "PRODUCTIVITY REPORT" in report
    assert "Total Tasks       : 2" in report
    assert "Completed Tasks   : 1" in report
    assert "Completion Rate   : 50.0%" in report


def test_write_markdown_report(tmp_path):
    path = write_markdown_report(
        sample_tasks(), tmp_path / "report.md", chart_paths={}
    )

    text = path.read_text(encoding="utf-8")
    assert "# Track Up Productivity Report" in text
    assert "| Total tasks | 2 |" in text


def test_render_console_png(tmp_path):
    path = render_console_png("Hello Track Up", tmp_path / "screen.png")

    assert path.exists()
    assert path.stat().st_size > 0
