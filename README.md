# Track Up — Integrated Productivity Management System

> Capstone project for the Python Programming course.
> One application for task management, productivity analysis and visual insights.

Track Up is a menu-driven Python application that lets a user record tasks, keep
them in a validated JSON store, search and update them, and then analyse the
resulting work history with **pandas** and **matplotlib**. It ships with a
deterministic 140-task sample dataset, 110 automated tests, eight labelled
charts, a generated Markdown report and captured console evidence.

📄 **[Download the illustrated PDF report](docs/TrackUp_Capstone_Report.pdf)** — 23 pages with the real console screenshots, all eight charts, metrics, design notes and test evidence.

![Track Up productivity dashboard](output/charts/dashboard.png)

---

## 1. What the project demonstrates

| Capability | How it works |
| --- | --- |
| Task management | Add, list, filter, search, update, complete, reopen and delete tasks (soft delete to an archive) |
| File storage | JSON is the system of record with atomic writes and automatic backup recovery; CSV import/export for portability |
| Validation | Central validator module shared by the CLI, JSON loader and CSV importer |
| Productivity analysis | Seven metrics + a 0–100 productivity score computed with pandas |
| Visualisation | Eight PNG charts including a combined dashboard |
| Reporting | Auto-written Markdown report, metrics CSV and console screenshots |
| Robustness | 110 pytest cases, custom exception hierarchy, log file, graceful EOF/`Ctrl+C` handling |
| Demonstration | `python main.py --demo` runs a scripted end-to-end walkthrough |

---

## 2. Rubric coverage

| Phase | Marks | Requirement | Implementation | Evidence |
| --- | ---: | --- | --- | --- |
| 1 | 20 | Design, task fields, categories, priority rules, storage, output format | `src/trackup/config.py`, `models.py`, report §3 | Field table below, `docs/REPORT.md` |
| 2 | 20 | Add / update / delete / search / display / save via CSV or JSON | `task_manager.py`, `storage.py`, `cli.py` | `output/traces/04_validation_and_add.txt`, `data/sample_tasks.csv` |
| 3 | 20 | Pandas analysis, summaries, labelled charts, insights | `analytics.py`, `charts.py` | `output/charts/*.png`, `output/reports/latest_report.md` |
| 4 | 20 | Valid / invalid / boundary tests, exception handling | `tests/` (110 tests), `exceptions.py`, `validators.py` | `docs/TEST_PLAN.md`, `python -m pytest` |
| 5 | 20 | Final report, documentation, screenshots, demonstration | `README.md`, `docs/REPORT.md`, `docs/screenshots/`, `--demo` | Demo trace + nine screenshots |

---

## 3. Quick start

Requirements: **Python 3.10+** (built and tested on 3.12.10), plus `pandas`
and `matplotlib`.

```bash
# 1. Install dependencies
python -m pip install -r requirements.txt

# 2. Open the application
python main.py

# 3. Or run the scripted demonstration (recommended for evaluation)
python main.py --demo
```

The repository already contains the sample dataset in `data/tasks.json`, so the
menus and analytics work immediately.

### Command line options

| Command | Purpose |
| --- | --- |
| `python main.py` | Interactive menu |
| `python main.py --demo` | Scripted walkthrough of all five phases |
| `python main.py --seed` | Create the deterministic sample dataset |
| `python main.py --seed --count 60` | Create a smaller sample dataset |
| `python main.py --report` | Regenerate all charts + Markdown/CSV reports |
| `python main.py --reset` | Delete the task store and archive |
| `python main.py --no-color` | Disable ANSI colour |
| `python -m pytest` | Run all 110 automated tests |

---

## 4. Using the application

```
Main menu
  [1] Task management     add, list, search, update, complete, reopen, delete, import, export
  [2] Analytics           summary, insights, category/priority breakdown, weekly trend
  [3] Charts & reports    eight PNG charts, Markdown report, metrics CSV
  [4] Data maintenance    seed, reset, backup, file locations
  [5] Help / about        field rules, scoring formulas, quick guide
```

Example session — adding a task with an invalid title, an invalid category and
an impossible date before succeeding:

```text
Title: ab
  x title: Title must be at least 3 characters (got 2).
Title:
  x title: Title is required and cannot be blank.
Title: Fix the database backup
...
  > Cooking
  x category: 'Cooking' is not a valid category. Choose from: Study, Work, ...
Due date (YYYY-MM-DD): 2026-02-30
  x due_date: '2026-02-30' is not a valid date. Use YYYY-MM-DD ...
Due date (YYYY-MM-DD): 2026-12-18
  [ok] Task T0141 created.
```

Full transcript: [`output/traces/04_validation_and_add.txt`](output/traces/04_validation_and_add.txt)

---

## 5. Data model

Every task has the following fields. Rules are enforced by
`src/trackup/validators.py` and `models.py`.

| Field | Type | Rule |
| --- | --- | --- |
| `task_id` | string | Auto `T0001`…, unique, immutable |
| `title` | string | Required, 3–80 characters, whitespace collapsed |
| `description` | string | Optional, ≤ 300 characters |
| `category` | enum | Study, Work, Personal, Health, Finance, Other |
| `priority` | enum | High, Medium, Low |
| `status` | enum | Pending, In Progress, Completed, Cancelled |
| `created_at` | ISO datetime | Automatic, must not be in the future |
| `due_date` | ISO date | Required, valid calendar date (2000–2100) |
| `completed_at` | ISO datetime or null | Set when status becomes Completed |
| `estimated_minutes` | integer | 5–1440 |
| `actual_minutes` | integer or null | 0–1440, optional |
| `tags` | list of strings | Up to 5 tags, lowercase, `a-z 0-9 - _` |

### Sample record (`data/tasks.json`)

```json
{
  "task_id": "T0001",
  "title": "Summarise the research paper - week 5",
  "description": "",
  "category": "Study",
  "priority": "Low",
  "status": "In Progress",
  "created_at": "2026-09-23T13:10:00",
  "due_date": "2026-10-01",
  "completed_at": null,
  "estimated_minutes": 25,
  "actual_minutes": null,
  "tags": []
}
```

### Sample CSV (`data/sample_tasks.csv`)

```csv
task_id,title,description,category,priority,status,created_at,due_date,completed_at,estimated_minutes,actual_minutes,tags
T0001,Summarise the research paper - week 5,,Study,Low,In Progress,2026-09-23T13:10:00,2026-10-01,,25,,
T0002,Summarise the research paper - week 8,,Study,Medium,Pending,2026-09-23T17:50:00,2026-10-02,,25,,
```

Tags are pipe-separated in CSV (`exam|revision`) so commas inside titles never
break the file.

---

## 6. Business rules

### Smart priority score (0–10)

Used by the "Today's focus" list and the summary screen:

```text
score = priority_weight x 2
      + 3 if overdue
      + 2 if due within 48 hours
      + 1 if in progress
```

Priority weights: High = 3, Medium = 2, Low = 1.
Buckets: **Critical ≥ 8**, **High 6–7**, **Medium 4–5**, **Low ≤ 3**.

### Productivity score (0–100)

```text
40% completion rate
25% on-time completion rate
15% estimate accuracy  (1 - |actual-estimate| / estimate, clipped at 0)
10% weekly consistency (weeks with at least one completion / tracked weeks)
10% high-priority follow-through
```

### Storage safety

* Writes are atomic: data is written to a temporary file, then `os.replace`d.
* The previous good file is copied to `data/backup/tasks_backup.json` before each save.
* If `tasks.json` is corrupted, the loader restores the backup automatically and
  prints a warning; if no backup exists it raises a clear `StorageError`.

---

## 7. Analytics

Computed by `src/trackup/analytics.py` (pandas):

* Totals: total, completed, active, pending, in progress, cancelled, overdue.
* Completion rate (excluding cancelled tasks) and on-time rate.
* Average completion lag in days and current completion streak.
* Estimate accuracy and average estimated vs actual minutes.
* Category and priority breakdowns with per-group completion rates.
* Weekly created-vs-completed timeline and active-week consistency.
* Weekday × hour completion matrix.
* Automatic insight sentences (top category, trend change, overdue warning,
  estimate bias, busiest window, streak).

### Charts produced

| Chart | File |
| --- | --- |
| Weekly completion trend + 4-week moving average | `output/charts/weekly_completions.png` |
| Created vs completed per week | `output/charts/created_vs_completed.png` |
| Category share (donut) | `output/charts/category_distribution.png` |
| Completion rate by category | `output/charts/category_completion_rate.png` |
| Priority mix vs completed | `output/charts/priority_mix.png` |
| Estimated vs actual effort | `output/charts/estimate_vs_actual.png` |
| Weekday × hour heatmap | `output/charts/weekday_hour_heatmap.png` |
| Combined 2×2 dashboard | `output/charts/dashboard.png` |

---

## 8. Results from the sample dataset

`python main.py --report` on the 140-task sample store produces:

| Metric | Value |
| --- | ---: |
| Total tasks | 140 |
| Completed | 105 |
| Active | 28 |
| Cancelled | 7 |
| Overdue (active) | 23 (5 high priority) |
| Completion rate | 78.9% |
| On-time completion rate | 70.5% |
| Average days to complete | 4.29 |
| Estimate accuracy | 71.5% |
| Productivity score | **76.8 / 100** |
| Completion streak | 3 days |

Generated insights include:

* Most completed work comes from **Study** (31 of 105 completions).
* **Finance** tasks finish 91% of the time, compared with 67% for **Other**.
* Completions are **up 21%** over the last four weeks compared with the four
  weeks before (47 vs 39).
* 23 active tasks are overdue, 5 of them high priority.
* Tasks take about **9% longer** than estimated — add buffer time to plans.

Full report: [`output/reports/latest_report.md`](output/reports/latest_report.md)

---

## 9. Screenshots and evidence

These images are rendered from **real captured runs**, not mock-ups. The same
evidence is collected with the results and analysis in the
[23-page illustrated PDF report](docs/TrackUp_Capstone_Report.pdf).

| Main menu and task list |
| --- |
| ![Task list](docs/screenshots/02_task_list.png) |

| Validation and error handling |
| --- |
| ![Validation](docs/screenshots/04_validation_and_add.png) |

| Productivity summary |
| --- |
| ![Summary](docs/screenshots/05_analytics_summary.png) |

| Demo walkthrough (phases 4–5) |
| --- |
| ![Demo](docs/screenshots/09_demo_phases_4_to_5.png) |

All nine screenshots are in [`docs/screenshots/`](docs/screenshots), the raw
transcripts in [`output/traces/`](output/traces), and the charts in
[`output/charts/`](output/charts).

---

## 10. Testing

```bash
python -m pytest
```

> **110 passed** — covering validators, models, storage, task workflows,
> analytics and the CLI itself (via subprocess integration tests).

| Test file | Focus |
| --- | --- |
| `tests/test_validators.py` | Field rules, boundary values, date formats, tags |
| `tests/test_models.py` | Serialisation, overdue logic, smart score, lag |
| `tests/test_storage.py` | JSON round-trip, backup recovery, CSV, archiving |
| `tests/test_manager.py` | CRUD, filters, search, import, seeding, soft delete |
| `tests/test_analytics.py` | Metrics, breakdowns, streaks, empty-state safety |
| `tests/test_cli_integration.py` | Real subprocess runs: menu, add, retry, report, reset |

The 30-case manual test table (input → expected → actual) is in
[`docs/TEST_PLAN.md`](docs/TEST_PLAN.md).

---

## 11. Project structure

```text
.
├── main.py                     # launcher: puts src/ on the path, calls the CLI
├── requirements.txt
├── pytest.ini
├── src/trackup/
│   ├── config.py               # paths, enums, limits, scoring weights
│   ├── exceptions.py           # ValidationError, TaskNotFound, StorageError, ...
│   ├── validators.py           # reusable input validation
│   ├── models.py               # Task dataclass + derived metrics
│   ├── storage.py              # JSON store, atomic writes, backup, CSV
│   ├── task_manager.py         # CRUD, search, import/export, seed data
│   ├── analytics.py            # pandas metrics and insights
│   ├── charts.py               # eight matplotlib charts
│   ├── reports.py              # Markdown/CSV reports, console PNG renderer
│   ├── ui.py                   # tables, colours, prompts
│   ├── logsetup.py             # file logging
│   └── cli.py                  # menus, flows, demo, argparse
├── data/
│   ├── tasks.json              # 140 sample tasks
│   ├── sample_tasks.csv        # CSV export of the sample data
│   └── archived_tasks.json     # created by soft deletes
├── output/
│   ├── charts/                 # 8 PNG charts
│   ├── reports/                # generated Markdown + metrics CSV
│   ├── traces/                 # raw console transcripts
│   └── logs/                   # runtime log (git-ignored)
├── docs/
│   ├── REPORT.md               # full capstone report
│   ├── TEST_PLAN.md            # manual test matrix
│   ├── TrackUp_Capstone_Report.pdf  # illustrated 23-page PDF report
│   └── screenshots/            # rendered console evidence
├── scripts/
│   ├── capture_evidence.py     # regenerates traces + screenshots
│   ├── generate_pdf_report.py  # rebuilds the illustrated PDF report
│   └── generate_sample_data.py # regenerates data/tasks.json + sample CSV
└── tests/                      # 110 pytest cases
```

---

## 12. Error handling and reliability

* Custom exceptions: `ValidationError`, `TaskNotFoundError`,
  `DuplicateTaskError`, `StorageError`.
* Every user-facing failure is caught and printed as a one-line message; the
  application never shows a raw traceback.
* Invalid records loaded from disk are skipped and logged instead of crashing
  the application.
* `Ctrl+C` and end-of-input exit cleanly without losing data.
* All rejected inputs and unexpected exceptions are written to
  `output/logs/trackup.log`.

---

## 13. Regenerating the evidence

```bash
python scripts/generate_sample_data.py 140   # rebuild data/tasks.json + sample CSV
python main.py --report                      # rebuild charts + report
python scripts/capture_evidence.py           # rebuild traces + screenshots
python scripts/generate_pdf_report.py        # rebuild the illustrated PDF
```

The PDF generator uses `reportlab` and Pillow. They are optional build tools;
the application itself still runs with only pandas and matplotlib. Install them
with `python -m pip install reportlab pillow` before regenerating the PDF.

---

## 14. Troubleshooting

| Problem | Fix |
| --- | --- |
| `pip` blocked by policy | Use `python -m pip install -r requirements.txt` |
| Charts fail to open | They are written to `output/charts/`; open the PNG files directly |
| Colour codes appear in a redirected file | Run with `--no-color` or set `NO_COLOR=1` |
| Store corrupted | The app restores the backup automatically; `--reset` starts fresh |
| Wrong working directory | Run every command from the project root |

---

## 15. Documentation

* [Illustrated PDF report](docs/TrackUp_Capstone_Report.pdf) — 23 pages, real screenshots and charts
* [Full capstone report](docs/REPORT.md)
* [Manual test plan](docs/TEST_PLAN.md)
* [Generated productivity report](output/reports/latest_report.md)
* [Raw demo transcript](output/traces/08_demo_full.txt)

---

## 16. License

Released under the MIT License — see [LICENSE](LICENSE).

**Author:** Shambhavi Singh
