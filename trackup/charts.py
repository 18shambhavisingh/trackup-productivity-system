"""Create the four charts required by the project brief."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from . import config
from .analytics import completions_by_date, summarize

COMPLETED_COLOR = "#2e7d32"
PENDING_COLOR = "#f9a825"
PROGRESS_COLOR = "#1565c0"
HIGH_COLOR = "#c62828"
MEDIUM_COLOR = "#ef6c00"
LOW_COLOR = "#2e7d32"


def _finish(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def status_pie(tasks, path=None):
    """Pie chart showing completed, pending and in-progress tasks."""
    path = path or config.CHARTS_DIR / "status_pie.png"
    summary = summarize(tasks)
    values = [
        summary["completed"],
        summary["pending"],
        summary["in_progress"],
    ]
    labels = ["Completed", "Pending", "In Progress"]
    colors = [COMPLETED_COLOR, PENDING_COLOR, PROGRESS_COLOR]

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    if summary["total"] == 0:
        ax.text(0.5, 0.5, "No tasks to show yet", ha="center", va="center")
        ax.axis("off")
    else:
        ax.pie(
            values,
            labels=labels,
            colors=colors,
            autopct=lambda percent: f"{percent:.0f}%" if percent > 0 else "",
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5},
            textprops={"fontsize": 10},
        )
        ax.set_title("Completed vs Pending Tasks", fontsize=13, weight="bold")
        ax.axis("equal")
    return _finish(fig, path)


def category_bar(tasks, path=None):
    """Bar chart showing how many tasks belong to each category."""
    path = path or config.CHARTS_DIR / "category_tasks.png"
    summary = summarize(tasks)
    names = list(summary["category_counts"].keys())
    counts = list(summary["category_counts"].values())

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    bars = ax.bar(names, counts, color="#5c6bc0", edgecolor="#283593")
    ax.set_title("Tasks in Each Category", fontsize=13, weight="bold")
    ax.set_xlabel("Category")
    ax.set_ylabel("Number of tasks")
    ax.set_ylim(0, max(counts) + 2 if counts else 2)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.bar_label(bars, padding=2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return _finish(fig, path)


def priority_bar(tasks, path=None):
    """Bar chart showing total and completed tasks for each priority."""
    path = path or config.CHARTS_DIR / "priority_tasks.png"
    summary = summarize(tasks)
    names = list(summary["priority_counts"].keys())
    totals = list(summary["priority_counts"].values())
    completed = [summary["completed_by_priority"][name] for name in names]
    positions = range(len(names))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    total_bars = ax.bar(
        [p - width / 2 for p in positions],
        totals,
        width,
        label="Total",
        color="#90a4ae",
    )
    done_bars = ax.bar(
        [p + width / 2 for p in positions],
        completed,
        width,
        label="Completed",
        color=COMPLETED_COLOR,
    )
    ax.set_title("High, Medium and Low Priority Tasks", fontsize=13, weight="bold")
    ax.set_xlabel("Priority")
    ax.set_ylabel("Number of tasks")
    ax.set_xticks(list(positions))
    ax.set_xticklabels(names)
    ax.set_ylim(0, max(totals + completed) + 2 if totals else 2)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.bar_label(total_bars, padding=2)
    ax.bar_label(done_bars, padding=2)
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return _finish(fig, path)


def completion_line(tasks, path=None):
    """Line chart showing how the number of completed tasks grows over time."""
    path = path or config.CHARTS_DIR / "completion_over_time.png"
    counts = completions_by_date(tasks)

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    if counts.empty:
        ax.text(0.5, 0.5, "No completion dates recorded", ha="center", va="center")
        ax.axis("off")
    else:
        dates = list(counts.index)
        cumulative = counts.cumsum().tolist()
        ax.plot(dates, cumulative, marker="o", color=COMPLETED_COLOR, linewidth=2)
        ax.fill_between(dates, cumulative, color=COMPLETED_COLOR, alpha=0.15)
        for x, y in zip(dates, cumulative):
            ax.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 7),
                        ha="center", fontsize=8)
        ax.set_title("Task Completion Over Time", fontsize=13, weight="bold")
        ax.set_xlabel("Completion date")
        ax.set_ylabel("Cumulative completed tasks")
        ax.set_ylim(0, max(cumulative) + 2)
        ax.grid(linestyle="--", alpha=0.4)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        fig.autofmt_xdate(rotation=30)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    return _finish(fig, path)


def generate_all_charts(tasks, out_dir=None):
    """Create all four charts and return a dictionary of name -> path."""
    out_dir = Path(out_dir) if out_dir else config.CHARTS_DIR
    return {
        "status_pie": status_pie(tasks, out_dir / "status_pie.png"),
        "category_tasks": category_bar(tasks, out_dir / "category_tasks.png"),
        "priority_tasks": priority_bar(tasks, out_dir / "priority_tasks.png"),
        "completion_over_time": completion_line(
            tasks, out_dir / "completion_over_time.png"
        ),
    }
