"""Report generation: Markdown, CSV and console-capture images.

The Markdown report is the artefact a reviewer reads, so it repeats the
metrics, the insights and every chart in one document.  ``render_console_png``
turns a real captured terminal session into an image for the submission
screenshots folder.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from typing import Mapping

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from . import config
from .analytics import ProductivityAnalyzer

MONO_FONT = "DejaVu Sans Mono"


def _md(value: object) -> str:
    return str(value).replace("|", r"\|")


def _metric_rows(summary: Mapping[str, object]) -> list[tuple[str, str]]:
    return [
        ("Total tasks", str(summary["total_tasks"])),
        ("Completed", str(summary["completed"])),
        ("Active (pending + in progress)", str(summary["active"])),
        ("Cancelled", str(summary["cancelled"])),
        ("Overdue (active)", str(summary["overdue"])),
        ("Completion rate", f"{summary['completion_rate']}%"),
        ("On-time completion rate", f"{summary['on_time_rate']}%"),
        ("Average days to complete", f"{summary['avg_completion_days']}"),
        ("Estimate accuracy", f"{summary['estimate_accuracy']}%"),
        ("Productivity score", f"{summary['productivity_score']}/100"),
        ("Current completion streak", f"{summary['current_streak_days']} day(s)"),
        ("Top category", str(summary["top_category"])),
        ("Busiest completion window", f"{summary['busiest_weekday']} {summary['busiest_hour']}"),
    ]


def write_markdown_report(
    analyzer: ProductivityAnalyzer,
    chart_paths: Mapping[str, Path],
    path: str | Path | None = None,
) -> Path:
    path = Path(path) if path else config.REPORTS_DIR / "productivity_report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = analyzer.summary()
    insights = analyzer.insights()
    generated = datetime.now().strftime("%d %B %Y, %H:%M")

    lines: list[str] = []
    lines.append("# TaskPulse Productivity Report")
    lines.append("")
    lines.append(f"*Generated on {generated} by `python main.py --report`.*")
    lines.append("")
    lines.append("## 1. Executive summary")
    lines.append("")
    for note in insights:
        lines.append(f"- {note}")
    lines.append("")
    lines.append("## 2. Key metrics")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("| --- | ---: |")
    for label, value in _metric_rows(summary):
        lines.append(f"| {_md(label)} | {_md(value)} |")
    lines.append("")
    lines.append(
        "The **productivity score** is a weighted blend of completion rate (40%), "
        "on-time rate (25%), estimate accuracy (15%), weekly consistency (10%) and "
        "high-priority follow-through (10%)."
    )
    lines.append("")

    lines.append("## 3. Category breakdown")
    lines.append("")
    by_category = analyzer.category_breakdown()
    if by_category.empty or int(by_category["total"].sum()) == 0:
        lines.append("_No category data available._")
    else:
        lines.append("| Category | Total | Completed | Active | Overdue | Completion rate |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        for name, row in by_category.iterrows():
            lines.append(
                f"| {_md(name)} | {int(row['total'])} | {int(row['completed'])} | "
                f"{int(row['active'])} | {int(row['overdue'])} | {row['completion_rate']}% |"
            )
    lines.append("")

    lines.append("## 4. Priority breakdown")
    lines.append("")
    by_priority = analyzer.priority_breakdown()
    if by_priority.empty or int(by_priority["total"].sum()) == 0:
        lines.append("_No priority data available._")
    else:
        lines.append("| Priority | Total | Completed | Active | Overdue | Completion rate |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        for name, row in by_priority.iterrows():
            lines.append(
                f"| {_md(name)} | {int(row['total'])} | {int(row['completed'])} | "
                f"{int(row['active'])} | {int(row['overdue'])} | {row['completion_rate']}% |"
            )
    lines.append("")

    lines.append("## 5. Weekly activity")
    lines.append("")
    weekly = analyzer.weekly_activity()
    if weekly.empty:
        lines.append("_No weekly data available._")
    else:
        lines.append("| Week starting | Created | Completed |")
        lines.append("| --- | ---: | ---: |")
        for _, row in weekly.tail(10).iterrows():
            lines.append(
                f"| {row['week'].strftime('%d %b %Y')} | {int(row['created'])} | "
                f"{int(row['completed'])} |"
            )
    lines.append("")

    lines.append("## 6. Overdue tasks")
    lines.append("")
    overdue = analyzer.overdue_frame(limit=10)
    if overdue.empty:
        lines.append("_Nothing is overdue._")
    else:
        lines.append("| Task | Title | Priority | Due date | Days late |")
        lines.append("| --- | --- | --- | --- | ---: |")
        for _, row in overdue.iterrows():
            lines.append(
                f"| {row['task_id']} | {_md(row['title'])} | {row['priority']} | "
                f"{row['due_date'].strftime('%d %b %Y')} | {int(row['days_late'])} |"
            )
    lines.append("")

    lines.append("## 7. Visual analysis")
    lines.append("")
    captions = {
        "weekly_completions": "Weekly completion trend with a four-week moving average.",
        "created_vs_completed": "Tasks created versus tasks completed each week.",
        "category_distribution": "Share of all tasks by category.",
        "category_completion_rate": "Completion rate per category; red bars need attention.",
        "priority_mix": "Priority mix and how much of each priority is finished.",
        "estimate_vs_actual": "Estimated versus actual effort; points below the line finished early.",
        "weekday_hour_heatmap": "Completion heatmap by weekday and hour.",
        "dashboard": "Combined dashboard view.",
    }
    for name, chart_path in chart_paths.items():
        if not Path(chart_path).exists():
            continue
        relative = Path(os.path.relpath(Path(chart_path), path.parent)).as_posix()
        lines.append(f"### {name.replace('_', ' ').title()}")
        lines.append("")
        lines.append(f"![{name}]({relative})")
        lines.append("")
        if name in captions:
            lines.append(f"*{captions[name]}*")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(
        "Report produced by the TaskPulse analytics module "
        f"(v{config.VERSION}) using pandas and matplotlib."
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_metrics_csv(
    analyzer: ProductivityAnalyzer, path: str | Path | None = None
) -> Path:
    path = Path(path) if path else config.REPORTS_DIR / "metrics.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = analyzer.summary()
    rows = ["metric,value"]
    for label, value in _metric_rows(summary):
        safe = str(value).replace(",", ";")
        rows.append(f"{label},{safe}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


def generate_reports(
    analyzer: ProductivityAnalyzer,
    chart_paths: Mapping[str, Path],
    out_dir: str | Path | None = None,
) -> dict[str, Path]:
    directory = Path(out_dir) if out_dir else config.REPORTS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    stamp = date.today().isoformat()
    markdown = write_markdown_report(
        analyzer, chart_paths, directory / f"productivity_report_{stamp}.md"
    )
    latest = directory / "latest_report.md"
    latest.write_text(markdown.read_text(encoding="utf-8"), encoding="utf-8")
    metrics = write_metrics_csv(analyzer, directory / "metrics.csv")
    return {"report": markdown, "latest": latest, "metrics": metrics}


def render_console_png(
    text: str,
    path: str | Path,
    *,
    title: str = "TaskPulse console session",
    font_size: float = 7.4,
    max_lines: int = 90,
) -> Path:
    """Render captured terminal text as a transparent-to-the-eye "screenshot"."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    for raw_line in text.replace("\t", "    ").rstrip("\n").split("\n"):
        while len(raw_line) > 150:
            lines.append(raw_line[:150])
            raw_line = raw_line[150:]
        lines.append(raw_line)
    if len(lines) > max_lines:
        lines = lines[:max_lines] + [
            f"... output truncated ({len(lines)} lines captured)"
        ]

    header = [title, "=" * min(110, max(len(title), 60))]
    body_lines = header + lines
    width = max((len(line) for line in body_lines), default=80)
    char_w = 0.60 * font_size / 72
    char_h = 1.30 * font_size / 72
    fig_w = min(17.5, max(7.5, width * char_w + 0.45))
    fig_h = len(body_lines) * char_h + 0.55

    fig = plt.figure(figsize=(fig_w, fig_h), dpi=110)
    fig.patch.set_facecolor("#0f1419")
    fig.text(
        0.012,
        0.985,
        "\n".join(body_lines),
        va="top",
        ha="left",
        fontsize=font_size,
        family=MONO_FONT,
        color="#d6dee6",
        linespacing=1.30,
    )
    fig.savefig(path, dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path
