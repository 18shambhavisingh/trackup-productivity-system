# Track Up — Capstone Project Report

**Integrated Productivity Management System**

**Author:** Shambhavi Singh  
**Version:** 1.0.0  
**Date:** 02 December 2026  
**Repository:** `18shambhavisingh/trackup-productivity-system`
**Illustrated PDF:** [`TrackUp_Capstone_Report.pdf`](TrackUp_Capstone_Report.pdf)

---

## Abstract

Track Up is a single, runnable Python application that manages personal and academic work from creation to reflection. It combines a validated task manager, durable JSON/CSV storage, pandas-based productivity analysis, labelled matplotlib visualisations, automated tests and generated evidence. The project was built to satisfy all five phases of the capstone rubric with one integrated system rather than a collection of disconnected scripts.

The application stores 12 fields per task, enforces controlled vocabularies and numeric boundaries through a shared validator module, and derives a 0–10 smart priority score for daily focus. Productivity is measured with a documented 0–100 score that blends completion, punctuality, estimate accuracy, weekly consistency and high-priority follow-through. On the supplied 140-task sample dataset, Track Up reports a **76.8/100** productivity score, **78.9%** completion rate and **70.5%** on-time rate. All **110** automated tests pass, and the repository includes raw console traces, rendered screenshots, charts and a generated Markdown report.

---

## 1. Introduction

### 1.1 Problem statement

Task lists are easy to start and difficult to learn from. A useful productivity tool must do more than record titles: it must preserve enough context to answer questions such as:

* Which work is urgent right now?
* Which categories or priorities are consistently left unfinished?
* Are estimates realistic?
* Is completion improving from week to week?
* What evidence can a reviewer inspect to confirm that the system behaves correctly?

Track Up addresses these questions in one console application. It deliberately uses only the Python standard library plus `pandas`, `matplotlib` and `pytest`, so it remains easy to install and evaluate.

### 1.2 Objectives

1. Design a task model with meaningful fields, controlled categories, priorities and statuses.
2. Implement add, update, delete, search, list, complete and reopen workflows.
3. Store records safely in JSON and support CSV import/export.
4. Analyse the stored history with pandas and produce clear insights.
5. Generate labelled charts and a self-contained Markdown report.
6. Demonstrate valid, invalid and boundary handling through automated tests and captured runs.
7. Package the source, documentation, sample records and evidence in a public GitHub repository.

### 1.3 Scope

The system is a local, single-user console application. It does not implement accounts, networking, cloud sync or a graphical desktop interface. These omissions keep the focus on the rubric: data modelling, file handling, analysis, testing and reporting.

---

## 2. Methodology

Development followed the five rubric phases. Each phase produced modules that the next phase consumed:

```
Phase 1  Design -> config, exceptions, validators, Task model
              |
Phase 2  Storage + CRUD -> JsonTaskStore, TaskManager, JSON/CSV sample data
              |
Phase 3  Analysis -> pandas analyzer, matplotlib charts, Markdown/CSV report
              |
Phase 4  Interface + quality -> CLI, UI helpers, logging, 110 pytest cases
              |
Phase 5  Evidence -> demo, traces, screenshots, README, this report, GitHub
```

The design principle was **one source of truth**: `data/tasks.json` is authoritative. Every mutation passes through `TaskManager`, which validates first and writes through to storage afterwards. Analytics never mutate the store; they build a pandas DataFrame from the in-memory task list.

---

## 3. Phase 1 — Design and Planning

### 3.1 Architecture

```
                       +-------------------+
                       |   main.py         |
                       | launcher / path   |
                       +---------+---------+
                                 |
                       +---------v---------+
                       |     cli.py        |
                       | menus, argparse   |
                       +----+--------+-----+
                            |        |
             +--------------v+   +---v--------------+
             | task_manager.py|   | ProductivityAnalyzer |
             | CRUD, filters  |   | pandas metrics   |
             +------+---------+   +---+--------------+
                    |                |
       +------------v---------+  +---v------------+  +----------------+
       | models.py / Task     |  | charts.py      |  | reports.py     |
       | validators.py        |  | 8 PNG charts   |  | MD + CSV + PNG |
       +------------+---------+  +---------------+  +----------------+
                    |
       +------------v---------+
       | storage.py            |
       | atomic JSON + backup  |
       | CSV read/write        |
       +-----------------------+
```

### 3.2 Task data model

`Task` is a dataclass in `src/trackup/models.py`. It stores both raw fields and derived properties.

| Field | Type | Rule / purpose |
| --- | --- | --- |
| `task_id` | `str` | `T0001` style, unique, immutable, assigned automatically |
| `title` | `str` | Required, 3–80 characters, whitespace collapsed |
| `description` | `str` | Optional, maximum 300 characters |
| `category` | `str` | Study, Work, Personal, Health, Finance, Other |
| `priority` | `str` | High, Medium, Low |
| `status` | `str` | Pending, In Progress, Completed, Cancelled |
| `created_at` | `datetime` | Automatic, no future timestamp |
| `due_date` | `date` | Required valid calendar date, years 2000–2100 |
| `completed_at` | `datetime or None` | Set when the task becomes Completed |
| `estimated_minutes` | `int` | 5–1440 minutes |
| `actual_minutes` | `int or None` | 0–1440 minutes, optional |
| `tags` | `list[str]` | Up to five lowercase tags using letters, digits, `-` and `_` |

Derived properties include `is_overdue`, `days_until_due()`, `completion_lag_days`, `was_on_time`, `smart_score` and `smart_bucket`.

**Example stored record**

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

### 3.3 Smart priority score

The score ranks active work for the **Today's focus** list and is capped at 10:

```
score = priority_weight * 2
      + 3 if the task is overdue
      + 2 if it is due within 48 hours
      + 1 if its status is In Progress

priority_weight: High = 3, Medium = 2, Low = 1
buckets: Critical >= 8, High 6-7, Medium 4-5, Low <= 3
```

A high-priority task that is overdue and in progress reaches 10 and is shown as **Critical**. Completed and cancelled tasks receive no urgency bonus.

### 3.4 Output format

The application produces four classes of output:

1. Console tables and messages with optional ANSI colour.
2. `output/reports/*.md` — a human-readable productivity report.
3. `output/reports/metrics.csv` — a flat metric export.
4. `output/charts/*.png` — eight labelled visualisations.

---

## 4. Phase 2 — Task Management and File Storage

### 4.1 Storage design

`JsonTaskStore` in `src/trackup/storage.py` implements the persistence layer.

* **System of record:** `data/tasks.json` with a schema version, save timestamp and task count.
* **Atomic writes:** each save writes a temporary file and then replaces the target with `os.replace()`, preventing half-written files.
* **Rotating backup:** the previous good file is copied to `data/backup/tasks_backup.json` before a new save.
* **Automatic recovery:** if the primary file is unreadable but the backup is valid, the backup is restored and the user is warned.
* **Soft delete:** deleted tasks are appended to `data/archived_tasks.json` unless a hard delete is requested.
* **CSV bridge:** `write_csv()` and `read_csv()` support portable import/export. Tags are pipe-separated so titles can safely contain commas.

### 4.2 Task workflows

`TaskManager` is the only class that mutates the collection. It provides:

| Operation | Method | Behaviour |
| --- | --- | --- |
| Add | `add_task()` | Validates, assigns the next ID, appends, writes JSON |
| Read | `get_task()`, `list_tasks()` | Lookup by ID; filter by status/category/priority/overdue; six sort modes |
| Update | `update_task()` | Validates changes first; rejects unknown fields; updates timestamps consistently |
| Complete | `complete_task()` | Sets `Completed`, `completed_at` and optional actual minutes |
| Reopen | `reopen_task()` | Returns a completed task to `Pending` and clears completion data |
| Delete | `delete_task()` | Removes from active store and archives by default |
| Search | `search_tasks()` | Case-insensitive match on ID, title, description and tags |
| Import/export | `import_csv()`, `export_csv()` | Keeps valid CSV rows and reports rejected line numbers |
| Seed | `seed_demo()` | Creates deterministic sample tasks relative to the current date |

Updates are atomic at the object level: values are validated into a temporary dictionary before any attribute is changed. If a validator raises, the original task remains untouched.

### 4.3 Sample dataset

`python main.py --seed` generates 140 tasks with random seed `2026` across approximately ten weeks. The generator uses category-specific title and tag pools and produces a controlled mix of statuses, estimates, actual minutes and due dates so that charts and insights are meaningful. Tests use the same generator with smaller counts and isolated folders, and confirm deterministic output.

Current sample results:

| Measure | Value |
| --- | ---: |
| Tasks | 140 |
| Completed | 105 |
| Active | 28 |
| Cancelled | 7 |
| Categories | 6 |
| Completion rate | 78.9% |

---

## 5. Phase 3 — Analysis and Visualisation

### 5.1 Pandas analysis

`src/trackup/analytics.py` converts tasks into a typed DataFrame and exposes reusable frames and metrics.

**Computed frames**

* `df` — one row per task with datetime dtypes and pipe-separated tags.
* `category_breakdown()` — total, completed, active, overdue and completion rate per category.
* `priority_breakdown()` — the same measures in High → Medium → Low order.
* `weekly_activity()` — created and completed counts by Monday-starting week.
* `weekday_hour_matrix()` — 7×24 completion heatmap matrix.
* `estimate_vs_actual()` — estimate/actual pairs for completed tasks.
* `overdue_frame()` — active overdue tasks sorted by days late.
* `top_priority_frame()` — five active tasks ranked by priority and due date.

**Headline metrics**

* Totals by status and overdue counts, including overdue high-priority count.
* Completion rate excluding cancelled tasks.
* On-time completion rate and average completion lag in days.
* Estimate accuracy: mean of `1 - |actual - estimate| / estimate`, clipped at zero.
* Weekly consistency: weeks with completions divided by tracked weeks.
* Current streak: consecutive days ending today or yesterday with at least one completion.
* Busiest category, weekday and completion hour.

All calculations are empty-state safe: a new store returns zeros rather than raising.

### 5.2 Productivity score

```
productivity score = 100 x (
    0.40 x completion rate
  + 0.25 x on-time rate
  + 0.15 x estimate accuracy
  + 0.10 x weekly consistency
  + 0.10 x high-priority follow-through
)
```

High-priority follow-through is the proportion of High tasks that are completed; if no High tasks exist, the overall completion rate is used. The score is displayed in the main menu, summary screen and generated report.

### 5.3 Generated insights

`insights()` returns at most eight human-readable sentences derived from the metrics. For the committed sample dataset the report states:

* Most completed work comes from **Study**: 31 of 105 completions.
* **Finance** tasks finish 91% of the time, compared with 67% for **Other**.
* Completions are **up 21%** over the last four weeks compared with the four weeks before (47 vs 39).
* 23 active tasks are overdue, 5 of them high priority.
* 70% of completed tasks met their due date and the average finish took 4.3 days.
* Tasks take about **9% longer** than estimated — add buffer time to plans.
* Most completions happen on **Sunday around 16:00**.
* The current completion streak is **3 days**.

### 5.4 Charts

`src/trackup/charts.py` uses Matplotlib's `Agg` backend, so rendering works without a display. Every chart has a descriptive title, axis labels, a legend where needed and an empty-state message.

| # | Chart | Purpose |
| ---: | --- | --- |
| 1 | `weekly_completions.png` | Weekly completions with a four-week moving average |
| 2 | `created_vs_completed.png` | Created versus completed counts per week |
| 3 | `category_distribution.png` | Donut chart of task share by category |
| 4 | `category_completion_rate.png` | Completion rate by category with an attention threshold |
| 5 | `priority_mix.png` | Priority totals versus completed totals |
| 6 | `estimate_vs_actual.png` | Scatter plot against the perfect-estimate line |
| 7 | `weekday_hour_heatmap.png` | Completion density by weekday and hour |
| 8 | `dashboard.png` | Combined 2×2 summary panel |

The dashboard chart used as the README banner is reproduced below.

![Track Up dashboard](../output/charts/dashboard.png)

### 5.5 Report generation

`src/trackup/reports.py` writes a dated Markdown file and a stable `latest_report.md`. It embeds relative links to all eight charts, includes the executive summary, metric table, breakdowns, weekly activity, overdue list and visual analysis. `metrics.csv` provides the same headline values in machine-readable form.

---

## 6. Phase 4 — Testing and Exception Handling

### 6.1 Exception hierarchy

```
TrackUpError
├── ValidationError        user input fails a business rule
├── TaskNotFoundError      no task matches the supplied ID
├── DuplicateTaskError     task ID already exists
└── StorageError           file missing, corrupt or structurally invalid
```

`ValidationError` carries an optional field name so the CLI can print messages such as `title: Title must be at least 3 characters (got 2).` Expected errors are caught at the menu boundary and shown as one-line messages; raw tracebacks are never shown to the user.

### 6.2 Logging and recovery

`src/trackup/logsetup.py` writes timestamped records to `output/logs/trackup.log`. The log captures rejected CSV rows, invalid stored records, updates, deletes and unexpected exceptions. Tests redirect both `TRACKUP_DATA_DIR` and `TRACKUP_OUTPUT_DIR` to temporary folders, so running the suite never damages the submitted sample data.

### 6.3 Automated test coverage

`python -m pytest` collected **110 tests**, all passing.

| File | Cases | Coverage focus |
| --- | ---: | --- |
| `tests/test_validators.py` | 46 | Field rules, controlled vocabularies, date formats, leap years, boundaries, tags, identifiers |
| `tests/test_manager.py` | 26 | CRUD, atomic updates, filters, sorting, search, CSV import/export, seeding, soft delete |
| `tests/test_storage.py` | 13 | JSON round-trip, schema metadata, backup recovery, corrupt files, CSV protection, archive/reset |
| `tests/test_analytics.py` | 11 | Metrics, breakdowns, weekly frames, heatmap shape, streaks, insights, empty state |
| `tests/test_models.py` | 9 | Serialisation, overdue logic, completion lag, on-time flag, smart score, CSV row |
| `tests/test_cli_integration.py` | 5 | Real subprocess runs: exit, add task, invalid retry, seed+report, reset |

Representative boundary checks include 2-, 3- and 80-character titles, an 81-character title, estimate values 4/5/1440/1441, `2024-02-29` versus `2023-02-29`, six tags, unknown IDs and corrupted JSON with and without a usable backup.

### 6.4 Manual verification

A 30-case manual matrix with inputs, expected results and observed results is provided in [`TEST_PLAN.md`](TEST_PLAN.md). The captured validation trace demonstrates an invalid title, invalid category, invalid priority, impossible date and out-of-range estimate being rejected before a valid task is created.

![Validation and error handling](../docs/screenshots/04_validation_and_add.png)

---

## 7. Phase 5 — Demonstration and Evidence

### 7.1 Scripted demo

`python main.py --demo` walks through all five phases in one run:

1. Prints the design decisions and storage/scoring rules.
2. Adds, updates, completes and searches a demo task, then lists today's focus.
3. Prints the pandas summary and generated insights.
4. Attempts six invalid operations and shows each one rejected without changing the task count.
5. Regenerates all charts and reports and prints their paths.

Full transcript: [`output/traces/08_demo_full.txt`](../output/traces/08_demo_full.txt)

### 7.2 Captured evidence

`scripts/capture_evidence.py` runs the real application with piped input and stores:

* **Raw transcripts** — `output/traces/*.txt` (help, task list, search, validation, analytics, report, demo).
* **Rendered console images** — `docs/screenshots/*.png`, generated from those transcripts with `render_console_png()`.
* **Charts** — `output/charts/*.png`.
* **Reports** — `output/reports/latest_report.md`, dated report and `metrics.csv`.

No screenshot is a hand-written mock-up: each image corresponds to a saved trace produced by an actual subprocess run.

| Evidence | File |
| --- | --- |
| Main menu and task list | [`02_task_list.png`](screenshots/02_task_list.png) |
| Search results | [`03_search.png`](screenshots/03_search.png) |
| Validation and add workflow | [`04_validation_and_add.png`](screenshots/04_validation_and_add.png) |
| Productivity summary | [`05_analytics_summary.png`](screenshots/05_analytics_summary.png) |
| Insights and breakdowns | [`06_analytics_insights.png`](screenshots/06_analytics_insights.png) |
| Report generation | [`07_report_generation.png`](screenshots/07_report_generation.png) |
| Demo phases 1–3 | [`08_demo_phases_1_to_3.png`](screenshots/08_demo_phases_1_to_3.png) |
| Demo phases 4–5 | [`09_demo_phases_4_to_5.png`](screenshots/09_demo_phases_4_to_5.png) |

---

## 8. Results

### 8.1 Sample metrics

| Metric | Value |
| --- | ---: |
| Total tasks | 140 |
| Completed | 105 |
| Active | 28 |
| Cancelled | 7 |
| Overdue active tasks | 23 (5 high priority) |
| Completion rate | 78.9% |
| On-time rate | 70.5% |
| Average completion time | 4.29 days |
| Estimate accuracy | 71.5% |
| Weekly consistency | 10 / 11 active weeks |
| Productivity score | **76.8 / 100** |
| Current streak | 3 days |

### 8.2 Category performance

| Category | Total | Completed | Active | Overdue | Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Study | 43 | 31 | 10 | 9 | 72.1% |
| Work | 38 | 27 | 9 | 6 | 71.1% |
| Personal | 21 | 17 | 4 | 3 | 81.0% |
| Health | 15 | 12 | 2 | 2 | 80.0% |
| Finance | 11 | 10 | 0 | 0 | 90.9% |
| Other | 12 | 8 | 3 | 3 | 66.7% |

### 8.3 Interpretation

The dataset shows a healthy completion rate but a punctuality gap: about three in ten completed tasks missed their due date, and 23 active tasks are already overdue. Estimate accuracy of 71.5% with a roughly 9% average overrun suggests that adding a small buffer to plans would improve both punctuality and the score. Study carries the largest share of work, while Finance has the best completion rate and Other the weakest. The most recent four weeks improved on the previous four, indicating a positive trend.

---

## 9. Rubric mapping

| Phase | Rubric expectation | Project artefact | Result |
| --- | --- | --- | --- |
| 1 (20) | Task design, fields, rules, output format | `config.py`, `models.py`, §3 of this report | 12 fields, 6 categories, 3 priorities, 4 statuses, documented formulas |
| 2 (20) | Add/update/delete/search/display/save | `task_manager.py`, `storage.py`, `cli.py`, sample JSON/CSV | All workflows implemented and traced |
| 3 (20) | Pandas analysis and labelled charts | `analytics.py`, `charts.py`, generated report | 8 charts, 5 weighted metrics, 8 insight sentences |
| 4 (20) | Tests and exception handling | `tests/`, `exceptions.py`, `logsetup.py`, `TEST_PLAN.md` | 110 automated tests + 30 manual cases, all passing |
| 5 (20) | Final report, evidence, demonstration | README, this report, demo trace, screenshots, GitHub repo | Complete documentation and reproducible evidence |

---

## 10. Conclusion

Track Up meets the capstone objective of an integrated, testable productivity system. The strongest aspects are the single validation path shared by CLI, JSON and CSV inputs; defensive storage with backup recovery; a documented scoring model; and evidence that can be regenerated from a clean checkout. The sample run produced meaningful, explainable insights rather than decorative charts.

Future improvements could include recurring tasks, a calendar view, web authentication, database storage and a desktop or browser interface. These would extend the same core architecture without changing the data model or scoring rules.

---

## Appendix A — Commands

```bash
python -m pip install -r requirements.txt
python main.py                         # interactive menu
python main.py --demo                  # scripted five-phase walkthrough
python main.py --seed --count 140      # regenerate sample tasks
python main.py --report                # regenerate charts and reports
python scripts/generate_sample_data.py # regenerate data and sample CSV
python scripts/capture_evidence.py     # regenerate traces and screenshots
python scripts/generate_pdf_report.py  # rebuild the illustrated PDF report
python -m pytest                       # run all 110 tests
```

The PDF generator needs the optional build packages `reportlab` and Pillow.
The application runtime itself needs only pandas and matplotlib.

## Appendix B — Deliverables checklist

* [x] Source code under `src/trackup/` and root `main.py`
* [x] Requirements file and pytest configuration
* [x] 140 sample records in JSON and CSV
* [x] Eight labelled chart PNGs and combined dashboard
* [x] Generated Markdown report and metrics CSV
* [x] Raw console traces and nine screenshot PNGs
* [x] Illustrated 23-page PDF report with the real screenshots and all charts
* [x] 110 automated tests and 30-row manual test plan
* [x] README, formal report and MIT licence
* [x] Public GitHub repository with five phase-labelled commits
