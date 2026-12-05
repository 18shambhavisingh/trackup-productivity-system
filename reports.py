"""Productivity report and charts for Track Up."""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from tasks import CATEGORIES, PRIORITIES

ROOT = Path(__file__).resolve().parent
DEFAULT_CHARTS = ROOT / "output" / "charts"
DEFAULT_REPORT = ROOT / "output" / "reports" / "latest_report.md"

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

CHART_CAPTIONS = {
    "status_pie": "Completed vs pending tasks.",
    "category_tasks": "Number of tasks in each category.",
    "priority_tasks": "High, medium and low priority tasks.",
    "completion_over_time": "Task completion over time.",
}


def build_frame(rows):
    """Convert the task list into a pandas DataFrame."""
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    frame = pd.DataFrame(rows)
    for column in ("due_date", "created_at", "completed_at"):
        if column in frame.columns:
            frame[column] = pd.to_datetime(frame[column], errors="coerce")
    return frame


def summary(rows, today=None):
    """Return the main productivity numbers as a dictionary."""
    today = (
        pd.Timestamp(today).normalize()
        if today is not None
        else pd.Timestamp.today().normalize()
    )
    frame = build_frame(rows)
    total = len(frame)

    result = {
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
        return result

    completed = frame["status"] == "Completed"
    result["completed"] = int(completed.sum())
    result["pending"] = int((frame["status"] == "Pending").sum())
    result["in_progress"] = int((frame["status"] == "In Progress").sum())
    result["overdue"] = int(
        ((frame["status"] != "Completed") & (frame["due_date"] < today)).sum()
    )
    result["completion_rate"] = round(result["completed"] / total * 100, 1)

    for name in CATEGORIES:
        in_category = frame["category"] == name
        result["category_counts"][name] = int(in_category.sum())
        result["completed_by_category"][name] = int(
            (in_category & completed).sum()
        )

    for name in PRIORITIES:
        in_priority = frame["priority"] == name
        result["priority_counts"][name] = int(in_priority.sum())
        result["completed_by_priority"][name] = int(
            (in_priority & completed).sum()
        )

    return result


def completions_by_date(rows):
    """Return the number of completions on each date as a pandas Series."""
    frame = build_frame(rows)
    if frame.empty:
        return pd.Series(dtype="int64")
    done = frame[frame["status"] == "Completed"].dropna(subset=["completed_at"])
    if done.empty:
        return pd.Series(dtype="int64")
    return done.groupby(done["completed_at"].dt.date).size().sort_index()


def report_text(rows):
    """Return the productivity report as a printable string."""
    data = summary(rows)
    lines = [
        "========= PRODUCTIVITY REPORT =========",
        f"Total Tasks       : {data['total']}",
        f"Completed Tasks   : {data['completed']}",
        f"Pending Tasks     : {data['pending']}",
        f"In Progress       : {data['in_progress']}",
        f"Overdue Tasks     : {data['overdue']}",
        f"Completion Rate   : {data['completion_rate']}%",
        "",
        "Category-wise Tasks:",
    ]
    for name, count in data["category_counts"].items():
        lines.append(f"  {name:<12}: {count}")
    lines.append("")
    lines.append("Priority-wise Tasks:")
    for name, count in data["priority_counts"].items():
        done = data["completed_by_priority"][name]
        lines.append(f"  {name:<12}: {count} ({done} completed)")
    lines.append("=======================================")
    return "\n".join(lines)


def _save(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path


def _status_pie(rows, path):
    data = summary(rows)
    values = [data["completed"], data["pending"], data["in_progress"]]
    labels = ["Completed", "Pending", "In Progress"]
    colors = ["#2e7d32", "#f9a825", "#1565c0"]

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    if data["total"] == 0:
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
        )
        ax.set_title("Completed vs Pending Tasks", fontsize=13, weight="bold")
        ax.axis("equal")
    return _save(fig, path)


def _category_bar(rows, path):
    data = summary(rows)
    names = list(data["category_counts"])
    counts = list(data["category_counts"].values())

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
    return _save(fig, path)


def _priority_bar(rows, path):
    data = summary(rows)
    names = list(data["priority_counts"])
    totals = list(data["priority_counts"].values())
    completed = [data["completed_by_priority"][name] for name in names]
    positions = range(len(names))
    width = 0.36

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    total_bars = ax.bar(
        [p - width / 2 for p in positions], totals, width,
        label="Total", color="#90a4ae",
    )
    done_bars = ax.bar(
        [p + width / 2 for p in positions], completed, width,
        label="Completed", color="#2e7d32",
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
    return _save(fig, path)


def _completion_line(rows, path):
    counts = completions_by_date(rows)

    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    if counts.empty:
        ax.text(0.5, 0.5, "No completion dates recorded", ha="center", va="center")
        ax.axis("off")
    else:
        dates = list(counts.index)
        cumulative = counts.cumsum().tolist()
        ax.plot(dates, cumulative, marker="o", color="#2e7d32", linewidth=2)
        ax.fill_between(dates, cumulative, color="#2e7d32", alpha=0.15)
        for x, y in zip(dates, cumulative):
            ax.annotate(
                str(y), (x, y), textcoords="offset points", xytext=(0, 7),
                ha="center", fontsize=8,
            )
        ax.set_title("Task Completion Over Time", fontsize=13, weight="bold")
        ax.set_xlabel("Completion date")
        ax.set_ylabel("Cumulative completed tasks")
        ax.set_ylim(0, max(cumulative) + 2)
        ax.grid(linestyle="--", alpha=0.4)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        fig.autofmt_xdate(rotation=30)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    return _save(fig, path)


def draw_charts(rows, out_dir=None):
    """Create the four charts and return a dictionary of name -> path."""
    out_dir = Path(out_dir) if out_dir else DEFAULT_CHARTS
    return {
        "status_pie": _status_pie(rows, out_dir / "status_pie.png"),
        "category_tasks": _category_bar(rows, out_dir / "category_tasks.png"),
        "priority_tasks": _priority_bar(rows, out_dir / "priority_tasks.png"),
        "completion_over_time": _completion_line(
            rows, out_dir / "completion_over_time.png"
        ),
    }


def write_report(rows, path=None, chart_paths=None):
    """Write a short Markdown report and return its path."""
    path = Path(path) if path else DEFAULT_REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    data = summary(rows)
    if chart_paths is None:
        chart_paths = draw_charts(rows)

    lines = [
        "# Track Up Productivity Report",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total tasks | {data['total']} |",
        f"| Completed | {data['completed']} |",
        f"| Pending | {data['pending']} |",
        f"| In progress | {data['in_progress']} |",
        f"| Overdue | {data['overdue']} |",
        f"| Completion rate | {data['completion_rate']}% |",
        "",
        "## Tasks by category",
        "",
        "| Category | Tasks | Completed |",
        "| --- | ---: | ---: |",
    ]
    for name in data["category_counts"]:
        lines.append(
            f"| {name} | {data['category_counts'][name]} | "
            f"{data['completed_by_category'][name]} |"
        )

    lines += [
        "",
        "## Tasks by priority",
        "",
        "| Priority | Tasks | Completed |",
        "| --- | ---: | ---: |",
    ]
    for name in data["priority_counts"]:
        lines.append(
            f"| {name} | {data['priority_counts'][name]} | "
            f"{data['completed_by_priority'][name]} |"
        )

    lines += ["", "## Charts", ""]
    for name, chart_path in chart_paths.items():
        relative = Path(os.path.relpath(chart_path, path.parent)).as_posix()
        lines.append(f"### {name.replace('_', ' ').title()}")
        lines.append("")
        lines.append(f"![{name}]({relative})")
        lines.append("")
        lines.append(f"*{CHART_CAPTIONS.get(name, '')}*")
        lines.append("")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def render_console_png(text, path, title="Track Up console session", max_lines=90):
    """Render captured console text as a screenshot-style PNG image."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    for raw_line in text.replace("\t", "    ").rstrip("\n").split("\n"):
        while len(raw_line) > 110:
            lines.append(raw_line[:110])
            raw_line = raw_line[110:]
        lines.append(raw_line)
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [
            f"... output truncated ({len(lines)} lines captured)"
        ]

    header = [title, "=" * min(90, max(len(title), 60))]
    body = header + lines
    width = max((len(line) for line in body), default=80)

    font_size = 7.6
    char_width = 0.60 * font_size / 72
    char_height = 1.32 * font_size / 72
    figure_width = min(16.0, max(7.0, width * char_width + 0.5))
    figure_height = len(body) * char_height + 0.6

    fig = plt.figure(figsize=(figure_width, figure_height), dpi=110)
    fig.patch.set_facecolor("#101418")
    fig.text(
        0.012,
        0.985,
        "\n".join(body),
        va="top",
        ha="left",
        fontsize=font_size,
        family="DejaVu Sans Mono",
        color="#e6edf3",
        linespacing=1.32,
    )
    fig.savefig(path, dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path
