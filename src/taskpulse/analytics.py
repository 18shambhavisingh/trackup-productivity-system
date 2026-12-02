"""Productivity analysis powered by pandas.

The analyzer accepts the list of :class:`~taskpulse.models.Task` objects and
exposes tidy DataFrames plus a single ``summary()`` dictionary.  All metrics
are defensive: an empty or partially filled store returns zeros instead of
raising, which is what keeps the CLI alive on first run.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Iterable

import pandas as pd

from . import config
from .models import Task

FRAME_COLUMNS = (
    "task_id",
    "title",
    "category",
    "priority",
    "status",
    "created_at",
    "due_date",
    "completed_at",
    "estimated_minutes",
    "actual_minutes",
    "tags",
)


def _empty_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "task_id": pd.Series(dtype="string"),
            "title": pd.Series(dtype="string"),
            "category": pd.Series(dtype="string"),
            "priority": pd.Series(dtype="string"),
            "status": pd.Series(dtype="string"),
            "created_at": pd.Series(dtype="datetime64[ns]"),
            "due_date": pd.Series(dtype="datetime64[ns]"),
            "completed_at": pd.Series(dtype="datetime64[ns]"),
            "estimated_minutes": pd.Series(dtype="int64"),
            "actual_minutes": pd.Series(dtype="float64"),
            "tags": pd.Series(dtype="string"),
        }
    )


def build_dataframe(tasks: Iterable[Task]) -> pd.DataFrame:
    records = []
    for task in tasks:
        records.append(
            {
                "task_id": task.task_id,
                "title": task.title,
                "category": task.category,
                "priority": task.priority,
                "status": task.status,
                "created_at": pd.Timestamp(task.created_at),
                "due_date": pd.Timestamp(task.due_date),
                "completed_at": pd.Timestamp(task.completed_at)
                if task.completed_at
                else pd.NaT,
                "estimated_minutes": int(task.estimated_minutes),
                "actual_minutes": float(task.actual_minutes)
                if task.actual_minutes is not None
                else float("nan"),
                "tags": "|".join(task.tags),
            }
        )
    if not records:
        return _empty_frame()
    return pd.DataFrame.from_records(records)


def _percent(part: float, whole: float) -> float:
    return round(part / whole * 100, 1) if whole else 0.0


class ProductivityAnalyzer:
    """Computes metrics and insights for a set of tasks."""

    def __init__(self, tasks: Iterable[Task], today: date | None = None) -> None:
        self.tasks = list(tasks)
        self.today = today or date.today()
        self.df = build_dataframe(self.tasks)

    # ------------------------------------------------------------------ base
    @property
    def is_empty(self) -> bool:
        return self.df.empty

    def _completed(self) -> pd.DataFrame:
        if self.df.empty:
            return self.df
        return self.df[self.df["status"] == "Completed"]

    def current_streak(self) -> int:
        """Consecutive days with at least one completion, ending today/yesterday."""
        if self.df.empty:
            return 0
        completed_days = set(
            self.df["completed_at"].dropna().dt.date.tolist()
        )
        if not completed_days:
            return 0
        cursor = self.today
        if cursor not in completed_days:
            cursor -= timedelta(days=1)
        streak = 0
        while cursor in completed_days:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    # --------------------------------------------------------------- summary
    def summary(self) -> dict[str, Any]:
        base = {
            "total_tasks": 0,
            "completed": 0,
            "active": 0,
            "pending": 0,
            "in_progress": 0,
            "cancelled": 0,
            "overdue": 0,
            "overdue_high": 0,
            "completion_rate": 0.0,
            "on_time_rate": 0.0,
            "avg_completion_days": 0.0,
            "estimate_accuracy": 0.0,
            "avg_estimated_minutes": 0.0,
            "avg_actual_minutes": 0.0,
            "productivity_score": 0.0,
            "current_streak_days": 0,
            "top_category": "-",
            "busiest_weekday": "-",
            "busiest_hour": "-",
            "active_weeks": 0,
            "tracked_weeks": 0,
        }
        if self.df.empty:
            return base

        df = self.df
        completed_mask = df["status"] == "Completed"
        cancelled_mask = df["status"] == "Cancelled"
        active_mask = df["status"].isin(config.ACTIVE_STATUSES)
        completed_df = df[completed_mask & df["completed_at"].notna()]

        total = int(len(df))
        completed = int(completed_mask.sum())
        cancelled = int(cancelled_mask.sum())
        overdue_mask = active_mask & (df["due_date"].dt.date < self.today)

        denominator = total - cancelled
        completion_rate = completed / denominator if denominator else 0.0

        on_time_rate = 0.0
        avg_lag = 0.0
        if len(completed_df):
            on_time_rate = float(
                (completed_df["completed_at"].dt.normalize() <= completed_df["due_date"]).mean()
            )
            avg_lag = float(
                (
                    completed_df["completed_at"].dt.normalize()
                    - completed_df["created_at"].dt.normalize()
                ).dt.days.mean()
            )

        accuracy = 0.0
        pairs = completed_df.dropna(subset=["actual_minutes"])
        if len(pairs):
            estimated = pairs["estimated_minutes"].astype(float)
            actual = pairs["actual_minutes"].astype(float)
            accuracy = float(
                (1 - (actual - estimated).abs() / estimated).clip(lower=0).mean()
            )

        weekly = self.weekly_activity()
        tracked_weeks = int(len(weekly))
        active_weeks = int((weekly["completed"] > 0).sum()) if tracked_weeks else 0
        consistency = active_weeks / tracked_weeks if tracked_weeks else 0.0

        high_mask = df["priority"] == "High"
        high_total = int(high_mask.sum())
        high_done = int((high_mask & completed_mask).sum())
        focus = high_done / high_total if high_total else completion_rate

        score = 100 * (
            0.40 * completion_rate
            + 0.25 * on_time_rate
            + 0.15 * accuracy
            + 0.10 * consistency
            + 0.10 * focus
        )

        by_category = self.category_breakdown()
        top_category = "-"
        if len(by_category) and int(by_category["completed"].sum()) > 0:
            top_category = str(by_category["completed"].idxmax())

        busiest_weekday = "-"
        busiest_hour = "-"
        if len(completed_df):
            busiest_weekday = str(completed_df["completed_at"].dt.day_name().mode().iloc[0])
            busiest_hour = f"{int(completed_df['completed_at'].dt.hour.mode().iloc[0]):02d}:00"

        average_actual = (
            float(completed_df["actual_minutes"].dropna().mean())
            if completed_df["actual_minutes"].notna().any()
            else 0.0
        )

        base.update(
            {
                "total_tasks": total,
                "completed": completed,
                "active": int(active_mask.sum()),
                "pending": int((df["status"] == "Pending").sum()),
                "in_progress": int((df["status"] == "In Progress").sum()),
                "cancelled": cancelled,
                "overdue": int(overdue_mask.sum()),
                "overdue_high": int((overdue_mask & high_mask).sum()),
                "completion_rate": _percent(completed, denominator),
                "on_time_rate": _percent(on_time_rate, 1),
                "avg_completion_days": round(avg_lag, 2),
                "estimate_accuracy": _percent(accuracy, 1),
                "avg_estimated_minutes": round(float(df["estimated_minutes"].mean()), 1),
                "avg_actual_minutes": round(average_actual, 1) if average_actual == average_actual else 0.0,
                "productivity_score": round(score, 1),
                "current_streak_days": self.current_streak(),
                "top_category": top_category,
                "busiest_weekday": busiest_weekday,
                "busiest_hour": busiest_hour,
                "active_weeks": active_weeks,
                "tracked_weeks": tracked_weeks,
            }
        )
        return base

    # ------------------------------------------------------------ breakdowns
    def category_breakdown(self) -> pd.DataFrame:
        if self.df.empty:
            return pd.DataFrame(
                0,
                index=list(config.CATEGORIES),
                columns=["total", "completed", "active", "overdue", "completion_rate"],
            )

        df = self.df.assign(
            is_completed=lambda frame: frame["status"] == "Completed",
            is_active=lambda frame: frame["status"].isin(config.ACTIVE_STATUSES),
            is_overdue=lambda frame: frame["status"].isin(config.ACTIVE_STATUSES)
            & (frame["due_date"].dt.date < self.today),
        )
        frame = df.groupby("category").agg(
            total=("task_id", "size"),
            completed=("is_completed", "sum"),
            active=("is_active", "sum"),
            overdue=("is_overdue", "sum"),
        )
        frame = frame.reindex([name for name in config.CATEGORIES if name in frame.index])
        frame["completion_rate"] = (
            frame["completed"] / frame["total"].replace(0, pd.NA) * 100
        ).fillna(0).round(1)
        for column in ("completed", "active", "overdue"):
            frame[column] = frame[column].astype(int)
        frame.index.name = "category"
        return frame

    def priority_breakdown(self) -> pd.DataFrame:
        if self.df.empty:
            return pd.DataFrame(
                0,
                index=list(config.PRIORITIES),
                columns=["total", "completed", "active", "overdue", "completion_rate"],
            )
        df = self.df.assign(
            is_completed=lambda frame: frame["status"] == "Completed",
            is_active=lambda frame: frame["status"].isin(config.ACTIVE_STATUSES),
            is_overdue=lambda frame: frame["status"].isin(config.ACTIVE_STATUSES)
            & (frame["due_date"].dt.date < self.today),
        )
        frame = df.groupby("priority").agg(
            total=("task_id", "size"),
            completed=("is_completed", "sum"),
            active=("is_active", "sum"),
            overdue=("is_overdue", "sum"),
        )
        frame = frame.reindex([name for name in config.PRIORITIES if name in frame.index])
        frame["completion_rate"] = (
            frame["completed"] / frame["total"].replace(0, pd.NA) * 100
        ).fillna(0).round(1)
        for column in ("completed", "active", "overdue"):
            frame[column] = frame[column].astype(int)
        frame.index.name = "priority"
        return frame

    def weekly_activity(self) -> pd.DataFrame:
        empty = pd.DataFrame(
            {
                "week": pd.Series(dtype="datetime64[ns]"),
                "created": pd.Series(dtype="int64"),
                "completed": pd.Series(dtype="int64"),
            }
        )
        if self.df.empty:
            return empty

        df = self.df
        first = df["created_at"].min().normalize()
        first = first - pd.Timedelta(days=int(first.weekday()))
        weeks = pd.date_range(first, pd.Timestamp(self.today).normalize(), freq="7D")

        created = (
            df.assign(
                week=df["created_at"].dt.normalize()
                - pd.to_timedelta(df["created_at"].dt.weekday, unit="D")
            )
            .groupby("week")
            .size()
        )
        done_df = df.dropna(subset=["completed_at"])
        completed = (
            done_df.assign(
                week=done_df["completed_at"].dt.normalize()
                - pd.to_timedelta(done_df["completed_at"].dt.weekday, unit="D")
            )
            .groupby("week")
            .size()
        )

        frame = pd.DataFrame({"week": weeks})
        frame["created"] = frame["week"].map(created).fillna(0).astype(int)
        frame["completed"] = frame["week"].map(completed).fillna(0).astype(int)
        return frame

    def weekday_hour_matrix(self) -> pd.DataFrame:
        columns = list(range(24))
        if self.df.empty:
            return pd.DataFrame(0, index=list(config.WEEKDAY_ORDER), columns=columns)
        done = self.df.dropna(subset=["completed_at"])
        if done.empty:
            return pd.DataFrame(0, index=list(config.WEEKDAY_ORDER), columns=columns)
        matrix = pd.crosstab(
            done["completed_at"].dt.day_name(), done["completed_at"].dt.hour
        )
        return matrix.reindex(index=list(config.WEEKDAY_ORDER), columns=columns, fill_value=0)

    def estimate_vs_actual(self) -> pd.DataFrame:
        columns = ["task_id", "title", "category", "estimated_minutes", "actual_minutes"]
        if self.df.empty:
            return pd.DataFrame(columns=columns)
        done = self.df.dropna(subset=["actual_minutes"])
        return done[columns].copy()

    def overdue_frame(self, limit: int = 10) -> pd.DataFrame:
        columns = ["task_id", "title", "priority", "due_date", "days_late"]
        if self.df.empty:
            return pd.DataFrame(columns=columns)
        active = self.df[
            self.df["status"].isin(config.ACTIVE_STATUSES)
            & (self.df["due_date"].dt.date < self.today)
        ].copy()
        if active.empty:
            return pd.DataFrame(columns=columns)
        active["days_late"] = (
            pd.Timestamp(self.today) - active["due_date"]
        ).dt.days
        active = active.sort_values(["days_late", "priority"], ascending=[False, True])
        return active[columns].head(limit).reset_index(drop=True)

    def top_priority_frame(self, limit: int = 5) -> pd.DataFrame:
        columns = ["task_id", "title", "category", "priority", "due_date", "status"]
        if self.df.empty:
            return pd.DataFrame(columns=columns)
        active = self.df[self.df["status"].isin(config.ACTIVE_STATUSES)].copy()
        if active.empty:
            return pd.DataFrame(columns=columns)
        active["order"] = active["priority"].map(config.PRIORITY_ORDER).fillna(9)
        active = active.sort_values(["order", "due_date"]).head(limit)
        return active[columns].reset_index(drop=True)

    # --------------------------------------------------------------- insights
    def insights(self) -> list[str]:
        summary = self.summary()
        if summary["total_tasks"] == 0:
            return [
                "No tasks recorded yet. Add a task or seed the sample dataset "
                "to unlock insights."
            ]

        notes: list[str] = []
        by_category = self.category_breakdown()
        if len(by_category) and int(by_category["completed"].sum()) > 0:
            top = str(by_category["completed"].idxmax())
            notes.append(
                f"Most completed work comes from {top}: "
                f"{int(by_category.loc[top, 'completed'])} of "
                f"{summary['completed']} completions."
            )
            eligible = by_category[by_category["total"] >= 3]
            if len(eligible) >= 2:
                best = str(eligible["completion_rate"].idxmax())
                worst = str(eligible["completion_rate"].idxmin())
                if best != worst:
                    notes.append(
                        f"{best} tasks finish {eligible.loc[best, 'completion_rate']:.0f}% "
                        f"of the time, compared with "
                        f"{eligible.loc[worst, 'completion_rate']:.0f}% for {worst}."
                    )

        weekly = self.weekly_activity()
        if len(weekly) >= 8:
            recent = int(weekly["completed"].iloc[-4:].sum())
            previous = int(weekly["completed"].iloc[-8:-4].sum())
            if previous > 0:
                change = (recent - previous) / previous * 100
                direction = "up" if change >= 0 else "down"
                notes.append(
                    f"Completions are {direction} {abs(change):.0f}% over the last "
                    f"four weeks compared with the four weeks before "
                    f"({recent} vs {previous})."
                )
            elif recent > 0:
                notes.append(
                    f"{recent} tasks were completed in the last four weeks after "
                    "a quiet period."
                )

        if summary["overdue"]:
            notes.append(
                f"{summary['overdue']} active task(s) are overdue, "
                f"{summary['overdue_high']} of them high priority."
            )
        else:
            notes.append("Nothing is overdue right now - the backlog is under control.")

        if summary["completed"]:
            notes.append(
                f"{summary['on_time_rate']:.0f}% of completed tasks met their due date "
                f"and the average finish took {summary['avg_completion_days']:.1f} days."
            )

        pairs = self.estimate_vs_actual()
        if len(pairs):
            ratio = float((pairs["actual_minutes"] / pairs["estimated_minutes"]).mean())
            if ratio > 1.05:
                notes.append(
                    f"Tasks take about {(ratio - 1) * 100:.0f}% longer than estimated "
                    "- add buffer time to your plans."
                )
            elif ratio < 0.9:
                notes.append(
                    f"Tasks finish about {(1 - ratio) * 100:.0f}% faster than estimated "
                    "- your estimates are on the generous side."
                )
            else:
                notes.append("Estimated and actual effort are closely matched.")

        if summary["busiest_weekday"] != "-":
            notes.append(
                f"Most completions happen on {summary['busiest_weekday']} around "
                f"{summary['busiest_hour']}."
            )

        if summary["current_streak_days"] >= 2:
            notes.append(
                f"You are on a {summary['current_streak_days']}-day completion streak."
            )

        return notes[:8]
