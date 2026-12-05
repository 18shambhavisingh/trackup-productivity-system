# Track Up — Productivity Management System

A simple menu-driven Python project for managing daily tasks and understanding
productivity. This project was built for the **BCA 1st Year, 1st Semester**
capstone project.

![Track Up productivity report](docs/screenshots/06_report.png)

---

## What the project does

The application has the six features described in the project brief:

1. **Add Task** — enter a title, description, category, priority, due date and status.
2. **View and Manage Tasks** — display all tasks, search, update and delete.
3. **Save Task Records** — all tasks are stored in `data/tasks.json`.
4. **Productivity Analysis** — pandas calculates totals, completion percentage,
   category counts and priority counts.
5. **Generate Charts** — matplotlib creates the four required charts.
6. **Exception Handling** — invalid dates, wrong choices, missing files and
   damaged records are handled with clear messages.

---

## Quick start

You need **Python 3.10 or newer**, plus pandas and matplotlib.

```bash
# 1. Install the libraries
python -m pip install -r requirements.txt

# 2. Start the program
python main.py
```

The repository already contains 15 sample tasks in `data/tasks.json`, so the
reports and charts work immediately.

---

## Menu

```text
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
========================================
Enter your choice:
```

### Productivity report example

```text
========= PRODUCTIVITY REPORT =========
Total Tasks       : 15
Completed Tasks   : 8
Pending Tasks     : 5
In Progress       : 2
Overdue Tasks     : 1
Completion Rate   : 53.3%

Category-wise Tasks:
  Academic    : 6
  Personal    : 3
  Project     : 3
  Health      : 2
  Other       : 1

Priority-wise Tasks:
  High        : 4 (2 completed)
  Medium      : 6 (4 completed)
  Low         : 5 (2 completed)
=======================================
```

### Charts

The charts are saved in `output/charts/`.

| Completed vs pending | Tasks by category |
| --- | --- |
| ![Status pie](output/charts/status_pie.png) | ![Category bar](output/charts/category_tasks.png) |

| Tasks by priority | Completion over time |
| --- | --- |
| ![Priority bar](output/charts/priority_tasks.png) | ![Completion line](output/charts/completion_over_time.png) |

---

## Task records

Tasks are saved as a JSON list. JSON is used because it is easy to read and
Python can load it directly into lists and dictionaries.

```json
[
  {
    "task_id": "T001",
    "title": "Complete Python assignment",
    "description": "Loops and functions worksheet",
    "category": "Academic",
    "priority": "High",
    "due_date": "2026-12-05",
    "status": "Completed",
    "created_at": "2026-11-25T09:00:00",
    "completed_at": "2026-12-03T18:30:00"
  }
]
```

| Field | Meaning | Allowed values |
| --- | --- | --- |
| `task_id` | Unique ID | `T001`, `T002`, ... |
| `title` | Task name | 3–80 characters |
| `description` | Extra details | Any text |
| `category` | Type of work | Academic, Personal, Project, Health, Other |
| `priority` | Importance | High, Medium, Low |
| `due_date` | Deadline | `YYYY-MM-DD` |
| `status` | Current state | Pending, In Progress, Completed |
| `created_at` | Time added | Set automatically |
| `completed_at` | Time completed | Set automatically |

---

## Project structure

```text
trackup-productivity-system/
├── main.py                     # starts the program
├── requirements.txt
├── pytest.ini
├── trackup/
│   ├── config.py               # categories, priorities, file paths
│   ├── storage.py              # read and write tasks.json
│   ├── manager.py              # validation and task operations
│   ├── analytics.py            # pandas calculations
│   ├── charts.py               # four matplotlib charts
│   ├── reports.py              # text report and screenshot images
│   └── app.py                  # menu and user input
├── data/
│   └── tasks.json              # saved task records
├── output/
│   ├── charts/                 # generated charts
│   ├── reports/                # generated Markdown report
│   └── traces/                 # raw console sessions
├── docs/
│   ├── REPORT.md               # full project report
│   ├── TEST_PLAN.md            # manual test cases
│   ├── TrackUp_Capstone_Report.pdf
│   └── screenshots/            # real console screenshots
├── scripts/
│   ├── generate_sample_data.py
│   ├── capture_evidence.py
│   └── generate_pdf_report.py
└── tests/                      # 46 automated tests
```

---

## Five project phases

| Phase | Work done |
| --- | --- |
| 1. Planning | Decided the task fields, categories, priorities, statuses and menu. |
| 2. Implementation | Wrote add, view, update, delete and search, with JSON storage. |
| 3. Analysis | Used pandas for metrics and matplotlib for four charts. |
| 4. Testing | Wrote 46 automated tests and handled invalid input. |
| 5. Final submission | Prepared report, screenshots, sample data, charts and PDF. |

---

## Testing

```bash
python -m pytest
```

**46 tests pass.** They cover validation, file storage, task operations,
pandas calculations, chart generation, report generation and real menu sessions.

The manual test cases are listed in [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md).

---

## Rebuilding the sample data and evidence

```bash
python scripts/generate_sample_data.py   # recreate data/tasks.json
python scripts/capture_evidence.py       # rebuild traces, screenshots, charts and report
python scripts/generate_pdf_report.py    # rebuild the PDF report
```

`reportlab` and `Pillow` are needed only for the PDF. The application itself
needs only pandas and matplotlib.

---

## Documentation

- [Illustrated PDF report](docs/TrackUp_Capstone_Report.pdf) — 13 pages
- [Full project report](docs/REPORT.md)
- [Manual test plan](docs/TEST_PLAN.md)
- [Generated productivity report](output/reports/latest_report.md)
- [Raw console traces](output/traces)

---

## License

Released under the MIT License — see [LICENSE](LICENSE).

**Author:** Shambhavi Singh
