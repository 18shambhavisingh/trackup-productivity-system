# Track Up — Capstone Project Report

**Productivity Management System Using Python**

**Author:** Shambhavi Singh  
**Course:** BCA — 1st Year, 1st Semester  
**Date:** December 2026  
**Repository:** `18shambhavisingh/trackup-productivity-system`  
**Illustrated PDF:** [`TrackUp_Capstone_Report.pdf`](TrackUp_Capstone_Report.pdf)

---

## Abstract

Track Up is a menu-driven Python application that helps a student manage daily
tasks and understand how productive they are. The user can add tasks with a
category, priority and due date, update or delete them, search for a task, view
a productivity report and generate charts. All records are saved in a JSON
file, so the data remains available after the program is closed.

The project uses beginner-level Python concepts: variables, lists, dictionaries,
conditions, loops, functions, file handling and exception handling. Pandas is
used for the productivity calculations and matplotlib for the four required
charts. The sample file contains 15 student tasks, and 46 automated tests check
the main behaviour.

---

## 1. Introduction

### 1.1 Problem statement

A normal to-do list only shows what has to be done. It does not help the user
understand how much work is finished, which category takes the most time, or
which priority level is being neglected. Track Up solves this by combining a
simple task manager with a productivity report and charts.

### 1.2 Objectives

1. Store task details such as title, description, category, priority, due date
   and status.
2. Provide add, view, update, delete and search operations.
3. Save the task list in a JSON file using file handling.
4. Use pandas to calculate totals, completion percentage and category/priority
   counts.
5. Use matplotlib to draw the four charts required by the project brief.
6. Handle invalid dates, invalid menu choices, missing files and damaged
   records with clear messages.

### 1.3 Scope

The application is a local, single-user console program. It does not use
accounts, networking, cloud storage or a graphical interface. This keeps the
project focused on the Python topics covered in the first semester.

---

## 2. Phase 1 — Planning

### 2.1 Task fields

Each task is stored as a dictionary with the following fields:

| Field | Meaning | Allowed values |
| --- | --- | --- |
| `task_id` | Unique ID created automatically | `T001`, `T002`, ... |
| `title` | Short name of the task | 3–80 characters |
| `description` | Extra details | Any text (optional) |
| `category` | Type of work | Academic, Personal, Project, Health, Other |
| `priority` | How important the task is | High, Medium, Low |
| `due_date` | Date by which it should be finished | `YYYY-MM-DD` |
| `status` | Current state | Pending, In Progress, Completed |
| `created_at` | Date and time the task was added | Set automatically |
| `completed_at` | Date and time the task was completed | Set automatically |

### 2.2 Menu design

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
```

The menu is repeated after every operation until the user chooses option 8.
Invalid choices show a message and display the menu again.

---

## 3. Phase 2 — Implementation

### 3.1 Project structure

```text
trackup-productivity-system/
├── main.py                 starts the program
├── trackup/
│   ├── config.py           categories, priorities and file paths
│   ├── storage.py          reads and writes tasks.json
│   ├── manager.py          add, update, delete, search and validation
│   ├── analytics.py        pandas calculations
│   ├── charts.py           four matplotlib charts
│   ├── reports.py          text report and console screenshots
│   └── app.py              the menu and user input
├── data/tasks.json         saved task records
├── output/charts/          generated chart images
├── output/reports/         generated report
├── docs/                   report, test plan and screenshots
└── tests/                  46 automated tests
```

Each module has one clear job. `storage.py` only deals with the file,
`manager.py` only deals with tasks, and `app.py` only deals with the menu and
user input. This makes the program easier to read and test.

### 3.2 Saving the tasks

The complete list of tasks is saved as a JSON array:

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

The file is written after every add, update or delete. If the file does not
exist, the program starts with an empty list. If the file contains damaged
JSON, a friendly `StorageError` message is shown instead of a traceback.

### 3.3 Task operations

| Operation | What the program does |
| --- | --- |
| Add | Checks the input, creates the next ID and saves the task. |
| View | Shows every task in a table, sorted by due date. |
| Update | Changes one field of a task and saves the file. |
| Delete | Asks for confirmation, removes the task and saves the file. |
| Search | Finds the keyword in the ID, title, description or category. |
| Report | Calculates the productivity numbers with pandas. |
| Charts | Draws four charts and writes a Markdown report. |

### 3.4 Exception handling

| Problem | How it is handled |
| --- | --- |
| Invalid date | A message asks the user to use `YYYY-MM-DD`. |
| Wrong category or priority | Only the listed choices are accepted. |
| Invalid menu choice | The menu is shown again with an error message. |
| Task file missing | The program starts with an empty task list. |
| Damaged JSON file | A `StorageError` message is shown instead of a crash. |
| Incorrect record | The bad record is skipped and the rest still load. |
| Unknown task ID | A `TaskNotFoundError` message is printed. |

---

## 4. Phase 3 — Analysis and Charts

### 4.1 Pandas analysis

The analytics module converts the task list into a pandas DataFrame. It then
calculates:

* total tasks;
* completed, pending and in-progress tasks;
* overdue tasks;
* completion percentage;
* number of tasks in each category;
* number of tasks in each priority level;
* completed tasks over time.

### 4.2 Results

| Metric | Value |
| --- | ---: |
| Total tasks | 15 |
| Completed tasks | 8 |
| Pending tasks | 5 |
| In-progress tasks | 2 |
| Overdue tasks | 1 |
| Completion rate | 53.3% |

### 4.3 Category-wise tasks

| Category | Tasks | Completed |
| --- | ---: | ---: |
| Academic | 6 | 4 |
| Personal | 3 | 1 |
| Project | 3 | 0 |
| Health | 2 | 2 |
| Other | 1 | 1 |

### 4.4 Priority-wise tasks

| Priority | Tasks | Completed |
| --- | ---: | ---: |
| High | 4 | 2 |
| Medium | 6 | 4 |
| Low | 5 | 2 |

### 4.5 Charts

Matplotlib uses the Agg backend so charts can be saved as PNG files without
opening a window. Every chart has a title, axis labels and a legend where
needed.

| Completed vs pending | Tasks by category |
| --- | --- |
| ![Status pie](../output/charts/status_pie.png) | ![Category bar](../output/charts/category_tasks.png) |

| Tasks by priority | Completion over time |
| --- | --- |
| ![Priority bar](../output/charts/priority_tasks.png) | ![Completion line](../output/charts/completion_over_time.png) |

The pie chart shows the share of completed, pending and in-progress tasks. The
category and priority charts show where the work is concentrated. The line
chart shows how the number of completed tasks grows over time.

---

## 5. Phase 4 — Testing and Errors

### 5.1 Automated tests

```bash
python -m pytest
```

**46 tests pass.** The test files are:

| Test file | What it checks | Cases |
| --- | --- | ---: |
| `tests/test_storage.py` | Save, load, missing file, damaged JSON, bad records | 5 |
| `tests/test_manager.py` | Validation, add, update, delete, search and sorting | 22 |
| `tests/test_analytics.py` | Totals, completion rate, category and priority counts | 8 |
| `tests/test_charts.py` | All four charts are created, including empty data | 2 |
| `tests/test_reports.py` | Text report, Markdown report and screenshot image | 3 |
| `tests/test_app.py` | Real menu sessions through the command line | 6 |

### 5.2 Manual test cases

The 10 manual cases are listed in [`TEST_PLAN.md`](TEST_PLAN.md). They include
a title that is too short, an impossible date, a wrong priority, an invalid
menu choice, updating a status, deleting a task, searching, generating charts
and opening a damaged task file.

![Validation and error handling](screenshots/03_add_task_validation.png)

*Figure 1: Invalid title, category, priority and date are rejected before the
task is saved.*

---

## 6. Phase 5 — Results and Evidence

### 6.1 Sample results

The sample file contains fifteen student tasks. The same information is printed
by option 6 of the menu.

| Result | Value |
| --- | ---: |
| Total tasks | 15 |
| Completed | 8 |
| Pending | 5 |
| In progress | 2 |
| Overdue | 1 |
| Completion rate | 53.3% |
| Most used category | Academic |

### 6.2 Screenshots

The screenshots come from real runs of the program. The raw console text is
also saved in `output/traces` so the evidence can be checked.

| Main menu | View all tasks |
| --- | --- |
| ![Main menu](screenshots/01_main_menu.png) | ![Task list](screenshots/02_view_tasks.png) |

| Productivity report | Generate charts |
| --- | --- |
| ![Report](screenshots/06_report.png) | ![Charts](screenshots/07_charts.png) |

---

## 7. Conclusion

Track Up meets the six features described in the project brief. It manages
tasks, saves them in a JSON file, analyses them with pandas and draws the four
required charts with matplotlib. Invalid input is handled with clear messages
instead of tracebacks, and 46 automated tests check the main behaviour.

The project is intentionally small so that every part can be explained during
the demonstration. Future improvements could include a graphical interface,
recurring tasks, reminders and a database instead of a JSON file.

---

## Appendix — Commands

```bash
python -m pip install -r requirements.txt
python main.py

python -m pytest

# optional: rebuild the sample data, evidence and PDF
python scripts/generate_sample_data.py
python scripts/capture_evidence.py
python scripts/generate_pdf_report.py
```

The application needs only pandas and matplotlib. The PDF generator also uses
reportlab and Pillow.
