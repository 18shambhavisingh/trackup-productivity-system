"""Build the illustrated PDF report from the real project output.

Run from the project root after generating the sample data and charts:

    python scripts/generate_pdf_report.py
"""

import sys
from pathlib import Path

from PIL import Image as PillowImage

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from trackup.analytics import summarize  # noqa: E402
from trackup.storage import load_tasks  # noqa: E402

OUTPUT_PDF = PROJECT_ROOT / "docs" / "TrackUp_Capstone_Report.pdf"
CHARTS = PROJECT_ROOT / "output" / "charts"
SCREENSHOTS = PROJECT_ROOT / "docs" / "screenshots"
REPOSITORY = "https://github.com/18shambhavisingh/trackup-productivity-system"

styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="CoverTitle",
        fontName="Helvetica-Bold",
        fontSize=38,
        leading=44,
        alignment=TA_CENTER,
        spaceAfter=14,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverSubtitle",
        fontName="Helvetica",
        fontSize=16,
        leading=22,
        alignment=TA_CENTER,
        spaceAfter=8,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="CoverName",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=24,
        alignment=TA_CENTER,
        spaceBefore=6,
        spaceAfter=6,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="Section",
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=22,
        spaceBefore=6,
        spaceAfter=10,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="Subsection",
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        spaceBefore=10,
        spaceAfter=5,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyText2",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        alignment=TA_LEFT,
        spaceAfter=7,
        textColor=colors.black,
    )
)
styles.add(
    ParagraphStyle(
        name="Bullet2",
        parent=styles["BodyText2"],
        leftIndent=16,
        bulletIndent=4,
        spaceAfter=3,
    )
)
styles.add(
    ParagraphStyle(
        name="CodeBlock",
        fontName="Courier",
        fontSize=8.3,
        leading=11,
        backColor=colors.HexColor("#f2f2f2"),
        borderColor=colors.HexColor("#cccccc"),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=9,
    )
)
styles.add(
    ParagraphStyle(
        name="Caption",
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        spaceBefore=4,
        spaceAfter=10,
        textColor=colors.HexColor("#333333"),
    )
)


def paragraph(text, style="BodyText2"):
    return Paragraph(text, styles[style])


def bullet(text):
    return Paragraph(text, styles["Bullet2"], bulletText="\u2022")


def table(data, widths=None):
    flowable = Table(data, colWidths=widths, hAlign="LEFT")
    flowable.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.2),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#8c8c8c")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return flowable


def picture(path, width, max_height=20 * cm):
    path = Path(path)
    if not path.exists():
        return paragraph(f"[missing image: {path.name}]", "Caption")

    with PillowImage.open(path) as image:
        original_width, original_height = image.size
    height = width * original_height / original_width
    if height > max_height:
        height = max_height
        width = height * original_width / original_height
    return Image(str(path), width=width, height=height)


def chart_row(left_name, right_name, caption_text):
    left = picture(CHARTS / left_name, 8.0 * cm, max_height=7.4 * cm)
    right = picture(CHARTS / right_name, 8.0 * cm, max_height=7.4 * cm)
    row = Table([[left, right]], colWidths=[8.3 * cm, 8.3 * cm], hAlign="CENTER")
    row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return [row, paragraph(caption_text, "Caption")]


def page_footer(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#999999"))
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.55 * cm, A4[0] - 2 * cm, 1.55 * cm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(2 * cm, 1.15 * cm, "Track Up - Productivity Management System")
    canvas.drawRightString(A4[0] - 2 * cm, 1.15 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    tasks = load_tasks()
    summary = summarize(tasks)

    story = []

    # ---------------------------------------------------------------- cover
    story.append(Spacer(1, 5.2 * cm))
    story.append(paragraph("TRACK UP", "CoverTitle"))
    story.append(paragraph("Productivity Management System Using Python", "CoverSubtitle"))
    story.append(Spacer(1, 0.8 * cm))
    story.append(paragraph("Capstone Project Report", "CoverSubtitle"))
    story.append(Spacer(1, 4.2 * cm))
    story.append(paragraph("Submitted by", "BodyText2"))
    story.append(paragraph("Shambhavi Singh", "CoverName"))
    story.append(paragraph("BCA - 1st Year, 1st Semester", "CoverSubtitle"))
    story.append(paragraph("December 2026", "CoverSubtitle"))
    story.append(Spacer(1, 2.6 * cm))
    story.append(paragraph(REPOSITORY, "Caption"))
    story.append(PageBreak())

    # --------------------------------------------------------- introduction
    story.append(paragraph("1. Introduction", "Section"))
    story.append(
        paragraph(
            "Track Up is a menu-driven Python application that helps a student "
            "manage daily tasks and understand how productive they are. The user "
            "can add tasks with a category, priority and due date, update or delete "
            "them, search for a task, view a productivity report and generate charts. "
            "All task records are saved in a JSON file, so the data is still available "
            "when the program is opened again."
        )
    )
    story.append(paragraph("Objectives", "Subsection"))
    for item in [
        "Store task details such as title, description, category, priority, due date and status.",
        "Provide simple add, view, update, delete and search operations.",
        "Save the task list in a JSON file using file handling.",
        "Use pandas to calculate totals, completion percentage and category/priority counts.",
        "Use matplotlib to draw the four charts required by the project brief.",
        "Handle invalid dates, invalid menu choices, missing files and damaged records.",
    ]:
        story.append(bullet(item))
    story.append(Spacer(1, 0.3 * cm))
    story.append(
        paragraph(
            "The project uses only beginner-level Python concepts: variables, lists, "
            "dictionaries, conditions, loops, functions, file handling and exception "
            "handling, together with pandas and matplotlib."
        )
    )

    # ------------------------------------------------------------- phase 1
    story.append(PageBreak())
    story.append(paragraph("2. Phase 1 - Planning", "Section"))
    story.append(
        paragraph(
            "Each task is stored as a dictionary with the following fields. The "
            "category, priority and status fields can only contain the values listed "
            "in the brief, which keeps the data clean and makes the charts meaningful."
        )
    )
    story.append(
        table(
            [
                ["Field", "Meaning", "Allowed values"],
                ["task_id", "Unique ID created automatically", "T001, T002, ..."],
                ["title", "Short name of the task", "3 to 80 characters"],
                ["description", "Extra details", "Any text (optional)"],
                ["category", "Type of work", "Academic, Personal, Project, Health, Other"],
                ["priority", "How important the task is", "High, Medium, Low"],
                ["due_date", "Date by which it should be finished", "YYYY-MM-DD"],
                ["status", "Current state", "Pending, In Progress, Completed"],
                ["created_at", "Date and time the task was added", "Set automatically"],
                ["completed_at", "Date and time the task was completed", "Set automatically"],
            ],
            widths=[3.0 * cm, 6.2 * cm, 7.4 * cm],
        )
    )
    story.append(Spacer(1, 0.5 * cm))
    story.append(paragraph("Menu design", "Subsection"))
    story.append(
        Preformatted(
            "====================================\n"
            "              TRACK UP\n"
            "   PRODUCTIVITY MANAGEMENT SYSTEM\n"
            "====================================\n"
            "1. Add New Task\n"
            "2. View All Tasks\n"
            "3. Update Task\n"
            "4. Delete Task\n"
            "5. Search Task\n"
            "6. View Productivity Report\n"
            "7. Generate Charts\n"
            "8. Exit\n"
            "====================================",
            styles["CodeBlock"],
        )
    )

    # ------------------------------------------------------------- phase 2
    story.append(PageBreak())
    story.append(paragraph("3. Phase 2 - Implementation", "Section"))
    story.append(paragraph("Project structure", "Subsection"))
    story.append(
        Preformatted(
            "trackup-productivity-system/\n"
            "|-- main.py                 starts the program\n"
            "|-- trackup/\n"
            "|   |-- config.py           categories, priorities and file paths\n"
            "|   |-- storage.py          reads and writes tasks.json\n"
            "|   |-- manager.py          add, update, delete, search and validation\n"
            "|   |-- analytics.py        pandas calculations\n"
            "|   |-- charts.py           four matplotlib charts\n"
            "|   |-- reports.py          text report and console screenshots\n"
            "|   `-- app.py              the menu and user input\n"
            "|-- data/tasks.json         saved task records\n"
            "|-- output/charts/          generated chart images\n"
            "|-- output/reports/         generated report\n"
            "|-- docs/                   report, test plan and screenshots\n"
            "`-- tests/                  46 automated tests",
            styles["CodeBlock"],
        )
    )
    story.append(paragraph("Saving the tasks", "Subsection"))
    story.append(
        paragraph(
            "The complete list of tasks is saved as a JSON array. JSON was chosen "
            "because it is easy to read and Python can convert it directly to lists "
            "and dictionaries. The file is written after every add, update or delete."
        )
    )
    story.append(
        Preformatted(
            '[\n'
            '  {\n'
            '    "task_id": "T001",\n'
            '    "title": "Complete Python assignment",\n'
            '    "description": "Loops and functions worksheet",\n'
            '    "category": "Academic",\n'
            '    "priority": "High",\n'
            '    "due_date": "2026-12-05",\n'
            '    "status": "Completed",\n'
            '    "created_at": "2026-11-25T09:00:00",\n'
            '    "completed_at": "2026-12-03T18:30:00"\n'
            '  }\n'
            ']',
            styles["CodeBlock"],
        )
    )
    story.append(paragraph("Task operations", "Subsection"))
    story.append(
        table(
            [
                ["Operation", "What the program does"],
                ["Add", "Checks the input, creates the next ID and saves the task."],
                ["View", "Shows every task in a table, sorted by due date."],
                ["Update", "Changes one field of a task and saves the file."],
                ["Delete", "Asks for confirmation, removes the task and saves the file."],
                ["Search", "Finds the keyword in the ID, title, description or category."],
                ["Report", "Calculates the productivity numbers with pandas."],
                ["Charts", "Draws four charts and writes a Markdown report."],
            ],
            widths=[3.0 * cm, 13.6 * cm],
        )
    )

    # ---------------------------------------------------------- exceptions
    story.append(Spacer(1, 0.5 * cm))
    story.append(paragraph("Exception handling", "Subsection"))
    story.append(
        table(
            [
                ["Problem", "How it is handled"],
                ["Invalid date", "A clear message asks the user to use YYYY-MM-DD."],
                ["Wrong category or priority", "Only the listed choices are accepted."],
                ["Invalid menu choice", "The menu is shown again with an error message."],
                ["Task file missing", "The program starts with an empty task list."],
                ["Damaged JSON file", "A StorageError message is shown instead of a crash."],
                ["Incorrect record", "The bad record is skipped and the rest still load."],
                ["Unknown task ID", "A TaskNotFoundError message is printed."],
            ],
            widths=[5.0 * cm, 11.6 * cm],
        )
    )

    # ------------------------------------------------------------- phase 3
    story.append(PageBreak())
    story.append(paragraph("4. Phase 3 - Analysis and Charts", "Section"))
    story.append(
        paragraph(
            "The analytics module converts the task list into a pandas DataFrame. "
            "It then calculates totals, the completion percentage and the number of "
            "tasks in each category and priority. The sample data contains "
            f"{summary['total']} tasks."
        )
    )
    story.append(
        table(
            [
                ["Metric", "Value"],
                ["Total tasks", str(summary["total"])],
                ["Completed tasks", str(summary["completed"])],
                ["Pending tasks", str(summary["pending"])],
                ["In-progress tasks", str(summary["in_progress"])],
                ["Overdue tasks", str(summary["overdue"])],
                ["Completion rate", f"{summary['completion_rate']}%"],
            ],
            widths=[9.0 * cm, 7.6 * cm],
        )
    )
    story.append(Spacer(1, 0.4 * cm))
    story.append(paragraph("Category-wise tasks", "Subsection"))
    category_rows = [["Category", "Tasks", "Completed"]]
    for name in summary["category_counts"]:
        category_rows.append(
            [
                name,
                str(summary["category_counts"][name]),
                str(summary["completed_by_category"][name]),
            ]
        )
    story.append(table(category_rows, widths=[6.0 * cm, 5.3 * cm, 5.3 * cm]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(paragraph("Priority-wise tasks", "Subsection"))
    priority_rows = [["Priority", "Tasks", "Completed"]]
    for name in summary["priority_counts"]:
        priority_rows.append(
            [
                name,
                str(summary["priority_counts"][name]),
                str(summary["completed_by_priority"][name]),
            ]
        )
    story.append(table(priority_rows, widths=[6.0 * cm, 5.3 * cm, 5.3 * cm]))

    # charts
    story.append(PageBreak())
    story.append(paragraph("Charts", "Section"))
    story.append(
        paragraph(
            "Matplotlib is used with the Agg backend so the charts can be saved as "
            "PNG files without opening a window. Every chart has a title, axis labels "
            "and a legend where needed."
        )
    )
    story.extend(
        chart_row(
            "status_pie.png",
            "category_tasks.png",
            "Figure 1: Completed vs pending tasks and tasks per category.",
        )
    )
    story.extend(
        chart_row(
            "priority_tasks.png",
            "completion_over_time.png",
            "Figure 2: Priority distribution and task completion over time.",
        )
    )
    story.append(
        paragraph(
            "The pie chart shows the share of completed, pending and in-progress "
            "tasks. The category and priority bar charts show where the work is "
            "concentrated, and the line chart shows how the number of completed "
            "tasks grows over time."
        )
    )

    # ------------------------------------------------------------- phase 4
    story.append(PageBreak())
    story.append(paragraph("5. Phase 4 - Testing and Errors", "Section"))
    story.append(
        paragraph(
            "The project includes 46 automated tests. They cover validation, file "
            "storage, task operations, pandas calculations, chart generation, report "
            "generation and complete menu sessions."
        )
    )
    story.append(
        table(
            [
                ["Test file", "What it checks", "Cases"],
                ["test_storage.py", "Save, load, missing file, damaged JSON, bad records", "5"],
                ["test_manager.py", "Validation, add, update, delete, search and sorting", "22"],
                ["test_analytics.py", "Totals, completion rate, category and priority counts", "8"],
                ["test_charts.py", "All four charts are created, including empty data", "2"],
                ["test_reports.py", "Text report, Markdown report and screenshot image", "3"],
                ["test_app.py", "Real menu sessions through the command line", "6"],
            ],
            widths=[4.4 * cm, 10.5 * cm, 1.7 * cm],
        )
    )
    story.append(Spacer(1, 0.4 * cm))
    story.append(paragraph("Manual test cases", "Subsection"))
    story.append(
        table(
            [
                ["#", "Input", "Expected result"],
                ["1", "Add a task with valid details", "Task saved with the next ID"],
                ["2", 'Title "ab"', "Title must be at least 3 characters"],
                ["3", 'Date "2026-02-30"', "Invalid date message and another try"],
                ["4", 'Priority "Urgent"', "Only 1, 2 or 3 is accepted"],
                ["5", "Menu choice 99", "Invalid choice message, menu shown again"],
                ["6", "Update T002 status to Completed", "Status and completion date change"],
                ["7", "Delete T003 and answer y", "Task removed from tasks.json"],
                ["8", 'Search for "python"', "Matching tasks are listed"],
                ["9", "Choose Generate Charts", "Four PNG files are created"],
                ["10", "Damage tasks.json", "Friendly error message, no traceback"],
            ],
            widths=[1.0 * cm, 7.0 * cm, 8.6 * cm],
        )
    )
    story.append(Spacer(1, 0.4 * cm))
    story.append(
        paragraph(
            "Figure 3 shows a real session where an invalid title, category, priority "
            "and date were rejected before the task was saved.",
            "BodyText2",
        )
    )
    story.append(picture(SCREENSHOTS / "03_add_task_validation.png", 15.5 * cm, 16 * cm))
    story.append(paragraph("Figure 3: Validation and error handling.", "Caption"))

    # ------------------------------------------------------------- phase 5
    story.append(PageBreak())
    story.append(paragraph("6. Phase 5 - Results and Evidence", "Section"))
    story.append(
        paragraph(
            "The sample file contains fifteen student tasks. The table below is the "
            "same information that option 6 of the menu prints in the console."
        )
    )
    story.append(
        table(
            [
                ["Result", "Value"],
                ["Total tasks", str(summary["total"])],
                ["Completed", str(summary["completed"])],
                ["Pending", str(summary["pending"])],
                ["In progress", str(summary["in_progress"])],
                ["Overdue", str(summary["overdue"])],
                ["Completion rate", f"{summary['completion_rate']}%"],
                ["Most used category", max(summary["category_counts"], key=summary["category_counts"].get)],
            ],
            widths=[9.0 * cm, 7.6 * cm],
        )
    )
    story.append(Spacer(1, 0.4 * cm))
    story.append(
        paragraph(
            "The screenshots below come from real runs of the program. The raw "
            "console text is also saved in output/traces so the evidence can be checked."
        )
    )
    story.append(picture(SCREENSHOTS / "01_main_menu.png", 14.5 * cm, 12 * cm))
    story.append(paragraph("Figure 4: The main menu.", "Caption"))
    story.append(picture(SCREENSHOTS / "02_view_tasks.png", 15.5 * cm, 12 * cm))
    story.append(paragraph("Figure 5: Viewing all tasks.", "Caption"))

    story.append(PageBreak())
    story.append(picture(SCREENSHOTS / "06_report.png", 13.5 * cm, 12 * cm))
    story.append(paragraph("Figure 6: The productivity report.", "Caption"))
    story.append(picture(SCREENSHOTS / "07_charts.png", 15.0 * cm, 10 * cm))
    story.append(paragraph("Figure 7: Generating the charts.", "Caption"))

    # ------------------------------------------------------------- conclusion
    story.append(PageBreak())
    story.append(paragraph("7. Conclusion", "Section"))
    story.append(
        paragraph(
            "Track Up meets the six features described in the project brief. It "
            "manages tasks, saves them in a JSON file, analyses them with pandas and "
            "draws the four required charts with matplotlib. Invalid input is handled "
            "with clear messages instead of tracebacks, and 46 automated tests check "
            "the main behaviour."
        )
    )
    story.append(
        paragraph(
            "The project is intentionally small so that every part can be explained "
            "during the demonstration. Future improvements could include a graphical "
            "interface, recurring tasks, reminders and a database instead of a JSON file."
        )
    )
    story.append(paragraph("How to run the project", "Subsection"))
    story.append(
        Preformatted(
            "python -m pip install -r requirements.txt\n"
            "python main.py\n"
            "python -m pytest\n\n"
            "# optional: rebuild the charts, report and PDF\n"
            "python scripts/generate_sample_data.py\n"
            "python scripts/capture_evidence.py\n"
            "python scripts/generate_pdf_report.py",
            styles["CodeBlock"],
        )
    )
    story.append(
        paragraph(
            "The application itself needs only pandas and matplotlib. The PDF "
            "generator also uses reportlab and Pillow."
        )
    )

    document = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Track Up - Capstone Project Report",
        author="Shambhavi Singh",
    )
    document.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    return OUTPUT_PDF


if __name__ == "__main__":
    path = build()
    print(f"PDF report written to {path}")
