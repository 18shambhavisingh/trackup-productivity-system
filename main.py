#!/usr/bin/env python3
"""Track Up - Productivity Management System.

Run from the project folder:

    python main.py
    python main.py --data my_tasks.json
"""

import argparse
from datetime import date
from pathlib import Path

import reports
import storage
import tasks

MENU = """
========================================
              TRACK UP
   PRODUCTIVITY MANAGEMENT SYSTEM
========================================
1. Add New Task
2. View All Tasks
3. Update Task
4. Delete Task
5. Search Task
6. View Productivity Report
7. Generate Charts
8. Exit
========================================"""


class ExitApp(Exception):
    """Used internally when the user closes the input or presses Ctrl+C."""


def ask(prompt):
    """Read one line of input and remove extra spaces."""
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt) as error:
        raise ExitApp from error


def ask_valid(prompt, cleaner):
    """Keep asking until the cleaner accepts the answer."""
    while True:
        try:
            return cleaner(ask(prompt))
        except tasks.TaskError as error:
            print(f"  Error: {error}")


def choose(label, options):
    """Show a numbered list and return the selected option."""
    print(f"\n{label} options:")
    for index, option in enumerate(options, 1):
        print(f"  {index}. {option}")
    while True:
        value = ask(f"Choose {label.lower()} (1-{len(options)}): ")
        if value.isdigit() and 1 <= int(value) <= len(options):
            return options[int(value) - 1]
        print(f"  Error: please enter a number from 1 to {len(options)}.")


def display(rows):
    """Print tasks in a simple table."""
    if not rows:
        print("\nNo tasks found.")
        return

    today = date.today()
    print()
    print(
        f"{'ID':<5} {'Title':<34} {'Category':<10} {'Priority':<8} "
        f"{'Due Date':<12} Status"
    )
    print("-" * 95)
    for task in tasks.ordered(rows):
        title = task["title"]
        if len(title) > 32:
            title = title[:29] + "..."
        status = task["status"]
        if tasks.overdue(task, today):
            status += " (overdue)"
        print(
            f"{task['task_id']:<5} {title:<34} {task['category']:<10} "
            f"{task['priority']:<8} {task['due_date']:<12} {status}"
        )
    print(f"\nTotal: {len(rows)} task(s)")


def add_task(rows, data_path):
    """Ask for the details of a new task and save it."""
    print("\n--- Add New Task ---")
    title = ask_valid("Title: ", tasks.clean_title)
    description = ask("Description (optional): ")
    category = choose("Category", tasks.CATEGORIES)
    priority = choose("Priority", tasks.PRIORITIES)
    due_date = ask_valid("Due date (YYYY-MM-DD): ", tasks.clean_date)
    status = choose("Status", tasks.STATUSES)

    task = tasks.create(
        rows, title, description, category, priority, due_date, status
    )
    storage.save(rows, data_path)
    print(f"\n[OK] Task {task['task_id']} added successfully.")


def update_task(rows, data_path):
    """Change one field of an existing task."""
    task_id = ask("Enter the task ID to update (for example T001): ")
    task = tasks.find(rows, task_id)

    print("\nCurrent task:")
    print(f"  ID          : {task['task_id']}")
    print(f"  Title       : {task['title']}")
    print(f"  Description : {task['description'] or '-'}")
    print(f"  Category    : {task['category']}")
    print(f"  Priority    : {task['priority']}")
    print(f"  Due date    : {task['due_date']}")
    print(f"  Status      : {task['status']}")

    print("\nWhat do you want to update?")
    print("1. Title")
    print("2. Description")
    print("3. Category")
    print("4. Priority")
    print("5. Due date")
    print("6. Status")
    print("0. Cancel")
    choice = ask("Enter your choice: ")

    if choice in ("0", ""):
        print("\nUpdate cancelled.")
        return

    if choice == "1":
        tasks.edit(task, title=ask_valid("New title: ", tasks.clean_title))
    elif choice == "2":
        tasks.edit(task, description=ask("New description: "))
    elif choice == "3":
        tasks.edit(task, category=choose("Category", tasks.CATEGORIES))
    elif choice == "4":
        tasks.edit(task, priority=choose("Priority", tasks.PRIORITIES))
    elif choice == "5":
        due_date = ask_valid("New due date (YYYY-MM-DD): ", tasks.clean_date)
        tasks.edit(task, due_date=due_date)
    elif choice == "6":
        tasks.edit(task, status=choose("Status", tasks.STATUSES))
    else:
        print("\nInvalid choice. Update cancelled.")
        return

    storage.save(rows, data_path)
    print(f"\n[OK] Task {task['task_id']} updated successfully.")


def delete_task(rows, data_path):
    """Delete a task after asking for confirmation."""
    task_id = ask("Enter the task ID to delete: ")
    task = tasks.find(rows, task_id)

    print(f"\n{task['task_id']}: {task['title']}")
    if ask("Delete this task? (y/n): ").lower() in ("y", "yes"):
        tasks.remove(rows, task_id)
        storage.save(rows, data_path)
        print("\n[OK] Task deleted successfully.")
    else:
        print("\nDelete cancelled.")


def search_task(rows):
    """Search all text fields and display the matching tasks."""
    keyword = ask("Enter a word to search for: ")
    print(f"\nSearch results for '{keyword}':")
    display(tasks.search(rows, keyword))


def show_report(rows):
    """Display the productivity report in the console."""
    print()
    print(reports.report_text(rows))


def make_charts(rows, chart_dir):
    """Create the four charts and a Markdown report."""
    print("\nGenerating charts, please wait...")
    paths = reports.draw_charts(rows, chart_dir)
    report_path = reports.write_report(rows, chart_paths=paths)

    print("\nCharts saved:")
    for path in paths.values():
        print(f"  {path}")
    print(f"\nReport saved: {report_path}")


def run(data_path, chart_dir):
    """Run the menu until the user chooses Exit."""
    try:
        rows = storage.load(data_path)
    except storage.StorageError as error:
        print(f"Error: {error}")
        return 1

    while True:
        try:
            print(MENU)
            choice = ask("Enter your choice: ")

            if choice == "1":
                add_task(rows, data_path)
            elif choice == "2":
                print("\n--- All Tasks ---")
                display(rows)
            elif choice == "3":
                update_task(rows, data_path)
            elif choice == "4":
                delete_task(rows, data_path)
            elif choice == "5":
                search_task(rows)
            elif choice == "6":
                show_report(rows)
            elif choice == "7":
                make_charts(rows, chart_dir)
            elif choice == "8":
                print("\nThank you for using Track Up. Goodbye!")
                return 0
            else:
                print("\nInvalid choice. Please enter a number from 1 to 8.")
        except ExitApp:
            print("\nThank you for using Track Up. Goodbye!")
            return 0
        except (tasks.TaskError, storage.StorageError) as error:
            print(f"\nError: {error}")


def main():
    """Read the command line options and start the program."""
    parser = argparse.ArgumentParser(
        description="Track Up - Productivity Management System"
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=storage.DEFAULT_PATH,
        help="task file to use (default: data/tasks.json)",
    )
    parser.add_argument(
        "--charts",
        type=Path,
        default=reports.DEFAULT_CHARTS,
        help="folder for the chart images",
    )
    args = parser.parse_args()
    return run(args.data, args.charts)


if __name__ == "__main__":
    raise SystemExit(main())
