"""Console presentation helpers.

All printing goes through this module so the visual style stays consistent and
ANSI colour can be switched off automatically when output is piped (which is
what happens when evidence traces are captured).
"""

from __future__ import annotations

import os
import re
import sys
from datetime import date
from typing import Callable, Iterable, Sequence

from . import config, validators
from .exceptions import ValidationError
from .models import Task

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[90m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
CYAN = "\033[36m"

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_colour_enabled = False


def configure_colour(enabled: bool) -> None:
    global _colour_enabled
    _colour_enabled = bool(enabled) and os.environ.get("NO_COLOR") is None


def colour_supported() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def paint(text: object, code: str) -> str:
    text = str(text)
    return f"{code}{text}{RESET}" if _colour_enabled else text


def _width(text: str) -> int:
    return len(_ANSI_RE.sub("", str(text)))


def read_input(prompt: str) -> str:
    """Read a line, echoing it when stdin is piped.

    Interactive terminals already echo what the user types.  Piped input does
    not, so captured evidence traces would otherwise show prompts without
    answers.  Echoing only in the non-interactive case keeps both readable.
    """
    raw = input(prompt)
    if not sys.stdin.isatty():
        print(raw)
    return raw


def colour_for_status(status: str) -> str:
    return {
        "Completed": GREEN,
        "In Progress": CYAN,
        "Pending": YELLOW,
        "Cancelled": DIM,
    }.get(status, "")


def colour_for_priority(priority: str) -> str:
    return {"High": RED, "Medium": YELLOW, "Low": BLUE}.get(priority, "")


# --------------------------------------------------------------------------- #
# text blocks
# --------------------------------------------------------------------------- #
def banner() -> str:
    line = "=" * 74
    return "\n".join(
        [
            paint(line, CYAN),
            paint(f"  {config.APP_NAME} {config.VERSION}  |  {config.APP_SUBTITLE}", BOLD),
            paint(line, CYAN),
        ]
    )


def section(title: str) -> str:
    return f"\n{paint('--- ' + title + ' ' + '-' * max(0, 70 - len(title)), CYAN)}"


def render_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[object]],
    aligns: Sequence[str] | None = None,
    indent: str = "  ",
) -> str:
    column_count = len(headers)
    aligns = list(aligns) if aligns else ["left"] * column_count
    widths = []
    for index in range(column_count):
        cells = [str(row[index]) for row in rows]
        widths.append(max([_width(headers[index])] + [_width(cell) for cell in cells]))

    def format_row(cells: Sequence[object]) -> str:
        parts = []
        for index, cell in enumerate(cells):
            text = str(cell)
            padding = widths[index] - _width(text)
            if aligns[index] == "right":
                parts.append(" " * padding + text)
            else:
                parts.append(text + " " * padding)
        return indent + "  ".join(parts).rstrip()

    lines = [
        format_row([paint(header, BOLD) for header in headers]),
        indent + "  ".join("-" * width for width in widths),
    ]
    lines.extend(format_row(row) for row in rows)
    return "\n".join(lines)


def truncate(text: object, width: int) -> str:
    value = str(text)
    if len(value) <= width:
        return value
    return value[: max(1, width - 3)] + "..."


def task_rows(tasks: Iterable[Task]) -> list[list[str]]:
    rows = []
    for task in tasks:
        title = truncate(task.title, 36)
        due = task.due_date.isoformat()
        if task.is_overdue:
            due += " !"
        rows.append(
            [
                task.task_id,
                title,
                task.category,
                paint(task.priority, colour_for_priority(task.priority)),
                paint(task.status, colour_for_status(task.status)),
                due,
                str(task.smart_score),
            ]
        )
    return rows


def print_tasks(tasks: Sequence[Task], empty_message: str = "No tasks match the current filter.") -> None:
    if not tasks:
        print(f"  {paint(empty_message, DIM)}")
        return
    print(
        render_table(
            ("ID", "Title", "Category", "Priority", "Status", "Due", "Score"),
            task_rows(tasks),
            aligns=("left", "left", "left", "left", "left", "left", "right"),
        )
    )
    overdue = sum(1 for task in tasks if task.is_overdue)
    suffix = f", {overdue} overdue (!)" if overdue else ""
    print(paint(f"  {len(tasks)} task(s) listed{suffix}", DIM))


def describe_due(task: Task) -> str:
    days = task.days_until_due()
    if task.status == "Completed":
        return task.due_date.isoformat()
    if days < 0:
        return f"{task.due_date.isoformat()}  ({abs(days)} day(s) overdue)"
    if days == 0:
        return f"{task.due_date.isoformat()}  (due today)"
    return f"{task.due_date.isoformat()}  (in {days} day(s))"


def print_task(task: Task) -> None:
    print()
    print(
        f"  {paint(task.task_id, BOLD)}  {paint(task.title, BOLD)}"
    )
    print(paint("  " + "-" * 70, DIM))
    detail = [
        ("Category", task.category),
        ("Priority", f"{task.priority}  (smart bucket: {task.smart_bucket}, score {task.smart_score}/10)"),
        ("Status", paint(task.status, colour_for_status(task.status))),
        ("Created", task.created_at.strftime("%Y-%m-%d %H:%M")),
        ("Due", describe_due(task)),
        (
            "Completed",
            task.completed_at.strftime("%Y-%m-%d %H:%M") if task.completed_at else "-",
        ),
        ("Estimated", f"{task.estimated_minutes} min"),
        ("Actual", f"{task.actual_minutes} min" if task.actual_minutes is not None else "-"),
        ("Tags", ", ".join(task.tags) if task.tags else "-"),
        ("Description", task.description or "-"),
    ]
    for label, value in detail:
        print(f"  {label:<12}: {value}")
    print()


# --------------------------------------------------------------------------- #
# prompts
# --------------------------------------------------------------------------- #
def ask(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default not in (None, "") else ""
    raw = read_input(f"{label}{suffix}: ").strip()
    if raw:
        return raw
    return str(default) if default not in (None, "") else ""


def ask_value(
    label: str,
    validator: Callable[[str], object],
    *,
    default: object = None,
    allow_blank: bool = False,
    blank_value: object = None,
) -> object:
    suffix = f" [{default}]" if default not in (None, "") else ""
    while True:
        raw = read_input(f"{label}{suffix}: ").strip()
        if raw == "" and allow_blank:
            return blank_value
        if raw == "" and default is not None:
            raw = str(default)
        try:
            return validator(raw)
        except ValidationError as exc:
            print(f"  {paint('x', RED)} {exc}")


def ask_update_value(
    label: str,
    current: object,
    validator: Callable[[str], object],
    *,
    formatter: Callable[[object], str] = str,
) -> object:
    suffix = ""
    if current not in (None, "", []):
        suffix = f" [{formatter(current)}]"
    while True:
        raw = read_input(f"{label}{suffix}: ").strip()
        if raw == "":
            return None
        try:
            return validator(raw)
        except ValidationError as exc:
            print(f"  {paint('x', RED)} {exc}")


def ask_choice(label: str, choices: Sequence[str], default: str | None = None) -> str:
    options = "  ".join(f"[{index}] {choice}" for index, choice in enumerate(choices, 1))
    suffix = f" (default {default})" if default else ""
    while True:
        print(f"  {paint(label, BOLD)}{suffix}:")
        print(f"    {options}")
        raw = read_input("  > ").strip()
        if not raw:
            if default:
                return default
            print(f"  {paint('x', RED)} Please choose a number between 1 and {len(choices)}.")
            continue
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        try:
            return validators.validate_choice(raw, label.lower(), tuple(choices))
        except ValidationError as exc:
            print(f"  {paint('x', RED)} {exc}")


def ask_choice_optional(
    label: str, choices: Sequence[str], current: str
) -> str | None:
    options = "  ".join(f"[{index}] {choice}" for index, choice in enumerate(choices, 1))
    print(f"  {paint(label, BOLD)} [current: {current}]  (Enter to keep)")
    print(f"    {options}")
    while True:
        raw = read_input("  > ").strip()
        if not raw:
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1]
        try:
            return validators.validate_choice(raw, label.lower(), tuple(choices))
        except ValidationError as exc:
            print(f"  {paint('x', RED)} {exc}")


def ask_yes_no(label: str, default: bool = False) -> bool:
    marker = "Y/n" if default else "y/N"
    raw = read_input(f"{label} ({marker}): ").strip().lower()
    if not raw:
        return default
    return raw in {"y", "yes"}


def ask_menu(prompt: str = "Select an option") -> str:
    return read_input(f"\n{prompt}: ").strip()
