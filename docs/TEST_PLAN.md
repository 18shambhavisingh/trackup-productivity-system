# Track Up — Manual Test Plan

The following cases were tested by running `python main.py` and typing the
input shown below. The automated tests in `tests/` cover the same behaviour.

| # | Test | Input | Expected result | Result |
| ---: | --- | --- | --- | --- |
| 1 | Add a valid task | Menu 1, title `Finish report`, category 1, priority 2, date `2026-12-30`, status 1 | Task is saved with the next ID | Pass |
| 2 | Title too short | Title `ab` | Message: title must be at least 3 characters | Pass |
| 3 | Impossible date | Date `2026-02-30` | Invalid date message, then asks again | Pass |
| 4 | Invalid category | Choice `9` | Asks for a number from 1 to 5 | Pass |
| 5 | Invalid priority | Text `Urgent` | Asks for a number from 1 to 3 | Pass |
| 6 | Invalid menu choice | Choice `99` | Invalid choice message, menu shown again | Pass |
| 7 | View all tasks | Menu 2 | All 15 tasks are shown in a table | Pass |
| 8 | Search | Menu 5, keyword `python` | The two Python-related tasks are shown | Pass |
| 9 | Update a status | Menu 3, task `T002`, field 6, status 3 | Status becomes Completed and a completion date is saved | Pass |
| 10 | Delete a task | Menu 4, task `T003`, answer `y` | Task is removed from `data/tasks.json` | Pass |
| 11 | Cancel a delete | Menu 4, task `T003`, answer `n` | Task is not removed | Pass |
| 12 | Unknown task ID | Menu 4, task `T999` | Message: no task found with ID T999 | Pass |
| 13 | Productivity report | Menu 6 | Totals, completion rate and category/priority counts are shown | Pass |
| 14 | Generate charts | Menu 7 | Four PNG files are created in `output/charts/` | Pass |
| 15 | Missing task file | Delete `data/tasks.json`, start the program | Program starts with an empty task list | Pass |
| 16 | Damaged task file | Put `{bad json` in `data/tasks.json`, start the program | Friendly error message, no traceback | Pass |
| 17 | Bad record inside the file | Add `"not a task"` to the JSON list | Bad record is skipped, other tasks still load | Pass |
| 18 | Exit | Menu 8 | Program prints a goodbye message and stops | Pass |

## Automated test result

```text
$ python -m pytest
40 passed
```

The automated suite covers validation, storage, task operations, pandas
calculations, charts, reports and real menu sessions. It can also be run with
the built-in runner:

```text
python -m unittest discover -s tests -v
```
