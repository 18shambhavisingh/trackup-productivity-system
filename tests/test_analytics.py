"""Tests for the pandas productivity analysis."""

import pandas as pd

from trackup.analytics import build_dataframe, completions_by_date, summarize


def make_tasks():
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
            "title": "Study for test",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "due_date": "2026-12-10",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
        {
            "task_id": "T003",
            "title": "Build project",
            "description": "",
            "category": "Project",
            "priority": "Medium",
            "due_date": "2026-12-05",
            "status": "In Progress",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
        {
            "task_id": "T004",
            "title": "Read book",
            "description": "",
            "category": "Personal",
            "priority": "Low",
            "due_date": "2026-11-30",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
    ]


def test_summary_counts():
    summary = summarize(make_tasks(), today="2026-12-05")

    assert summary["total"] == 4
    assert summary["completed"] == 1
    assert summary["pending"] == 2
    assert summary["in_progress"] == 1


def test_completion_rate():
    summary = summarize(make_tasks(), today="2026-12-05")
    assert summary["completion_rate"] == 25.0


def test_overdue_count():
    summary = summarize(make_tasks(), today="2026-12-05")
    assert summary["overdue"] == 1


def test_category_counts():
    summary = summarize(make_tasks(), today="2026-12-05")
    assert summary["category_counts"]["Academic"] == 2
    assert summary["category_counts"]["Project"] == 1
    assert summary["category_counts"]["Health"] == 0
    assert summary["completed_by_category"]["Academic"] == 1


def test_priority_counts():
    summary = summarize(make_tasks(), today="2026-12-05")
    assert summary["priority_counts"] == {"High": 2, "Medium": 1, "Low": 1}
    assert summary["completed_by_priority"]["High"] == 1


def test_empty_summary_is_safe():
    summary = summarize([])
    assert summary["total"] == 0
    assert summary["completion_rate"] == 0.0
    assert summary["category_counts"]["Academic"] == 0


def test_build_dataframe_converts_dates():
    df = build_dataframe(make_tasks())
    assert isinstance(df, pd.DataFrame)
    assert str(df["due_date"].dtype).startswith("datetime64")


def test_completions_by_date():
    counts = completions_by_date(make_tasks())
    assert len(counts) == 1
    assert int(counts.iloc[0]) == 1
