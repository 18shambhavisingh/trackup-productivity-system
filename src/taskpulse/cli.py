"""Interactive application shell and command line entry point."""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config, ui, validators
from .analytics import ProductivityAnalyzer
from .charts import generate_all
from .exceptions import TaskPulseError, ValidationError
from .logsetup import setup_logging
from .reports import generate_reports
from .task_manager import TaskManager

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# entry point
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="taskpulse",
        description=(
            "TaskPulse - an integrated productivity management system for "
            "tasks, analytics and visual insights."
        ),
        epilog=(
            "Examples:\n"
            "  python main.py                 open the interactive menu\n"
            "  python main.py --seed          create 140 sample tasks\n"
            "  python main.py --demo          run the scripted end-to-end demo\n"
            "  python main.py --report        regenerate charts and reports\n"
            "  python main.py --reset         delete all task data"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--seed", action="store_true", help="seed a realistic sample dataset")
    parser.add_argument(
        "--count",
        type=int,
        default=140,
        metavar="N",
        help="number of sample tasks for --seed (default: 140)",
    )
    parser.add_argument("--reset", action="store_true", help="delete the task store and archive")
    parser.add_argument("--demo", action="store_true", help="run a scripted end-to-end demonstration")
    parser.add_argument(
        "--report",
        action="store_true",
        help="generate every chart and the Markdown/CSV report",
    )
    parser.add_argument("--no-color", action="store_true", help="disable ANSI colour")
    parser.add_argument("--version", action="version", version=f"TaskPulse {config.VERSION}")
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdout()
    args = build_parser().parse_args(argv)
    ui.configure_colour(ui.colour_supported() and not args.no_color)
    setup_logging()
    logger.info("TaskPulse %s started with %s", config.VERSION, vars(args))

    try:
        manager = TaskManager()
    except TaskPulseError as exc:
        print(f"\n  {ui.paint('[x]', ui.RED)} Could not open the task store: {exc}")
        print("      Run 'python main.py --reset' to start with an empty store.")
        return 2

    if manager.recovery_note:
        print(f"  {ui.paint('[!]', ui.YELLOW)} {manager.recovery_note}")
    if manager.load_errors:
        print(
            f"  {ui.paint('[!]', ui.YELLOW)} Skipped {len(manager.load_errors)} invalid "
            f"stored record(s). See {_display(config.LOG_FILE)} for details."
        )

    try:
        if args.reset:
            manager.reset()
            print("  All task data has been reset.")
            if not (args.seed or args.demo or args.report):
                return 0

        if args.seed:
            if args.count < 1:
                print(f"  {ui.paint('[x]', ui.RED)} --count must be at least 1.")
                return 2
            created = manager.seed_demo(count=args.count)
            print(f"  Seeded {created} sample task(s) into {_display(config.TASKS_FILE)}")
            if not (args.demo or args.report):
                return 0

        if args.demo:
            return run_demo(manager)

        if args.report:
            _build_reports(manager, announce=True)
            return 0

        return interactive(manager)
    except KeyboardInterrupt:
        print("\n  Interrupted. Your data is stored safely.")
        return 130
    except EOFError:
        print("\n  Input closed. Goodbye.")
        return 0


def _configure_stdout() -> None:
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (OSError, ValueError):  # pragma: no cover - unusual terminal setups
        pass


def _display(path: str | Path) -> str:
    path = Path(path)
    try:
        return str(path.resolve().relative_to(config.PROJECT_ROOT))
    except (ValueError, OSError):
        return str(path)


# --------------------------------------------------------------------------- #
# menus
# --------------------------------------------------------------------------- #
def _print_main_menu(manager: TaskManager) -> None:
    summary = ProductivityAnalyzer(manager.tasks).summary()
    print("\n" + ui.banner())
    print(
        f"  Tasks: {summary['total_tasks']}   Completed: {summary['completed']}   "
        f"Overdue: {summary['overdue']}   Productivity score: "
        f"{summary['productivity_score']}/100"
    )
    print(ui.paint("  " + "-" * 72, ui.DIM))
    print("  [1] Task management    add, update, search, complete, delete")
    print("  [2] Analytics          summary, insights, breakdowns, trends")
    print("  [3] Charts & reports   PNG charts, Markdown report, metrics CSV")
    print("  [4] Data maintenance   seed, reset, backup, file locations")
    print("  [5] Help / about       field rules, scoring, quick guide")
    print("  [0] Exit")


def interactive(manager: TaskManager) -> int:
    while True:
        _print_main_menu(manager)
        choice = ui.ask_menu()
        if choice in {"0", "q", "quit", "exit"}:
            print("\n  Goodbye. Your tasks are saved.")
            return 0
        if choice == "1":
            task_menu(manager)
        elif choice == "2":
            analytics_menu(manager)
        elif choice == "3":
            charts_menu(manager)
        elif choice == "4":
            data_menu(manager)
        elif choice == "5":
            help_screen()
        elif choice == "":
            continue
        else:
            print(f"  {ui.paint('x', ui.RED)} Unknown option '{choice}'. Choose 0-5.")


def task_menu(manager: TaskManager) -> None:
    while True:
        print(ui.section("Task management"))
        print("  [1] Add a task")
        print("  [2] List / filter tasks")
        print("  [3] Search tasks")
        print("  [4] Update a task")
        print("  [5] Complete a task")
        print("  [6] Reopen a task")
        print("  [7] Delete a task")
        print("  [8] Import tasks from CSV")
        print("  [9] Export tasks to CSV")
        print("  [0] Back")
        choice = ui.ask_menu()
        if choice == "0":
            return
        actions = {
            "1": add_task_flow,
            "2": list_tasks_flow,
            "3": search_tasks_flow,
            "4": update_task_flow,
            "5": complete_task_flow,
            "6": reopen_task_flow,
            "7": delete_task_flow,
            "8": import_csv_flow,
            "9": export_csv_flow,
        }
        action = actions.get(choice)
        if action is None:
            print(f"  {ui.paint('x', ui.RED)} Unknown option '{choice}'. Choose 0-9.")
            continue
        try:
            action(manager)
        except ValidationError as exc:
            print(f"  {ui.paint('x', ui.RED)} {exc}")
        except TaskPulseError as exc:
            print(f"  {ui.paint('x', ui.RED)} {exc}")


def analytics_menu(manager: TaskManager) -> None:
    while True:
        print(ui.section("Analytics & insights"))
        print("  [1] Summary dashboard")
        print("  [2] Insight statements")
        print("  [3] Category & priority breakdown")
        print("  [4] Weekly trend")
        print("  [0] Back")
        choice = ui.ask_menu()
        if choice == "0":
            return
        analyzer = ProductivityAnalyzer(manager.tasks)
        if choice == "1":
            print_summary(analyzer)
        elif choice == "2":
            print_insights(analyzer)
        elif choice == "3":
            print_breakdowns(analyzer)
        elif choice == "4":
            print_weekly(analyzer)
        else:
            print(f"  {ui.paint('x', ui.RED)} Unknown option '{choice}'. Choose 0-4.")


def charts_menu(manager: TaskManager) -> None:
    while True:
        print(ui.section("Charts & reports"))
        print("  [1] Generate all charts (PNG)")
        print("  [2] Generate the full report (charts + Markdown + CSV)")
        print("  [3] Show output locations")
        print("  [0] Back")
        choice = ui.ask_menu()
        if choice == "0":
            return
        if choice == "1":
            analyzer = ProductivityAnalyzer(manager.tasks)
            charts = generate_all(analyzer)
            print(f"  Generated {len(charts)} chart(s):")
            for name, path in charts.items():
                print(f"    - {name:<24} {_display(path)}")
        elif choice == "2":
            _build_reports(manager, announce=True)
        elif choice == "3":
            print(f"  Charts  : {_display(config.CHARTS_DIR)}")
            print(f"  Reports : {_display(config.REPORTS_DIR)}")
        else:
            print(f"  {ui.paint('x', ui.RED)} Unknown option '{choice}'. Choose 0-3.")


def data_menu(manager: TaskManager) -> None:
    while True:
        print(ui.section("Data maintenance"))
        print("  [1] Seed sample dataset")
        print("  [2] Reset all data")
        print("  [3] Backup now")
        print("  [4] Show file locations")
        print("  [0] Back")
        choice = ui.ask_menu()
        if choice == "0":
            return
        if choice == "1":
            raw = ui.ask("Number of sample tasks", default="140")
            try:
                count = int(raw)
            except ValueError:
                print(f"  {ui.paint('x', ui.RED)} Please enter a whole number.")
                continue
            if manager.count and not ui.ask_yes_no(
                f"Replace the current {manager.count} task(s)?", default=False
            ):
                print("  Cancelled - existing data kept.")
                continue
            try:
                created = manager.seed_demo(count=count)
                print(f"  Seeded {created} sample task(s).")
            except TaskPulseError as exc:
                print(f"  {ui.paint('x', ui.RED)} {exc}")
        elif choice == "2":
            if not ui.ask_yes_no(
                "Delete ALL tasks (archive included)? This cannot be undone.",
                default=False,
            ):
                print("  Cancelled.")
                continue
            manager.reset()
            print("  All task data has been reset.")
        elif choice == "3":
            try:
                path = manager.backup_now()
                print(f"  Backup written to {_display(path)}")
            except TaskPulseError as exc:
                print(f"  {ui.paint('x', ui.RED)} {exc}")
        elif choice == "4":
            print(f"  Task store : {_display(config.TASKS_FILE)}")
            print(f"  Archive    : {_display(config.ARCHIVE_FILE)}")
            print(f"  Backup     : {_display(config.BACKUP_FILE)}")
            print(f"  Sample CSV : {_display(config.SAMPLE_CSV)}")
            print(f"  Charts     : {_display(config.CHARTS_DIR)}")
            print(f"  Reports    : {_display(config.REPORTS_DIR)}")
            print(f"  Log file   : {_display(config.LOG_FILE)}")
        else:
            print(f"  {ui.paint('x', ui.RED)} Unknown option '{choice}'. Choose 0-4.")


def help_screen() -> None:
    print(ui.section("Help & system design"))
    print(
        """
  Task fields
    task_id            auto-generated (T0001, T0002, ...)
    title              required, 3-80 characters
    description        optional, up to 300 characters
    category           Study, Work, Personal, Health, Finance, Other
    priority           High, Medium, Low
    status             Pending, In Progress, Completed, Cancelled
    created_at         set automatically (never in the future)
    due_date           required calendar date (YYYY-MM-DD)
    completed_at       set when a task is completed
    estimated_minutes  5-1440
    actual_minutes     0-1440, optional
    tags               up to 5 short lowercase tags

  Smart priority score (0-10)
    priority weight x2  +  overdue bonus 3  +  due-within-48h bonus 2
    + in-progress bonus 1
    Buckets: Critical >= 8, High 6-7, Medium 4-5, Low <= 3

  Productivity score (0-100)
    40% completion rate + 25% on-time rate + 15% estimate accuracy
    + 10% weekly consistency + 10% high-priority follow-through

  Storage
    data/tasks.json is the system of record (atomic writes + backup).
    CSV import/export is available from the task menu.

  Quick start
    python main.py --seed     create sample records
    python main.py --demo     scripted walkthrough
    python main.py --report   refresh charts and report
"""
    )


# --------------------------------------------------------------------------- #
# task flows
# --------------------------------------------------------------------------- #
def add_task_flow(manager: TaskManager) -> None:
    print(ui.section("Add a new task"))
    title = ui.ask_value("Title", validators.validate_title)
    description = ui.ask_value(
        "Description (optional)",
        validators.validate_description,
        allow_blank=True,
        blank_value="",
    )
    category = ui.ask_choice("Category", config.CATEGORIES)
    priority = ui.ask_choice("Priority", config.PRIORITIES)
    due_date = ui.ask_value(
        "Due date (YYYY-MM-DD)", lambda value: validators.validate_date(value, "due_date")
    )
    estimated = ui.ask_value(
        "Estimated minutes",
        lambda value: validators.validate_minutes(value, "estimated_minutes", required=True),
        default=config.DEFAULT_ESTIMATE_MINUTES,
    )
    tags = ui.ask_value(
        "Tags (comma separated, optional)",
        validators.validate_tags,
        allow_blank=True,
        blank_value=[],
    )
    task = manager.add_task(
        title=title,
        category=category,
        priority=priority,
        due_date=due_date,
        description=description,
        estimated_minutes=estimated,
        tags=tags,
    )
    print(f"\n  {ui.paint('[ok]', ui.GREEN)} Task {task.task_id} created.")
    ui.print_task(task)


def list_tasks_flow(manager: TaskManager) -> None:
    print(ui.section("List tasks"))
    status = ui.ask_choice("Filter by status", ("All",) + config.STATUSES, default="All")
    sort_key = _ask_sort()
    tasks = manager.list_tasks(status=status, sort=sort_key)
    ui.print_tasks(tasks)
    if tasks:
        print(f"\n  {ui.paint('Today\'s focus (top 5 by smart score):', ui.BOLD)}")
        for task in manager.today_focus():
            print(f"    {task.task_id}  {task.smart_bucket:<8}  {task.title}")


def search_tasks_flow(manager: TaskManager) -> None:
    print(ui.section("Search tasks"))
    keyword = ui.ask("Keyword (title, tag, task ID or description)")
    tasks = manager.search_tasks(keyword)
    ui.print_tasks(tasks, empty_message=f"No tasks matched '{keyword}'.")


def update_task_flow(manager: TaskManager) -> None:
    print(ui.section("Update a task"))
    task_id = ui.ask("Task ID to update")
    if not task_id:
        print("  No task ID given.")
        return
    task = manager.get_task(task_id)
    ui.print_task(task)
    print("  Press Enter to keep the current value.\n")

    changes: dict[str, object] = {}
    title = ui.ask_update_value("Title", task.title, validators.validate_title)
    if title is not None:
        changes["title"] = title

    description = ui.read_input(
        f"  Description [{task.description or '-'}] (Enter keeps, '-' clears): "
    ).strip()
    if description == "-":
        changes["description"] = ""
    elif description:
        changes["description"] = description

    category = ui.ask_choice_optional("Category", config.CATEGORIES, task.category)
    if category:
        changes["category"] = category
    priority = ui.ask_choice_optional("Priority", config.PRIORITIES, task.priority)
    if priority:
        changes["priority"] = priority
    due_date = ui.ask_update_value(
        "Due date (YYYY-MM-DD)",
        task.due_date.isoformat(),
        lambda value: validators.validate_date(value, "due_date"),
    )
    if due_date:
        changes["due_date"] = due_date
    estimate = ui.ask_update_value(
        "Estimated minutes",
        task.estimated_minutes,
        lambda value: validators.validate_minutes(value, "estimated_minutes", required=True),
    )
    if estimate is not None:
        changes["estimated_minutes"] = estimate
    tags = ui.ask_update_value(
        "Tags (comma separated)",
        ", ".join(task.tags) if task.tags else "-",
        validators.validate_tags,
        formatter=lambda value: str(value),
    )
    if tags is not None:
        changes["tags"] = tags
    status = ui.ask_choice_optional("Status", config.STATUSES, task.status)
    if status:
        changes["status"] = status

    if not changes:
        print("  No changes were made.")
        return
    updated = manager.update_task(task.task_id, **changes)
    print(f"\n  {ui.paint('[ok]', ui.GREEN)} Task {updated.task_id} updated.")
    ui.print_task(updated)


def complete_task_flow(manager: TaskManager) -> None:
    print(ui.section("Complete a task"))
    task_id = ui.ask("Task ID to complete")
    if not task_id:
        print("  No task ID given.")
        return
    task = manager.get_task(task_id)
    if task.status == "Completed":
        print(f"  {task.task_id} is already completed.")
        return
    actual = ui.ask_value(
        "Actual minutes spent (optional)",
        lambda value: validators.validate_minutes(value, "actual_minutes", minimum=0),
        allow_blank=True,
    )
    updated = manager.complete_task(task.task_id, actual)
    print(f"\n  {ui.paint('[ok]', ui.GREEN)} Task {updated.task_id} marked completed.")
    ui.print_task(updated)


def reopen_task_flow(manager: TaskManager) -> None:
    print(ui.section("Reopen a task"))
    task_id = ui.ask("Task ID to reopen")
    if not task_id:
        print("  No task ID given.")
        return
    updated = manager.reopen_task(task_id)
    print(f"\n  {ui.paint('[ok]', ui.GREEN)} Task {updated.task_id} reopened as Pending.")


def delete_task_flow(manager: TaskManager) -> None:
    print(ui.section("Delete a task"))
    task_id = ui.ask("Task ID to delete")
    if not task_id:
        print("  No task ID given.")
        return
    task = manager.get_task(task_id)
    ui.print_task(task)
    if not ui.ask_yes_no("Delete this task? It is moved to the archive.", default=False):
        print("  Cancelled.")
        return
    manager.delete_task(task.task_id)
    print(f"  {ui.paint('[ok]', ui.GREEN)} Task {task.task_id} deleted and archived.")


def import_csv_flow(manager: TaskManager) -> None:
    print(ui.section("Import tasks from CSV"))
    path = ui.ask("CSV file path", default=_display(config.SAMPLE_CSV))
    added, errors = manager.import_csv(path)
    print(f"  Imported {len(added)} task(s).")
    if errors:
        print(f"  {ui.paint('[!]', ui.YELLOW)} {len(errors)} row(s) were rejected:")
        for line_number, message in errors[:5]:
            print(f"    line {line_number}: {message}")
        if len(errors) > 5:
            print(f"    ... {len(errors) - 5} more (see the log file)")
    if added:
        ui.print_tasks(added[-10:])


def export_csv_flow(manager: TaskManager) -> None:
    print(ui.section("Export tasks to CSV"))
    default_path = config.DATA_DIR / "tasks_export.csv"
    path = ui.ask("Destination CSV path", default=_display(default_path))
    written = manager.export_csv(path)
    print(f"  {ui.paint('[ok]', ui.GREEN)} Exported {manager.count} task(s) to {_display(written)}")


def _ask_sort() -> str:
    options = list(config.SORT_OPTIONS.items())
    print("  Sort by:")
    for index, (key, label) in enumerate(options, 1):
        print(f"    [{index}] {label}")
    raw = ui.read_input("  > ").strip()
    if raw.isdigit() and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1][0]
    return "smart"


# --------------------------------------------------------------------------- #
# analytics screens
# --------------------------------------------------------------------------- #
def print_summary(analyzer: ProductivityAnalyzer) -> None:
    summary = analyzer.summary()
    print(ui.section("Productivity summary"))
    rows = [
        ("Total tasks", summary["total_tasks"]),
        ("Completed", summary["completed"]),
        ("Pending", summary["pending"]),
        ("In progress", summary["in_progress"]),
        ("Cancelled", summary["cancelled"]),
        ("Active", summary["active"]),
        ("Overdue", f"{summary['overdue']} ({summary['overdue_high']} high priority)"),
        ("Completion rate", f"{summary['completion_rate']}%"),
        ("On-time rate", f"{summary['on_time_rate']}%"),
        ("Average completion", f"{summary['avg_completion_days']} days"),
        ("Estimate accuracy", f"{summary['estimate_accuracy']}%"),
        ("Avg estimated / actual", f"{summary['avg_estimated_minutes']} / {summary['avg_actual_minutes']} min"),
        ("Productivity score", f"{summary['productivity_score']}/100"),
        ("Current streak", f"{summary['current_streak_days']} day(s)"),
        ("Top category", summary["top_category"]),
        ("Busiest window", f"{summary['busiest_weekday']} {summary['busiest_hour']}"),
        ("Active / tracked weeks", f"{summary['active_weeks']} / {summary['tracked_weeks']}"),
    ]
    print(ui.render_table(("Metric", "Value"), rows, aligns=("left", "right")))

    focus = analyzer.top_priority_frame(5)
    print(f"\n  {ui.paint('Active tasks needing attention:', ui.BOLD)}")
    if focus.empty:
        print("    Nothing active - the queue is clear.")
    else:
        print(
            ui.render_table(
                ("ID", "Title", "Category", "Priority", "Due", "Status"),
                [
                    (
                        row["task_id"],
                        ui.truncate(row["title"], 34),
                        row["category"],
                        row["priority"],
                        row["due_date"].strftime("%Y-%m-%d"),
                        row["status"],
                    )
                    for _, row in focus.iterrows()
                ],
            )
        )


def print_insights(analyzer: ProductivityAnalyzer) -> None:
    print(ui.section("Insights"))
    for index, note in enumerate(analyzer.insights(), start=1):
        print(f"  {index}. {note}")
    print()


def print_breakdowns(analyzer: ProductivityAnalyzer) -> None:
    print(ui.section("Category breakdown"))
    by_category = analyzer.category_breakdown()
    if by_category.empty:
        print("  No data yet.")
    else:
        print(
            ui.render_table(
                ("Category", "Total", "Completed", "Active", "Overdue", "Rate"),
                [
                    (
                        name,
                        int(row["total"]),
                        int(row["completed"]),
                        int(row["active"]),
                        int(row["overdue"]),
                        f"{row['completion_rate']}%",
                    )
                    for name, row in by_category.iterrows()
                ],
                aligns=("left", "right", "right", "right", "right", "right"),
            )
        )

    print(ui.section("Priority breakdown"))
    by_priority = analyzer.priority_breakdown()
    if by_priority.empty:
        print("  No data yet.")
    else:
        print(
            ui.render_table(
                ("Priority", "Total", "Completed", "Active", "Overdue", "Rate"),
                [
                    (
                        name,
                        int(row["total"]),
                        int(row["completed"]),
                        int(row["active"]),
                        int(row["overdue"]),
                        f"{row['completion_rate']}%",
                    )
                    for name, row in by_priority.iterrows()
                ],
                aligns=("left", "right", "right", "right", "right", "right"),
            )
        )


def print_weekly(analyzer: ProductivityAnalyzer) -> None:
    print(ui.section("Weekly trend (last 12 weeks)"))
    weekly = analyzer.weekly_activity()
    if weekly.empty:
        print("  No weekly data yet.")
        return
    print(
        ui.render_table(
            ("Week starting", "Created", "Completed", "Net"),
            [
                (
                    row["week"].strftime("%Y-%m-%d"),
                    int(row["created"]),
                    int(row["completed"]),
                    int(row["completed"]) - int(row["created"]),
                )
                for _, row in weekly.tail(12).iterrows()
            ],
            aligns=("left", "right", "right", "right"),
        )
    )


# --------------------------------------------------------------------------- #
# reports and demo
# --------------------------------------------------------------------------- #
def _build_reports(manager: TaskManager, *, announce: bool) -> dict[str, Path]:
    analyzer = ProductivityAnalyzer(manager.tasks)
    charts = generate_all(analyzer)
    reports = generate_reports(analyzer, charts)
    if announce:
        summary = analyzer.summary()
        print(ui.section("Report generated"))
        print(
            f"  {summary['total_tasks']} tasks analysed, "
            f"{summary['completed']} completed, score {summary['productivity_score']}/100"
        )
        for name, path in charts.items():
            print(f"    chart   {name:<24} {_display(path)}")
        for name, path in reports.items():
            print(f"    report  {name:<24} {_display(path)}")
    return {"charts": charts, **reports}


def run_demo(manager: TaskManager) -> int:
    print(ui.banner())
    print("\n  DEMO MODE - scripted walkthrough of all five capstone phases")
    print("  " + "-" * 70)

    print(ui.section("Phase 1 - design and planning"))
    print(
        f"  Application : {config.APP_NAME} {config.VERSION}\n"
        f"  Categories  : {', '.join(config.CATEGORIES)}\n"
        f"  Priorities  : {', '.join(config.PRIORITIES)}   Statuses: {', '.join(config.STATUSES)}\n"
        "  Storage     : JSON system of record (atomic write + backup), CSV import/export\n"
        "  Priority    : weight x2 + overdue 3 + due-soon 2 + in-progress 1 -> 0-10 score"
    )

    if manager.count < 20:
        created = manager.seed_demo(count=140)
        print(f"  Seeded {created} sample tasks for the demonstration.")
    else:
        print(f"  Using the {manager.count} task(s) already in the store.")

    print(ui.section("Phase 2 - task management"))
    demo_title = "Demo: submit the capstone project"
    for existing in list(manager.tasks):
        if existing.title == demo_title:
            manager.delete_task(existing.task_id, hard=True)
    task = manager.add_task(
        title=demo_title,
        category="Study",
        priority="High",
        due_date=date.today() + timedelta(days=3),
        description="Run the demo, export evidence and submit the repository.",
        estimated_minutes=90,
        tags=["capstone", "demo"],
    )
    print(f"  Added {task.task_id} with smart bucket '{task.smart_bucket}'.")
    ui.print_task(task)

    print("  Updating the task (estimate 90 -> 120 minutes, due date +5 days)...")
    task = manager.update_task(
        task.task_id,
        estimated_minutes=120,
        due_date=date.today() + timedelta(days=5),
    )
    print(f"  Updated {task.task_id}: estimate {task.estimated_minutes} min, due {task.due_date}.")

    print("  Completing the task with 95 actual minutes...")
    task = manager.complete_task(task.task_id, actual_minutes=95)
    print(f"  {task.task_id} is now {task.status} with {task.actual_minutes} actual minutes.")

    print("\n  Searching for 'capstone':")
    matches = manager.search_tasks("capstone")
    ui.print_tasks(matches)

    print("\n  Today's focus (active tasks ranked by smart score):")
    focus = manager.today_focus()
    ui.print_tasks(focus, empty_message="Nothing active - the queue is clear.")

    print(ui.section("Phase 3 - productivity analysis"))
    analyzer = ProductivityAnalyzer(manager.tasks)
    print_summary(analyzer)
    print_insights(analyzer)

    print(ui.section("Phase 4 - testing and exception handling"))
    invalid_cases = [
        (
            "blank title",
            lambda: manager.add_task("", "Study", "High", date.today()),
        ),
        (
            "2-character title",
            lambda: manager.add_task("ab", "Study", "High", date.today()),
        ),
        (
            "unknown category",
            lambda: manager.add_task("Cooking practice", "Cooking", "High", date.today()),
        ),
        (
            "impossible date",
            lambda: manager.add_task("Bad date task", "Study", "High", "2026-02-30"),
        ),
        (
            "estimate out of range",
            lambda: manager.add_task(
                "Long task", "Study", "High", date.today(), estimated_minutes=5000
            ),
        ),
        (
            "unknown task ID",
            lambda: manager.get_task("T9999"),
        ),
    ]
    for label, attempt in invalid_cases:
        try:
            attempt()
        except TaskPulseError as exc:
            print(f"  {ui.paint('REJECTED', ui.RED):<18} {label:<26} -> {exc}")
        else:  # pragma: no cover - defensive
            print(f"  UNEXPECTED PASS     {label}")

    print("\n  Task count unchanged after the rejected attempts: "
          f"{manager.count} task(s).")

    print(ui.section("Phase 5 - reports and evidence"))
    _build_reports(manager, announce=True)
    print(ui.section("Demo complete"))
    print(
        "  The system added, updated, completed, searched and analysed tasks,\n"
        "  rejected invalid input, and regenerated every chart and report.\n"
        "  Run 'python main.py' for the interactive menu."
    )
    return 0
