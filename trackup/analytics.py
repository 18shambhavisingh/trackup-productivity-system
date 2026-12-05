"""Productivity analysis using pandas."""

import pandas as pd

from .config import CATEGORIES, PRIORITIES

COLUMNS = [
    "task_id",
    "title",
    "description",
    "category",
    "priority",
    "status",
    "due_date",
    "created_at",
    "completed_at",
]


def build_dataframe(tasks):
    """Convert the list of task dictionaries into a pandas DataFrame."""
    if not tasks:
        return pd.DataFrame(columns=COLUMNS)

    df = pd.DataFrame(tasks)
    for column in ("due_date", "created_at", "completed_at"):
        if column in df.columns:
            df[column] = pd.to_datetime(df[column], errors="coerce")
    return df


def summarize(tasks, today=None):
    """Return the main productivity numbers as a dictionary."""
    today = pd.Timestamp(today).normalize() if today is not None else pd.Timestamp.today().normalize()
    df = build_dataframe(tasks)
    total = len(df)

    summary = {
        "total": total,
        "completed": 0,
        "pending": 0,
        "in_progress": 0,
        "overdue": 0,
        "completion_rate": 0.0,
        "category_counts": {name: 0 for name in CATEGORIES},
        "completed_by_category": {name: 0 for name in CATEGORIES},
        "priority_counts": {name: 0 for name in PRIORITIES},
        "completed_by_priority": {name: 0 for name in PRIORITIES},
    }
    if total == 0:
        return summary

    completed_mask = df["status"] == "Completed"
    summary["completed"] = int(completed_mask.sum())
    summary["pending"] = int((df["status"] == "Pending").sum())
    summary["in_progress"] = int((df["status"] == "In Progress").sum())
    summary["overdue"] = int(
        ((df["status"] != "Completed") & (df["due_date"] < today)).sum()
    )
    summary["completion_rate"] = round(summary["completed"] / total * 100, 1)

    for name in CATEGORIES:
        in_category = df["category"] == name
        summary["category_counts"][name] = int(in_category.sum())
        summary["completed_by_category"][name] = int(
            (in_category & completed_mask).sum()
        )

    for name in PRIORITIES:
        in_priority = df["priority"] == name
        summary["priority_counts"][name] = int(in_priority.sum())
        summary["completed_by_priority"][name] = int(
            (in_priority & completed_mask).sum()
        )

    return summary


def completions_by_date(tasks):
    """Return a pandas Series with the number of completions on each date."""
    df = build_dataframe(tasks)
    if df.empty:
        return pd.Series(dtype="int64")

    done = df[df["status"] == "Completed"].dropna(subset=["completed_at"])
    if done.empty:
        return pd.Series(dtype="int64")

    counts = done.groupby(done["completed_at"].dt.date).size()
    return counts.sort_index()
