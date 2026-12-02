"""Analytics: metrics, breakdowns, charts-input frames and insights."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
import pytest

from taskpulse.analytics import ProductivityAnalyzer
from taskpulse.models import Task

TODAY = date(2026, 12, 1)


def task(
    task_id: str,
    *,
    title: str = "Task",
    category: str = "Study",
    priority: str = "High",
    status: str = "Pending",
    created: datetime | None = None,
    due: date | None = None,
    completed: datetime | None = None,
    estimated: int = 60,
    actual: int | None = None,
) -> Task:
    return Task(
        task_id=task_id,
        title=title,
        category=category,
        priority=priority,
        status=status,
        created_at=created or datetime(2026, 11, 1, 9, 0),
        due_date=due or date(2026, 11, 10),
        completed_at=completed,
        estimated_minutes=estimated,
        actual_minutes=actual,
    )


@pytest.fixture()
def analyzer() -> ProductivityAnalyzer:
    tasks = [
        task(
            "T0001",
            category="Study",
            status="Completed",
            created=datetime(2026, 11, 1, 9, 0),
            due=date(2026, 11, 5),
            completed=datetime(2026, 11, 4, 10, 0),
            actual=60,
        ),
        task(
            "T0002",
            category="Work",
            priority="Medium",
            status="Completed",
            created=datetime(2026, 11, 3, 9, 0),
            due=date(2026, 11, 5),
            completed=datetime(2026, 11, 8, 10, 0),
            estimated=100,
            actual=120,
        ),
        task(
            "T0003",
            category="Study",
            due=date(2026, 11, 20),
            created=datetime(2026, 11, 2, 9, 0),
        ),
        task(
            "T0004",
            category="Study",
            priority="Medium",
            due=date(2026, 12, 10),
            created=datetime(2026, 11, 25, 9, 0),
        ),
        task(
            "T0005",
            category="Other",
            priority="Low",
            status="Cancelled",
            due=date(2026, 11, 15),
            created=datetime(2026, 11, 10, 9, 0),
        ),
    ]
    return ProductivityAnalyzer(tasks, today=TODAY)


def test_empty_analyzer_returns_safe_defaults():
    empty = ProductivityAnalyzer([], today=TODAY)
    summary = empty.summary()
    assert summary["total_tasks"] == 0
    assert summary["completion_rate"] == 0.0
    assert summary["productivity_score"] == 0.0
    assert empty.weekly_activity().empty
    assert empty.weekday_hour_matrix().to_numpy().sum() == 0
    assert len(empty.insights()) == 1


def test_headline_metrics(analyzer: ProductivityAnalyzer):
    summary = analyzer.summary()
    assert summary["total_tasks"] == 5
    assert summary["completed"] == 2
    assert summary["active"] == 2
    assert summary["cancelled"] == 1
    assert summary["overdue"] == 1
    assert summary["overdue_high"] == 1
    assert summary["completion_rate"] == 50.0
    assert summary["on_time_rate"] == 50.0
    assert summary["avg_completion_days"] == 4.0
    assert summary["estimate_accuracy"] == 90.0
    assert 0 < summary["productivity_score"] <= 100


def test_category_breakdown_counts_and_rates(analyzer: ProductivityAnalyzer):
    frame = analyzer.category_breakdown()
    study = frame.loc["Study"]
    assert int(study["total"]) == 3
    assert int(study["completed"]) == 1
    assert study["completion_rate"] == 33.3


def test_priority_breakdown_respects_priority_order(analyzer: ProductivityAnalyzer):
    frame = analyzer.priority_breakdown()
    assert list(frame.index) == ["High", "Medium", "Low"]
    assert int(frame.loc["High", "total"]) == 2
    assert int(frame.loc["Low", "completed"]) == 0


def test_weekly_activity_totals_match_the_dataset(analyzer: ProductivityAnalyzer):
    frame = analyzer.weekly_activity()
    assert int(frame["created"].sum()) == 5
    assert int(frame["completed"].sum()) == 2
    assert list(frame.columns) == ["week", "created", "completed"]


def test_weekday_hour_matrix_is_seven_by_24(analyzer: ProductivityAnalyzer):
    matrix = analyzer.weekday_hour_matrix()
    assert matrix.shape == (7, 24)
    assert int(matrix.to_numpy().sum()) == 2
    assert list(matrix.index)[0] == "Monday"


def test_estimate_vs_actual_frame(analyzer: ProductivityAnalyzer):
    pairs = analyzer.estimate_vs_actual()
    assert len(pairs) == 2
    assert set(pairs["actual_minutes"]) == {60.0, 120.0}


def test_overdue_frame_sorted_by_days_late(analyzer: ProductivityAnalyzer):
    overdue = analyzer.overdue_frame()
    assert len(overdue) == 1
    assert overdue.iloc[0]["task_id"] == "T0003"
    assert int(overdue.iloc[0]["days_late"]) == 11


def test_streak_counts_consecutive_days(analyzer: ProductivityAnalyzer):
    streak_tasks = [
        task("T0010", status="Completed", completed=datetime.combine(TODAY, datetime.min.time()), due=TODAY),
        task(
            "T0011",
            status="Completed",
            completed=datetime.combine(TODAY - timedelta(days=1), datetime.min.time()),
            due=TODAY,
        ),
        task(
            "T0012",
            status="Completed",
            completed=datetime.combine(TODAY - timedelta(days=3), datetime.min.time()),
            due=TODAY,
        ),
    ]
    streak = ProductivityAnalyzer(streak_tasks, today=TODAY)
    assert streak.summary()["current_streak_days"] == 2


def test_insights_mention_overdue_work(analyzer: ProductivityAnalyzer):
    notes = " ".join(analyzer.insights())
    assert "overdue" in notes.lower()
    assert "Study" in notes


def test_frames_use_datetime_dtypes(analyzer: ProductivityAnalyzer):
    frame = analyzer.df
    assert pd.api.types.is_datetime64_any_dtype(frame["created_at"])
    assert pd.api.types.is_datetime64_any_dtype(frame["completed_at"])
