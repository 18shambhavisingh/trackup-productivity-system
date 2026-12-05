"""Build the productivity report and console screenshots."""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from . import charts, config
from .analytics import summarize

MONO_FONT = "DejaVu Sans Mono"

CHART_CAPTIONS = {
    "status_pie": "Completed vs pending tasks.",
    "category_tasks": "Number of tasks in each category.",
    "priority_tasks": "High, medium and low priority tasks.",
    "completion_over_time": "Task completion over time.",
}


def format_report(tasks):
    """Return the productivity report as a printable string."""
    summary = summarize(tasks)
    lines = [
        "========= PRODUCTIVITY REPORT =========",
        f"Total Tasks       : {summary['total']}",
        f"Completed Tasks   : {summary['completed']}",
        f"Pending Tasks     : {summary['pending']}",
        f"In Progress       : {summary['in_progress']}",
        f"Overdue Tasks     : {summary['overdue']}",
        f"Completion Rate   : {summary['completion_rate']}%",
        "",
        "Category-wise Tasks:",
    ]
    for name, count in summary["category_counts"].items():
        lines.append(f"  {name:<12}: {count}")
    lines.append("")
    lines.append("Priority-wise Tasks:")
    for name, count in summary["priority_counts"].items():
        done = summary["completed_by_priority"][name]
        lines.append(f"  {name:<12}: {count} ({done} completed)")
    lines.append("=======================================")
    return "\n".join(lines)


def write_markdown_report(tasks, path=None, chart_paths=None):
    """Write a short Markdown report with the metrics and chart links."""
    path = Path(path) if path else config.REPORTS_DIR / "latest_report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = summarize(tasks)
    if chart_paths is None:
        chart_paths = charts.generate_all_charts(tasks)

    lines = [
        "# Track Up Productivity Report",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total tasks | {summary['total']} |",
        f"| Completed | {summary['completed']} |",
        f"| Pending | {summary['pending']} |",
        f"| In progress | {summary['in_progress']} |",
        f"| Overdue | {summary['overdue']} |",
        f"| Completion rate | {summary['completion_rate']}% |",
        "",
        "## Tasks by category",
        "",
        "| Category | Tasks | Completed |",
        "| --- | ---: | ---: |",
    ]
    for name in summary["category_counts"]:
        lines.append(
            f"| {name} | {summary['category_counts'][name]} | "
            f"{summary['completed_by_category'][name]} |"
        )

    lines += [
        "",
        "## Tasks by priority",
        "",
        "| Priority | Tasks | Completed |",
        "| --- | ---: | ---: |",
    ]
    for name in summary["priority_counts"]:
        lines.append(
            f"| {name} | {summary['priority_counts'][name]} | "
            f"{summary['completed_by_priority'][name]} |"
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
        family=MONO_FONT,
        color="#e6edf3",
        linespacing=1.32,
    )
    fig.savefig(path, dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path
