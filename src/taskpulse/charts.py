"""Matplotlib charts for TaskPulse.

Each chart is a standalone PNG that can be dropped into the report, and the
same plotting helpers are reused for the combined dashboard.  Every function
checks for data first and draws a friendly empty-state message instead of
crashing when the store is empty.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless rendering; no display required

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

from . import config
from .analytics import ProductivityAnalyzer

INK = "#1f2933"
MUTED = "#6b7280"
GRID = "#e5e7eb"
BLUE = "#2E86AB"
ORANGE = "#F18F01"
GREEN = "#2f9e7e"
RED = "#C0392B"
PRIORITY_COLORS = {"High": RED, "Medium": ORANGE, "Low": BLUE}
CATEGORY_COLORS = ("#2E86AB", "#F18F01", "#2f9e7e", "#C0392B", "#7b5ea7", "#6b7280")

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": "#cbd5e1",
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    }
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _finish(ax, title: str, xlabel: str = "", ylabel: str = "", grid_axis: str = "y") -> None:
    ax.set_title(title, pad=12)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if grid_axis:
        ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _empty_state(ax, message: str = "No data yet - add or seed tasks first.") -> None:
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        transform=ax.transAxes,
        color=MUTED,
        fontsize=11,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)


def _save(fig: plt.Figure, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# --------------------------------------------------------------------------- #
# reusable plot fragments
# --------------------------------------------------------------------------- #
def _plot_weekly(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    frame = analyzer.weekly_activity()
    if frame.empty or frame["completed"].sum() == 0:
        _empty_state(ax, "No completions recorded yet.")
        _finish(ax, "Weekly Task Completions", "Week starting", "Tasks completed")
        return
    ax.plot(
        frame["week"],
        frame["completed"],
        color=BLUE,
        marker="o",
        markersize=4,
        linewidth=2,
        label="Completed",
    )
    if len(frame) >= 4:
        rolling = frame["completed"].rolling(4).mean()
        ax.plot(
            frame["week"],
            rolling,
            color=ORANGE,
            linewidth=1.8,
            linestyle="--",
            label="4-week moving average",
        )
    ax.fill_between(frame["week"], frame["completed"], color=BLUE, alpha=0.12)
    last = frame.iloc[-1]
    ax.annotate(
        f"{int(last['completed'])}",
        xy=(last["week"], last["completed"]),
        xytext=(0, 9),
        textcoords="offset points",
        ha="center",
        fontsize=9,
        color=BLUE,
        fontweight="bold",
    )
    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    _finish(ax, "Weekly Task Completions", "Week starting", "Tasks completed")


def _plot_created_vs_completed(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    frame = analyzer.weekly_activity()
    if frame.empty or frame[["created", "completed"]].to_numpy().sum() == 0:
        _empty_state(ax)
        _finish(ax, "Created vs Completed per Week", "Week starting", "Tasks")
        return
    positions = np.arange(len(frame))
    width = 0.4
    ax.bar(positions - width / 2, frame["created"], width, color=ORANGE, label="Created")
    ax.bar(positions + width / 2, frame["completed"], width, color=GREEN, label="Completed")
    step = max(1, len(frame) // 10)
    ax.set_xticks(positions[::step])
    ax.set_xticklabels(
        [stamp.strftime("%d %b") for stamp in frame["week"][::step]],
        rotation=45,
        ha="right",
    )
    ax.legend(frameon=False, fontsize=9)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _finish(ax, "Created vs Completed per Week", "Week starting", "Number of tasks")


def _plot_category_donut(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    frame = analyzer.category_breakdown()
    totals = frame["total"] if len(frame) else frame
    totals = totals[totals > 0] if len(totals) else totals
    if len(totals) == 0:
        _empty_state(ax)
        ax.set_title("Task Distribution by Category", pad=12)
        return
    colors = CATEGORY_COLORS[: len(totals)]
    wedges, _texts, autotexts = ax.pie(
        totals.values,
        autopct=lambda pct: f"{pct:.0f}%",
        startangle=90,
        colors=colors,
        wedgeprops={"width": 0.42, "edgecolor": "white"},
        pctdistance=0.79,
    )
    for text in autotexts:
        text.set_color("white")
        text.set_fontsize(8)
        text.set_fontweight("bold")
    ax.legend(
        wedges,
        [f"{name} ({int(value)})" for name, value in zip(totals.index, totals.values)],
        loc="center left",
        bbox_to_anchor=(0.96, 0.5),
        frameon=False,
        fontsize=9,
    )
    ax.text(0, 0, f"{int(totals.sum())}\ntasks", ha="center", va="center", fontsize=12, color=INK)
    ax.set_title("Task Distribution by Category", pad=12)
    ax.axis("equal")


def _plot_category_rate(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    frame = analyzer.category_breakdown()
    frame = frame[frame["total"] > 0] if len(frame) else frame
    if len(frame) == 0:
        _empty_state(ax)
        _finish(ax, "Completion Rate by Category", "Completion rate (%)", "")
        return
    ordered = frame.sort_values("completion_rate")
    colors = [GREEN if value >= 60 else ORANGE if value >= 35 else RED for value in ordered["completion_rate"]]
    bars = ax.barh(ordered.index, ordered["completion_rate"], color=colors, height=0.55)
    for bar, value in zip(bars, ordered["completion_rate"]):
        ax.text(
            value + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.0f}%",
            va="center",
            fontsize=9,
            color=INK,
        )
    ax.set_xlim(0, 108)
    _finish(ax, "Completion Rate by Category", "Completion rate (%)", "", grid_axis="x")


def _plot_priority(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    frame = analyzer.priority_breakdown()
    frame = frame[frame["total"] > 0] if len(frame) else frame
    if len(frame) == 0:
        _empty_state(ax)
        _finish(ax, "Tasks by Priority", "Priority", "Number of tasks")
        return
    positions = np.arange(len(frame))
    width = 0.38
    ax.bar(
        positions - width / 2,
        frame["total"],
        width,
        color=[PRIORITY_COLORS[name] for name in frame.index],
        label="Total",
    )
    ax.bar(
        positions + width / 2,
        frame["completed"],
        width,
        color="#cbd5e1",
        label="Completed",
    )
    for position, total, done in zip(positions, frame["total"], frame["completed"]):
        ax.text(position - width / 2, total + 0.4, str(int(total)), ha="center", fontsize=9)
        ax.text(position + width / 2, done + 0.4, str(int(done)), ha="center", fontsize=9, color=MUTED)
    ax.set_xticks(positions)
    ax.set_xticklabels(frame.index)
    ax.legend(frameon=False, fontsize=9)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    _finish(ax, "Tasks by Priority", "Priority", "Number of tasks")


def _plot_heatmap(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    matrix = analyzer.weekday_hour_matrix()
    if matrix.to_numpy().sum() == 0:
        _empty_state(ax, "No completion timestamps yet.")
        _finish(ax, "When Work Gets Completed", "Hour of day", "Weekday")
        return
    data = matrix.to_numpy()
    image = ax.imshow(data, aspect="auto", cmap="YlGnBu")
    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f"{hour:02d}" for hour in range(0, 24, 2)])
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    colorbar = ax.figure.colorbar(image, ax=ax, pad=0.02, fraction=0.04)
    colorbar.set_label("Tasks completed")
    peak = data.max()
    if peak <= 12 and data.shape[1] <= 24:
        for row in range(data.shape[0]):
            for column in range(data.shape[1]):
                value = int(data[row, column])
                if value:
                    ax.text(
                        column,
                        row,
                        str(value),
                        ha="center",
                        va="center",
                        fontsize=6.5,
                        color="white" if value > peak * 0.6 else INK,
                    )
    _finish(ax, "When Work Gets Completed", "Hour of day", "Weekday", grid_axis="")


def _plot_estimate(ax: plt.Axes, analyzer: ProductivityAnalyzer) -> None:
    pairs = analyzer.estimate_vs_actual()
    if pairs.empty:
        _empty_state(ax, "No completed tasks with actual effort recorded.")
        _finish(ax, "Estimated vs Actual Effort", "Estimated minutes", "Actual minutes")
        return
    colors = [
        CATEGORY_COLORS[config.CATEGORIES.index(name) % len(CATEGORY_COLORS)]
        for name in pairs["category"]
    ]
    ax.scatter(
        pairs["estimated_minutes"],
        pairs["actual_minutes"],
        c=colors,
        s=46,
        alpha=0.8,
        edgecolor="white",
        linewidth=0.6,
    )
    limit = max(
        float(pairs["estimated_minutes"].max()),
        float(pairs["actual_minutes"].max()),
    ) * 1.08
    ax.plot([0, limit], [0, limit], color=MUTED, linestyle="--", linewidth=1.2, label="Perfect estimate")
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    _finish(ax, "Estimated vs Actual Effort", "Estimated minutes", "Actual minutes", grid_axis="both")


# --------------------------------------------------------------------------- #
# public chart builders
# --------------------------------------------------------------------------- #
def weekly_completions_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.2))
    _plot_weekly(ax, analyzer)
    return _save(fig, path)


def created_vs_completed_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.2))
    _plot_created_vs_completed(ax, analyzer)
    return _save(fig, path)


def category_donut_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 5.6))
    _plot_category_donut(ax, analyzer)
    return _save(fig, path)


def category_rate_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.2))
    _plot_category_rate(ax, analyzer)
    return _save(fig, path)


def priority_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 5.2))
    _plot_priority(ax, analyzer)
    return _save(fig, path)


def estimate_actual_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(8.5, 6))
    _plot_estimate(ax, analyzer)
    return _save(fig, path)


def heatmap_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(11, 5))
    _plot_heatmap(ax, analyzer)
    return _save(fig, path)


def dashboard_chart(analyzer: ProductivityAnalyzer, path: str | Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))
    _plot_weekly(axes[0, 0], analyzer)
    _plot_category_rate(axes[0, 1], analyzer)
    _plot_priority(axes[1, 0], analyzer)
    _plot_heatmap(axes[1, 1], analyzer)
    summary = analyzer.summary()
    fig.suptitle(
        f"TaskPulse Productivity Dashboard  |  {summary['completed']} completed  "
        f"{summary['completion_rate']:.0f}% completion  "
        f"score {summary['productivity_score']:.0f}/100",
        fontsize=14,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    return _save(fig, path)


def generate_all(
    analyzer: ProductivityAnalyzer, out_dir: str | Path | None = None
) -> dict[str, Path]:
    """Render every chart and return a name -> path mapping."""
    directory = Path(out_dir) if out_dir else config.CHARTS_DIR
    return {
        "weekly_completions": weekly_completions_chart(
            analyzer, directory / "weekly_completions.png"
        ),
        "created_vs_completed": created_vs_completed_chart(
            analyzer, directory / "created_vs_completed.png"
        ),
        "category_distribution": category_donut_chart(
            analyzer, directory / "category_distribution.png"
        ),
        "category_completion_rate": category_rate_chart(
            analyzer, directory / "category_completion_rate.png"
        ),
        "priority_mix": priority_chart(analyzer, directory / "priority_mix.png"),
        "estimate_vs_actual": estimate_actual_chart(
            analyzer, directory / "estimate_vs_actual.png"
        ),
        "weekday_hour_heatmap": heatmap_chart(
            analyzer, directory / "weekday_hour_heatmap.png"
        ),
        "dashboard": dashboard_chart(analyzer, directory / "dashboard.png"),
    }
