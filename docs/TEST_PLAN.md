# Track Up Test Plan

**Version:** 1.0.0  
**Date:** 02 December 2026  
**Author:** Shambhavi Singh

---

## 1. Purpose

This document records how Track Up was tested. It covers both the automated pytest suite and a manual matrix of valid, invalid and boundary cases. The goal is to show that each user action produces the expected result, that invalid input cannot corrupt the store, and that reports can be regenerated from a clean dataset.

---

## 2. Test environment

| Item | Value |
| --- | --- |
| Operating system | Windows 11 (win32) |
| Python | 3.12.10 |
| pandas | 2.3.3 |
| matplotlib | 3.10.0 |
| pytest | 9.2.0 |
| Git | 2.56.1 |
| Working directory | Project root |
| Command | `python -m pytest` |
| Automated result | **110 passed in 15.27s** |

Tests isolate their data with `TRACKUP_DATA_DIR` and `TRACKUP_OUTPUT_DIR`, so they never modify the submitted `data/` or `output/` folders. The CLI integration tests invoke `main.py` as a real subprocess.

---

## 3. Test levels

| Level | Technique | Evidence |
| --- | --- | --- |
| Unit | Validators, model properties, storage helpers, pandas frames | `tests/test_*.py` |
| Integration | TaskManager workflows with a temporary JSON store | `tests/test_manager.py` |
| End-to-end | Real CLI subprocess runs with piped menu input | `tests/test_cli_integration.py` |
| Manual | Scripted console sessions captured to text and PNG | `output/traces/`, `docs/screenshots/` |
| Demo | One scripted run covering all five phases | `output/traces/08_demo_full.txt` |

---

## 4. Automated coverage summary

| Test module | Cases | What it verifies |
| --- | ---: | --- |
| `test_validators.py` | 46 | Title/description/tag limits, controlled values, date formats, leap years, future timestamps, minute boundaries, IDs, yes/no parsing |
| `test_manager.py` | 26 | Sequential IDs, persistence, duplicate IDs, atomic updates, status transitions, filters, sorting, search, focus ranking, CSV import/export, seeding, reset |
| `test_storage.py` | 13 | Empty load, round-trip, schema metadata, backup creation, corrupt-file recovery, corrupt backup, structure validation, CSV errors, archive, reset |
| `test_analytics.py` | 11 | Headline metrics, breakdowns, weekly totals, heatmap shape, estimate pairs, overdue ordering, streak, insights, empty state, dtypes |
| `test_models.py` | 9 | Dictionary round-trip, missing fields, contextual errors, overdue flags, completion lag, on-time flag, smart score, CSV row |
| `test_cli_integration.py` | 5 | Menu exit, add through prompts, invalid-title retry, seed plus report generation, reset |
| **Total** | **110** | **All passing** |

---

## 5. Manual test matrix

“Actual result” values were observed in the captured traces or automated runs listed in the evidence column.

| # | Area | Input / action | Expected result | Actual result | Evidence | Status |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Add | Valid title, Study, High, future due date, 45 min | Task created with next ID and printed detail | `T0141`-style ID created and shown | `04_validation_and_add.txt` | Pass |
| 2 | Add | Blank title | Rejected with required-field message | Rejected: `title: Title is required...` | `04_validation_and_add.txt` | Pass |
| 3 | Add | Two-character title `ab` | Rejected because minimum is 3 | Rejected: `at least 3 characters (got 2)` | `04_validation_and_add.txt` | Pass |
| 4 | Add | 81-character title | Rejected because maximum is 80 | Rejected: `at most 80 characters` | `test_validators.py` | Pass |
| 5 | Add | 80-character title | Accepted exactly at boundary | Accepted and normalised | `test_validators.py` | Pass |
| 6 | Add | Category `Cooking` | Rejected with allowed list | Rejected, listed Study/Work/... | `04_validation_and_add.txt` | Pass |
| 7 | Add | Priority `Urgent` | Rejected with allowed list | Rejected, listed High/Medium/Low | `04_validation_and_add.txt` | Pass |
| 8 | Add | Due date `2026-02-30` | Rejected as impossible date | Rejected: not a valid date | `04_validation_and_add.txt` | Pass |
| 9 | Add | Due date `2026-12-18` | Accepted and stored as ISO date | Accepted | `04_validation_and_add.txt` | Pass |
| 10 | Add | Estimate `5000` | Rejected, maximum 1440 | Rejected with range message | `04_validation_and_add.txt` | Pass |
| 11 | Add | Estimate `5` | Accepted at lower boundary | Accepted | `test_validators.py` | Pass |
| 12 | Add | Estimate `1440` | Accepted at upper boundary | Accepted | `test_validators.py` | Pass |
| 13 | Add | Estimate `4` | Rejected below boundary | Rejected with range message | `test_validators.py` | Pass |
| 14 | Add | Six tags `a,b,c,d,e,f` | Rejected, maximum five | Rejected: `at most 5 tags` | `test_validators.py` | Pass |
| 15 | Add | Explicit duplicate ID `T0500` | Rejected as duplicate | `DuplicateTaskError` raised | `test_manager.py` | Pass |
| 16 | Lookup | Unknown ID `T9999` | Clear not-found error | Rejected with suggestion to list tasks | `08_demo_full.txt` | Pass |
| 17 | List | Status filter `Pending`, sort `Due date` | Pending tasks in ascending due-date order | Table printed in expected order | `02_task_list.txt` | Pass |
| 18 | Search | Keyword `exam` | Matches title, tag, ID or description | Matching tasks listed | `03_search.txt` | Pass |
| 19 | Search | Keyword with no match | Empty-state message, no crash | `No tasks matched ...` | `03_search.txt` | Pass |
| 20 | Update | Estimate `90 -> 120`, due date shifted five days | Both fields updated and persisted | Updated values printed | `08_demo_full.txt` | Pass |
| 21 | Update | Invalid `title=ab` plus valid `priority=High` | Whole update rejected, original kept | Original title retained | `test_manager.py` | Pass |
| 22 | Complete | Actual minutes `95` | Status Completed, timestamp set | Completed with 95 actual minutes | `08_demo_full.txt` | Pass |
| 23 | Complete | Complete the same task twice | Rejected with `already completed` | Rejected | `test_manager.py` | Pass |
| 24 | Reopen | Reopen a completed task | Status returns to Pending, timestamps cleared | Pending, `completed_at=None` | `test_manager.py` | Pass |
| 25 | Delete | Delete a task with default option | Removed from store and appended to archive | Archive contains the task ID | `test_manager.py` | Pass |
| 26 | CSV import | One valid row + one bad-category row | One imported, bad row reported with line number | 1 added, line 3 rejected | `test_manager.py` | Pass |
| 27 | CSV export | Export 140 tasks | CSV written with all required headers | `data/sample_tasks.csv` generated with 140 rows | `data/sample_tasks.csv` | Pass |
| 28 | Storage | Corrupt `tasks.json`, valid backup present | Backup restored, warning shown | Recovered 1 record and rewrote primary | `test_storage.py` | Pass |
| 29 | Analytics | Empty store | Zero metrics and friendly insight, no exception | All headline values 0, one insight returned | `test_analytics.py` | Pass |
| 30 | Report | Generate all outputs after seed | 8 PNG charts, Markdown and metrics CSV | 8 charts + 3 report files printed | `07_report_generation.txt` | Pass |

---

## 6. Defect handling

No open defects remain. During development the following issues were found and fixed:

1. Piped input was invisible in captured traces — prompts now echo answers when stdin is not a TTY.
2. Long generated titles repeated with `(2)`, `(3)` suffixes — the seed generator now appends `- week N`.
3. Unknown CLI update fields were rejected by the model with a confusing message — `TaskManager` now reports a clear `Cannot update field(s)` error.
4. A stored `category=Cooking` record could violate analytics — loader validation now skips and logs it with record context.

---

## 7. Reproducing the tests

```bash
python -m pip install -r requirements.txt
python -m pytest
python main.py --demo
python scripts/capture_evidence.py
```

Expected final line from pytest: `110 passed`. The demo should exit with code `0`, show six `REJECTED` lines in Phase 4, and print eight chart paths plus three report paths in Phase 5.
