"""The menu-driven interface for Track Up."""

from datetime import date

from . import charts, config, reports
from .manager import (
    TaskNotFoundError,
    ValidationError,
    add_task,
    delete_task,
    find_task,
    is_overdue,
    parse_date,
    search_tasks,
    sort_tasks,
    update_task,
    validate_title,
)
from .storage import StorageError, load_tasks, save_tasks


class _Exit(Exception):
    """Used internally when the user closes the input or presses Ctrl+C."""


def ask(prompt):
    """Read one line of input and remove extra spaces."""
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt) as error:
        raise _Exit from error


def ask_until_valid(prompt, validator):
    """Keep asking until *validator* accepts the answer."""
    while True:
        try:
            return validator(ask(prompt))
        except ValidationError as error:
            print(f"  Error: {error}")


def choose_from(label, options):
    """Show a numbered list and return the selected option."""
    print(f"\n{label} options:")
    for index, option in enumerate(options, 1):
        print(f"  {index}. {option}")
    while True:
        choice = ask(f"Choose {label.lower()} (1-{len(options)}): ")
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print(f"  Error: please enter a number from 1 to {len(options)}.")


def show_menu():
    print()
    print("=" * 40)
    print("              TRACK UP")
    print("   PRODUCTIVITY MANAGEMENT SYSTEM")
    print("=" * 40)
    print("1. Add New Task")
    print("2. View All Tasks")
    print("3. Update Task")
    print("4. Delete Task")
    print("5. Search Task")
    print("6. View Productivity Report")
    print("7. Generate Charts")
    print("8. Exit")
    print("=" * 40)


def print_task_table(tasks):
    """Print tasks in a simple table."""
    if not tasks:
        print("\nNo tasks found.")
        return

    today = date.today()
    print()
    print(
        f"{'ID':<5} {'Title':<34} {'Category':<10} {'Priority':<8} "
        f"{'Due Date':<12} Status"
    )
    print("-" * 95)
    for task in sort_tasks(tasks):
        title = task["title"]
        if len(title) > 32:
            title = title[:29] + "..."
        status = task["status"]
        if is_overdue(task, today):
            status += " (overdue)"
        print(
            f"{task['task_id']:<5} {title:<34} {task['category']:<10} "
            f"{task['priority']:<8} {task['due_date']:<12} {status}"
        )
    print(f"\nTotal: {len(tasks)} task(s)")


def add_new_task(tasks):
    """Ask for the task details and save the new task."""
    print("\n--- Add New Task ---")
    title = ask_until_valid("Title: ", validate_title)
    description = ask("Description (optional): ")
    category = choose_from("Category", config.CATEGORIES)
    priority = choose_from("Priority", config.PRIORITIES)
    due_date = ask_until_valid("Due date (YYYY-MM-DD): ", parse_date)
    status = choose_from("Status", config.STATUSES)

    task = add_task(tasks, title, description, category, priority, due_date, status)
    save_tasks(tasks)
    print(f"\n[OK] Task {task['task_id']} added successfully.")


def update_existing_task(tasks):
    """Let the user change one field of an existing task."""
    task_id = ask("Enter the task ID to update (for example T001): ")
    task = find_task(tasks, task_id)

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

    if choice == "1":
        value = ask_until_valid("New title: ", validate_title)
        update_task(tasks, task_id, title=value)
    elif choice == "2":
        value = ask("New description: ")
        update_task(tasks, task_id, description=value)
    elif choice == "3":
        value = choose_from("Category", config.CATEGORIES)
        update_task(tasks, task_id, category=value)
    elif choice == "4":
        value = choose_from("Priority", config.PRIORITIES)
        update_task(tasks, task_id, priority=value)
    elif choice == "5":
        value = ask_until_valid("New due date (YYYY-MM-DD): ", parse_date)
        update_task(tasks, task_id, due_date=value)
    elif choice == "6":
        value = choose_from("Status", config.STATUSES)
        update_task(tasks, task_id, status=value)
    elif choice in ("0", ""):
        print("\nUpdate cancelled.")
        return
    else:
        print("\nInvalid choice. Update cancelled.")
        return

    save_tasks(tasks)
    print(f"\n[OK] Task {task_id} updated successfully.")


def delete_existing_task(tasks):
    """Delete a task after asking for confirmation."""
    task_id = ask("Enter the task ID to delete: ")
    task = find_task(tasks, task_id)

    print(f"\n{task['task_id']}: {task['title']}")
    answer = ask("Delete this task? (y/n): ").lower()
    if answer in ("y", "yes"):
        delete_task(tasks, task_id)
        save_tasks(tasks)
        print("\n[OK] Task deleted successfully.")
    else:
        print("\nDelete cancelled.")


def search_for_tasks(tasks):
    """Search all text fields and display the matching tasks."""
    keyword = ask("Enter a word to search for: ")
    results = search_tasks(tasks, keyword)
    print(f"\nSearch results for '{keyword}':")
    print_task_table(results)


def show_report(tasks):
    """Display the productivity report in the console."""
    print()
    print(reports.format_report(tasks))


def generate_charts(tasks):
    """Create the four charts and a Markdown report."""
    print("\nGenerating charts, please wait...")
    chart_paths = charts.generate_all_charts(tasks)
    report_path = reports.write_markdown_report(tasks, chart_paths=chart_paths)

    print("\nCharts saved:")
    for path in chart_paths.values():
        print(f"  {path}")
    print(f"\nReport saved: {report_path}")


def run():
    """Run the menu until the user chooses Exit."""
    tasks = load_tasks()
    while True:
        try:
            show_menu()
            choice = ask("Enter your choice: ")

            if choice == "1":
                add_new_task(tasks)
            elif choice == "2":
                print("\n--- All Tasks ---")
                print_task_table(tasks)
            elif choice == "3":
                update_existing_task(tasks)
            elif choice == "4":
                delete_existing_task(tasks)
            elif choice == "5":
                search_for_tasks(tasks)
            elif choice == "6":
                show_report(tasks)
            elif choice == "7":
                generate_charts(tasks)
            elif choice == "8":
                print("\nThank you for using Track Up. Goodbye!")
                return 0
            else:
                print("\nInvalid choice. Please enter a number from 1 to 8.")
        except _Exit:
            print("\nThank you for using Track Up. Goodbye!")
            return 0
        except (ValidationError, TaskNotFoundError, StorageError) as error:
            print(f"\nError: {error}")


def main():
    """Start the application and show a friendly message if the file is bad."""
    try:
        return run()
    except StorageError as error:
        print(f"\nError: {error}")
        return 1
