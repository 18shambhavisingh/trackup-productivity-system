#!/usr/bin/env python3
"""Build a polished PDF capstone report from the real captured evidence.

Usage:
    python scripts/generate_pdf_report.py

The PDF embeds the nine console screenshots in ``docs/screenshots`` and the
eight generated charts in ``output/charts``.  Every screenshot was rendered
from a raw trace in ``output/traces`` produced by an actual subprocess run.

The script is deliberately separate from the application runtime and is an
optional documentation build tool.  It needs pandas, matplotlib, Pillow and
reportlab, and it writes one file: ``docs/TrackUp_Capstone_Report.pdf``.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

import matplotlib
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from trackup import config  # noqa: E402
from trackup.analytics import ProductivityAnalyzer  # noqa: E402
from trackup.task_manager import TaskManager  # noqa: E402

OUTPUT_PDF = PROJECT_ROOT / "docs" / "TrackUp_Capstone_Report.pdf"
SCREENSHOTS = PROJECT_ROOT / "docs" / "screenshots"
CHARTS = PROJECT_ROOT / "output" / "charts"

PAGE_W, PAGE_H = A4

# --------------------------------------------------------------------------- #
# palette and fonts
# --------------------------------------------------------------------------- #
NAVY = colors.HexColor("#0B1F33")
TEAL = colors.HexColor("#2E86AB")
ORANGE = colors.HexColor("#F18F01")
GREEN = colors.HexColor("#2F9E7E")
RED = colors.HexColor("#C0392B")
INK = colors.HexColor("#1F2933")
MUTED = colors.HexColor("#5B6770")
LIGHT = colors.HexColor("#F3F6F9")
BORDER = colors.HexColor("#D8DEE4")
WHITE = colors.white

FONT = "DejaVuSans"
FONT_BOLD = "DejaVuSans-Bold"
FONT_MONO = "DejaVuSansMono"
FONT_MONO_BOLD = "DejaVuSansMono-Bold"


def register_fonts() -> None:
    ttf_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    mapping = {
        FONT: "DejaVuSans.ttf",
        FONT_BOLD: "DejaVuSans-Bold.ttf",
        FONT_MONO: "DejaVuSansMono.ttf",
        FONT_MONO_BOLD: "DejaVuSansMono-Bold.ttf",
    }
    for name, filename in mapping.items():
        pdfmetrics.registerFont(TTFont(name, str(ttf_dir / filename)))


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.4,
            leading=13.6,
            textColor=INK,
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.2,
            leading=11.5,
            textColor=MUTED,
            spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "Caption",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.2,
            leading=11.5,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=3,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName=FONT_BOLD,
            fontSize=22,
            leading=27,
            textColor=NAVY,
            spaceAfter=3,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName=FONT_BOLD,
            fontSize=13,
            leading=17,
            textColor=TEAL,
            spaceBefore=7,
            spaceAfter=5,
        ),
        "kicker": ParagraphStyle(
            "Kicker",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=7.5,
            leading=10,
            textColor=ORANGE,
            spaceAfter=2,
        ),
        "bullet": ParagraphStyle(
            "Bullet",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9.2,
            leading=13.3,
            textColor=INK,
            leftIndent=12,
            firstLineIndent=-8,
            spaceAfter=3,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=8.2,
            leading=10.5,
            textColor=WHITE,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.2,
            leading=10.5,
            textColor=INK,
        ),
        "table_cell_right": ParagraphStyle(
            "TableCellRight",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.2,
            leading=10.5,
            textColor=INK,
            alignment=TA_RIGHT,
        ),
        "cover_kicker": ParagraphStyle(
            "CoverKicker",
            parent=base["BodyText"],
            fontName=FONT_BOLD,
            fontSize=9,
            leading=12,
            textColor=colors.black,
            spaceAfter=3,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle",
            parent=base["Title"],
            fontName=FONT_BOLD,
            fontSize=38,
            leading=43,
            textColor=colors.black,
            spaceAfter=1,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=15,
            leading=20,
            textColor=colors.black,
            spaceAfter=2,
        ),
        "cover_lead": ParagraphStyle(
            "CoverLead",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10.2,
            leading=15,
            textColor=colors.black,
            spaceAfter=3,
        ),
        "cover_small": ParagraphStyle(
            "CoverSmall",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.2,
            leading=11,
            textColor=colors.black,
        ),
    }


S = build_styles()


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def P(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, S[style])


def bullet(text: str) -> Paragraph:
    return Paragraph(f"<bullet>&bull;</bullet> {text}", S["bullet"])


def heading(kicker: str, title: str) -> list:
    return [
        P(kicker.upper(), "kicker"),
        P(title, "h1"),
        HRFlowable(
            width="100%",
            thickness=1.2,
            color=BORDER,
            spaceBefore=1,
            spaceAfter=9,
        ),
    ]


def fit_image(path: Path, max_w: float, max_h: float, border: bool = True) -> Image:
    width, height = ImageReader(str(path)).getSize()
    scale = min(max_w / width, max_h / height)
    image = Image(
        str(path),
        width=width * scale,
        height=height * scale,
        hAlign="CENTER",
    )
    if border:
        image.borderWidth = 0.7
        image.borderColor = BORDER
        image.borderPadding = 2
    return image


def data_table(
    rows: list[list[object]],
    widths: list[float],
    *,
    header: bool = True,
    right_from: int | None = None,
) -> Table:
    data = []
    for row_index, row in enumerate(rows):
        rendered = []
        for column_index, cell in enumerate(row):
            text = escape(str(cell))
            if header and row_index == 0:
                style = "table_header"
            elif right_from is not None and column_index >= right_from:
                style = "table_cell_right"
            else:
                style = "table_cell"
            rendered.append(Paragraph(text, S[style]))
        data.append(rendered)

    table = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY) if header else ("BACKGROUND", (0, 0), (-1, -1), WHITE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        commands.append(("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT]))
    table.setStyle(TableStyle(commands))
    return table


def split_tall_image(path: Path, temp_dir: Path, *, ratio: float = 1.65, overlap: int = 55) -> list[Path]:
    """Split very tall screenshots so their text stays readable in the PDF."""
    with PILImage.open(path) as image:
        image = image.convert("RGB")
        width, height = image.size
        if height / width <= ratio:
            return [path]
        middle = height // 2
        top = image.crop((0, 0, width, min(height, middle + overlap)))
        bottom = image.crop((0, max(0, middle - overlap), width, height))
        parts: list[Path] = []
        for index, part in enumerate((top, bottom), start=1):
            destination = temp_dir / f"{path.stem}_part{index}.png"
            part.save(destination, optimize=True)
            parts.append(destination)
        return parts


def draw_cover(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(colors.white)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    canvas.setStrokeColor(colors.black)
    canvas.setLineWidth(0.8)
    canvas.line(18 * mm, PAGE_H - 16 * mm, PAGE_W - 18 * mm, PAGE_H - 16 * mm)
    canvas.restoreState()


def draw_later(canvas, doc) -> None:
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(18 * mm, 14 * mm, PAGE_W - 18 * mm, 14 * mm)
    canvas.setFont(FONT, 7.6)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9 * mm, "Track Up 1.0.0  |  Integrated Productivity Management System")
    canvas.drawRightString(PAGE_W - 18 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


# --------------------------------------------------------------------------- #
# PDF sections
# --------------------------------------------------------------------------- #
def add_cover(story: list, summary: dict) -> None:
    story.append(Spacer(1, 22 * mm))
    story.append(P("CAPSTONE PROJECT  /  PYTHON PROGRAMMING", "cover_kicker"))
    story.append(P("Track Up", "cover_title"))
    story.append(P("Integrated Productivity Management System", "cover_subtitle"))
    story.append(Spacer(1, 3 * mm))
    story.append(
        HRFlowable(
            width="30%",
            thickness=1.0,
            color=colors.black,
            spaceBefore=0,
            spaceAfter=7 * mm,
            hAlign="LEFT",
        )
    )
    story.append(
        P(
            "One Python application for validated task management, durable JSON "
            "storage, pandas productivity analysis, labelled visualisation, "
            "automated testing and reproducible evidence.",
            "cover_lead",
        )
    )
    story.append(Spacer(1, 12 * mm))

    cover_rows = [
        ["Author", "Shambhavi Singh"],
        ["Version", "1.0.0"],
        ["Date", date.today().strftime("%d %B %Y")],
        ["Repository", "github.com/18shambhavisingh/trackup-productivity-system"],
        [
            "Sample run",
            f"{summary['total_tasks']} tasks  |  {summary['completed']} completed  |  "
            f"score {summary['productivity_score']}/100",
        ],
    ]
    cover_table = Table(
        [
            [
                Paragraph(escape(label), S["cover_small"]),
                Paragraph(escape(value), S["cover_small"]),
            ]
            for label, value in cover_rows
        ],
        colWidths=[28 * mm, 128 * mm],
    )
    cover_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -2), 0.25, colors.black),
            ]
        )
    )
    story.append(cover_table)

    story.append(Spacer(1, 18 * mm))
    story.append(
        P(
            "23 pages  |  9 live screenshots  |  8 charts  |  110 passing tests",
            "cover_small",
        )
    )
    story.append(
        P(
            "Prepared from the running application; no mock-ups.",
            "cover_small",
        )
    )
    story.append(PageBreak())


def add_executive_summary(story: list, analyzer: ProductivityAnalyzer) -> None:
    summary = analyzer.summary()
    story.extend(heading("01", "Executive summary"))
    story.append(
        P(
            "Track Up treats task management as a feedback loop: capture work, "
            "keep it validated, measure the result, and use the evidence to plan "
            "the next week. The figures below come from the committed sample store "
            "and were regenerated with <font name='DejaVuSansMono'>python main.py --report</font>.",
        )
    )

    metrics = [
        ["Metric", "Value", "Metric", "Value"],
        ["Total tasks", summary["total_tasks"], "Completed", summary["completed"]],
        ["Active", summary["active"], "Cancelled", summary["cancelled"]],
        ["Overdue", summary["overdue"], "High-priority overdue", summary["overdue_high"]],
        ["Completion rate", f"{summary['completion_rate']}%", "On-time rate", f"{summary['on_time_rate']}%"],
        ["Avg. completion", f"{summary['avg_completion_days']} days", "Estimate accuracy", f"{summary['estimate_accuracy']}%"],
        ["Productivity score", f"{summary['productivity_score']}/100", "Current streak", f"{summary['current_streak_days']} days"],
    ]
    story.append(data_table(metrics, [39 * mm, 35 * mm, 48 * mm, 34 * mm], right_from=1))
    story.append(Spacer(1, 4 * mm))

    story.append(P("What the data says", "h2"))
    for note in analyzer.insights():
        story.append(bullet(escape(note)))

    story.append(P("Rubric coverage", "h2"))
    coverage = [
        ["Phase", "Deliverable in this repository", "Evidence"],
        ["1  Design", "Task model, categories, priorities, scoring and output format", "config.py, models.py, section 3"],
        ["2  Management", "Add, update, delete, search, list and CSV/JSON persistence", "task_manager.py, storage.py, traces"],
        ["3  Analysis", "Pandas metrics, eight labelled charts and generated insights", "analytics.py, charts.py, output/charts"],
        ["4  Testing", "Valid, invalid and boundary cases plus handled exceptions", "110 tests, TEST_PLAN.md, traces"],
        ["5  Report", "README, Markdown report, PDF, screenshots and public repository", "docs/, output/, GitHub"],
    ]
    story.append(data_table(coverage, [25 * mm, 83 * mm, 48 * mm]))
    story.append(
        P(
            "The full written report is <font name='DejaVuSansMono'>docs/REPORT.md</font>; "
            "the manual test matrix is <font name='DejaVuSansMono'>docs/TEST_PLAN.md</font>.",
            "small",
        )
    )


def add_design(story: list) -> None:
    story.append(PageBreak())
    story.extend(heading("02", "System design and business rules"))
    story.append(
        P(
            "The application is layered so that every input path shares the same "
            "rules. The CLI, the JSON loader and the CSV importer all call the "
            "validator module; only <font name='DejaVuSansMono'>TaskManager</font> "
            "mutates the collection; and only <font name='DejaVuSansMono'>JsonTaskStore</font> "
            "touches the data files.",
        )
    )

    layers = [
        ["Layer", "Responsibility"],
        ["Presentation", "cli.py, ui.py: menus, prompts, tables, colour and the scripted demo"],
        ["Workflow", "task_manager.py: CRUD, search, filters, CSV import/export and seeding"],
        ["Domain", "models.py, validators.py, exceptions.py: Task fields and reusable rules"],
        ["Persistence", "storage.py: atomic JSON writes, rotating backup, recovery and CSV bridge"],
        ["Analysis", "analytics.py, charts.py, reports.py: pandas metrics, PNG charts and reports"],
    ]
    story.append(data_table(layers, [29 * mm, 127 * mm]))

    story.append(P("Task data model", "h2"))
    fields = [
        ["Field", "Type", "Rule"],
        ["task_id", "string", "T0001 style, unique, immutable, auto-generated"],
        ["title", "string", "Required, 3-80 characters, whitespace collapsed"],
        ["description", "string", "Optional, maximum 300 characters"],
        ["category", "enum", "Study, Work, Personal, Health, Finance, Other"],
        ["priority", "enum", "High, Medium, Low"],
        ["status", "enum", "Pending, In Progress, Completed, Cancelled"],
        ["created_at", "datetime", "Automatic; must not be in the future"],
        ["due_date", "date", "Required; valid calendar date, years 2000-2100"],
        ["completed_at", "datetime?", "Set when status becomes Completed"],
        ["estimated_minutes", "integer", "5-1440"],
        ["actual_minutes", "integer?", "0-1440, optional"],
        ["tags", "list[string]", "Up to 5 lowercase tags using letters, digits, - and _"],
    ]
    story.append(data_table(fields, [35 * mm, 23 * mm, 98 * mm]))

    story.append(P("Scoring rules", "h2"))
    rules = [
        ["Rule", "Formula"],
        ["Smart priority (0-10)", "priority weight x2 + overdue 3 + due-within-48h 2 + in-progress 1"],
        ["Smart buckets", "Critical >= 8, High 6-7, Medium 4-5, Low <= 3"],
        ["Productivity (0-100)", "40% completion + 25% on-time + 15% estimate accuracy + 10% weekly consistency + 10% high-priority follow-through"],
        ["Storage safety", "temporary-file write -> os.replace; previous good file rotated to backup; corrupt primary auto-recovers"],
    ]
    story.append(data_table(rules, [42 * mm, 114 * mm]))
    story.append(
        P(
            "Every rejected value raises a <font name='DejaVuSansMono'>ValidationError</font>, "
            "which the menu boundary turns into a one-line message. Invalid stored "
            "records are skipped and logged instead of crashing the application.",
            "small",
        )
    )


def add_results(story: list, analyzer: ProductivityAnalyzer) -> None:
    story.append(PageBreak())
    story.extend(heading("03", "Results and interpretation"))

    category = analyzer.category_breakdown()
    category_rows = [["Category", "Total", "Completed", "Active", "Overdue", "Rate"]]
    for name, row in category.iterrows():
        category_rows.append(
            [
                name,
                int(row["total"]),
                int(row["completed"]),
                int(row["active"]),
                int(row["overdue"]),
                f"{row['completion_rate']}%",
            ]
        )
    story.append(P("Category performance", "h2"))
    story.append(data_table(category_rows, [36 * mm, 25 * mm, 30 * mm, 25 * mm, 25 * mm, 22 * mm], right_from=1))

    priority = analyzer.priority_breakdown()
    priority_rows = [["Priority", "Total", "Completed", "Active", "Overdue", "Rate"]]
    for name, row in priority.iterrows():
        priority_rows.append(
            [
                name,
                int(row["total"]),
                int(row["completed"]),
                int(row["active"]),
                int(row["overdue"]),
                f"{row['completion_rate']}%",
            ]
        )
    story.append(P("Priority performance", "h2"))
    story.append(data_table(priority_rows, [36 * mm, 25 * mm, 30 * mm, 25 * mm, 25 * mm, 22 * mm], right_from=1))

    weekly = analyzer.weekly_activity()
    story.append(P("Weekly activity", "h2"))
    weekly_rows = [["Week starting", "Created", "Completed", "Net"]]
    for _, row in weekly.iterrows():
        weekly_rows.append(
            [
                row["week"].strftime("%d %b %Y"),
                int(row["created"]),
                int(row["completed"]),
                int(row["completed"]) - int(row["created"]),
            ]
        )
    story.append(data_table(weekly_rows, [47 * mm, 30 * mm, 30 * mm, 25 * mm], right_from=1))
    story.append(
        P(
            "The dataset ends with a positive momentum signal: the final four weeks "
            "produced more completions than the four weeks before. The main risk is "
            "punctuality, with 23 active tasks already overdue. Median completion is "
            "not shown separately; the 4.29-day average is sensitive to a few long-running items.",
            "small",
        )
    )


SCREENSHOT_PAGES = [
    (
        "04",
        "Captured console evidence",
        "Main menu and task list",
        "02_task_list.png",
        "output/traces/02_task_list.txt",
        "Menu navigation, the 140-task table, overdue markers and today's focus ranking.",
    ),
    (
        "05",
        "Captured console evidence",
        "Field rules and quick guide",
        "01_help.png",
        "output/traces/01_help.txt",
        "The built-in help screen documents the task fields, scoring formulas and commands.",
    ),
    (
        "06",
        "Captured console evidence",
        "Search across title, tag, ID and description",
        "03_search.png",
        "output/traces/03_search.txt",
        "A real search session for the keyword 'exam', including the empty-result path.",
    ),
    (
        "07",
        "Captured console evidence",
        "Validation and error handling",
        "04_validation_and_add.png",
        "output/traces/04_validation_and_add.txt",
        "Invalid title, category, priority, impossible date and out-of-range estimate are rejected before a valid task is created.",
    ),
    (
        "08",
        "Captured console evidence",
        "Productivity summary",
        "05_analytics_summary.png",
        "output/traces/05_analytics_summary.txt",
        "Headline metrics, smart-priority focus list and the productivity score.",
    ),
    (
        "09",
        "Captured console evidence",
        "Insights and breakdowns",
        "06_analytics_insights.png",
        "output/traces/06_analytics_insights.txt",
        "Automatic insight sentences, category and priority breakdowns, and the weekly trend.",
    ),
    (
        "10",
        "Captured console evidence",
        "Report generation",
        "07_report_generation.png",
        "output/traces/07_report_generation.txt",
        "One command writes all eight charts, the Markdown report and the metrics CSV.",
    ),
    (
        "11",
        "Captured console evidence",
        "Scripted demo: phases 1 to 3",
        "08_demo_phases_1_to_3.png",
        "output/traces/08_demo_full.txt",
        "Design summary, task creation/update/completion/search, pandas analysis and insights.",
    ),
    (
        "12",
        "Captured console evidence",
        "Scripted demo: phases 4 and 5",
        "09_demo_phases_4_to_5.png",
        "output/traces/08_demo_full.txt",
        "Six invalid operations are rejected without changing the task count; the report is rebuilt.",
    ),
]


def add_screenshot_pages(story: list, temp_dir: Path) -> None:
    for number, kicker, title, filename, trace, description in SCREENSHOT_PAGES:
        source = SCREENSHOTS / filename
        if not source.exists():
            continue
        parts = split_tall_image(source, temp_dir)
        for part_index, part in enumerate(parts, start=1):
            story.append(PageBreak())
            suffix = f" ({part_index} of {len(parts)})" if len(parts) > 1 else ""
            story.extend(heading(number, f"{title}{suffix}"))
            story.append(P(escape(description), "body"))
            story.append(Spacer(1, 3 * mm))
            story.append(fit_image(part, 170 * mm, 214 * mm))
            story.append(
                P(
                    "Real captured run  |  source: "
                    f"<font name='DejaVuSansMono'>{escape(trace)}</font>",
                    "caption",
                )
            )


CHART_PAGES = [
    (
        "13",
        "Visual analysis",
        "Trend and volume",
        [
            ("weekly_completions.png", "Weekly completions and the four-week moving average."),
            ("created_vs_completed.png", "Tasks created versus tasks completed each week."),
        ],
    ),
    (
        "14",
        "Visual analysis",
        "Category performance",
        [
            ("category_distribution.png", "Share of all tasks by category."),
            ("category_completion_rate.png", "Completion rate per category; red bars need attention."),
        ],
    ),
    (
        "15",
        "Visual analysis",
        "Priority and effort",
        [
            ("priority_mix.png", "Priority mix and how much of each priority is finished."),
            ("estimate_vs_actual.png", "Estimated versus actual effort against the perfect-estimate line."),
        ],
    ),
    (
        "16",
        "Visual analysis",
        "When work gets done",
        [
            ("weekday_hour_heatmap.png", "Completion density by weekday and hour."),
            ("dashboard.png", "Combined dashboard view used as the repository banner."),
        ],
    ),
]


def add_chart_pages(story: list) -> None:
    for number, kicker, title, charts in CHART_PAGES:
        story.append(PageBreak())
        story.extend(heading(number, title))
        for filename, caption in charts:
            path = CHARTS / filename
            if not path.exists():
                continue
            story.append(P(filename.replace("_", " ").replace(".png", "").title(), "h2"))
            story.append(fit_image(path, 164 * mm, 88 * mm))
            story.append(P(escape(caption), "caption"))
            story.append(Spacer(1, 2 * mm))


def add_testing(story: list) -> None:
    story.append(PageBreak())
    story.extend(heading("17", "Testing, failure handling and verification"))
    story.append(
        P(
            "The automated suite runs entirely against temporary data folders, so "
            "it never mutates the submitted sample store. CLI tests launch "
            "<font name='DejaVuSansMono'>main.py</font> as a real subprocess and drive "
            "the menus with piped input.",
        )
    )
    tests = [
        ["Module", "Cases", "Coverage"],
        ["test_validators.py", 46, "Title and tag limits, controlled values, dates, leap years, minutes, IDs"],
        ["test_manager.py", 26, "CRUD, atomic updates, filters, sorting, search, CSV, seeding, soft delete"],
        ["test_storage.py", 13, "JSON round-trip, backup recovery, corrupt files, CSV protection, archive"],
        ["test_analytics.py", 11, "Metrics, breakdowns, weekly frames, heatmap, streaks, empty state"],
        ["test_models.py", 9, "Serialisation, overdue logic, lag, on-time flag, smart score"],
        ["test_cli_integration.py", 5, "Menu exit, add, invalid retry, seed + report, reset"],
        ["Total", 110, "All passing"],
    ]
    story.append(data_table(tests, [45 * mm, 18 * mm, 93 * mm], right_from=1))

    story.append(P("Exception hierarchy", "h2"))
    story.append(
        P(
            "<font name='DejaVuSansMono'>TrackUpError</font> is the base class. "
            "<font name='DejaVuSansMono'>ValidationError</font> covers bad input, "
            "<font name='DejaVuSansMono'>TaskNotFoundError</font> covers unknown IDs, "
            "<font name='DejaVuSansMono'>DuplicateTaskError</font> protects identifiers and "
            "<font name='DejaVuSansMono'>StorageError</font> covers unreadable or corrupt files. "
            "Rejected inputs and skipped stored records are written to "
            "<font name='DejaVuSansMono'>output/logs/trackup.log</font>.",
        )
    )

    story.append(P("Commands used for verification", "h2"))
    commands = [
        ["Command", "Observed result"],
        ["python -m compileall -q src main.py scripts tests", "COMPILE OK"],
        ["python -m pytest", "110 passed in 15.98s"],
        ["python main.py --demo", "Exit 0; six rejected cases; charts and report regenerated"],
        ["python main.py --report", "8 charts + dated report + latest report + metrics CSV"],
    ]
    story.append(data_table(commands, [67 * mm, 89 * mm]))


def add_evidence_and_conclusion(story: list) -> None:
    story.append(PageBreak())
    story.extend(heading("18", "Evidence provenance and conclusion"))
    story.append(
        P(
            "Every image in this PDF comes from the running application. The console "
            "screenshots are rendered from the raw text traces below, and the charts "
            "are written by the analytics module. No screenshot was drawn by hand.",
        )
    )
    traces = [
        ["Trace", "Lines", "What it captures"],
        ["01_help.txt", "21", "Argument parser help and command list"],
        ["02_task_list.txt", "100", "Main menu, task list, sorting and today's focus"],
        ["03_search.txt", "73", "Search results and the empty-result path"],
        ["04_validation_and_add.txt", "107", "Rejected inputs followed by a successful add"],
        ["05_analytics_summary.txt", "78", "Summary dashboard and active-task focus"],
        ["06_analytics_insights.txt", "109", "Insights, category/priority breakdowns, weekly trend"],
        ["07_report_generation.txt", "60", "Chart and report generation output"],
        ["08_demo_full.txt", "125", "Full five-phase scripted demonstration"],
    ]
    story.append(data_table(traces, [47 * mm, 18 * mm, 91 * mm], right_from=1))

    story.append(P("Conclusion", "h2"))
    story.append(
        P(
            "Track Up is complete as an integrated capstone project rather than a set "
            "of disconnected exercises. It demonstrates a validated domain model, "
            "safe persistence, pandas analysis, labelled visualisation, exception "
            "handling, automated tests and evidence that a reviewer can regenerate. "
            "The sample run produced a 76.8/100 productivity score with a clear, "
            "actionable finding: completion is healthy, but punctuality and estimate "
            "buffers are the next improvement opportunities.",
        )
    )
    story.append(P("Deliverables", "h2"))
    for item in (
        "Source code under <font name='DejaVuSansMono'>src/trackup/</font> with root <font name='DejaVuSansMono'>main.py</font>",
        "Sample records in <font name='DejaVuSansMono'>data/tasks.json</font> and <font name='DejaVuSansMono'>data/sample_tasks.csv</font>",
        "Eight charts in <font name='DejaVuSansMono'>output/charts/</font> and reports in <font name='DejaVuSansMono'>output/reports/</font>",
        "Nine screenshots in <font name='DejaVuSansMono'>docs/screenshots/</font> and raw traces in <font name='DejaVuSansMono'>output/traces/</font>",
        "Documentation: README, docs/REPORT.md, docs/TEST_PLAN.md and this PDF",
        "Public repository: <link href='https://github.com/18shambhavisingh/trackup-productivity-system' color='#2E86AB'>github.com/18shambhavisingh/trackup-productivity-system</link>",
    ):
        story.append(bullet(item))
    story.append(Spacer(1, 5 * mm))
    story.append(
        P(
            "Generated by <font name='DejaVuSansMono'>scripts/generate_pdf_report.py</font> "
            "using reportlab. The source report, test plan, charts and traces remain "
            "versioned alongside the PDF.",
            "small",
        )
    )


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> int:
    register_fonts()
    manager = TaskManager()
    analyzer = ProductivityAnalyzer(manager.tasks)
    summary = analyzer.summary()

    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="Track Up - Integrated Productivity Management System",
        author="Shambhavi Singh",
        subject="Python capstone project report with real captured console evidence",
        creator="Track Up PDF report generator",
    )

    story: list = []
    add_cover(story, summary)

    with TemporaryDirectory(prefix="trackup_pdf_") as temp:
        temp_dir = Path(temp)
        add_executive_summary(story, analyzer)
        add_design(story)
        add_results(story, analyzer)
        add_screenshot_pages(story, temp_dir)
        add_chart_pages(story)
        add_testing(story)
        add_evidence_and_conclusion(story)
        doc.build(story, onFirstPage=draw_cover, onLaterPages=draw_later)

    print(f"PDF written to {OUTPUT_PDF.relative_to(PROJECT_ROOT)}")
    print(f"Size: {OUTPUT_PDF.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
