"""Tests for the Track Up application."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import reports
import storage
import tasks

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "main.py"


def sample_rows():
    """Five tasks used by several tests."""
    return [
        {
            "task_id": "T001",
            "title": "Finish assignment",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "due_date": "2026-12-01",
            "status": "Completed",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": "2026-12-01T18:00:00",
        },
        {
            "task_id": "T002",
            "title": "Study for test",
            "description": "",
            "category": "Academic",
            "priority": "High",
            "due_date": "2026-12-10",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
        {
            "task_id": "T003",
            "title": "Build project",
            "description": "",
            "category": "Project",
            "priority": "Medium",
            "due_date": "2026-12-05",
            "status": "In Progress",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
        {
            "task_id": "T004",
            "title": "Read book",
            "description": "",
            "category": "Personal",
            "priority": "Low",
            "due_date": "2026-11-30",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
        {
            "task_id": "T005",
            "title": "Morning walk",
            "description": "",
            "category": "Health",
            "priority": "Medium",
            "due_date": "2026-12-02",
            "status": "Completed",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": "2026-12-02T07:00:00",
        },
    ]


class StorageTests(unittest.TestCase):
    def test_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(storage.load(Path(folder) / "missing.json"), [])

    def test_save_and_load_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            rows = sample_rows()
            storage.save(rows, path)
            self.assertEqual(storage.load(path), rows)

    def test_bad_json_raises_storage_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(storage.StorageError):
                storage.load(path)

    def test_non_list_raises_storage_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            path.write_text(json.dumps({"tasks": []}), encoding="utf-8")
            with self.assertRaises(storage.StorageError):
                storage.load(path)

    def test_invalid_records_are_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            good = sample_rows()[0]
            path.write_text(
                json.dumps([good, {"task_id": "T099"}, "bad", {"title": 5}]),
                encoding="utf-8",
            )
            self.assertEqual(storage.load(path), [good])


class TaskTests(unittest.TestCase):
    def test_create_assigns_first_id(self):
        rows = []
        task = tasks.create(rows, "Read a book", due_date="2026-12-10")
        self.assertEqual(task["task_id"], "T001")
        self.assertEqual(rows, [task])

    def test_create_assigns_next_id(self):
        rows = []
        tasks.create(rows, "Read a book", due_date="2026-12-10")
        second = tasks.create(rows, "Write notes", due_date="2026-12-11")
        self.assertEqual(second["task_id"], "T002")

    def test_short_title_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "ab", due_date="2026-12-10")

    def test_long_title_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "x" * 81, due_date="2026-12-10")

    def test_title_spaces_are_cleaned(self):
        self.assertEqual(tasks.clean_title("  Read   a book  "), "Read a book")

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "Read a book", due_date="2026-02-30")

    def test_invalid_category_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "Read a book", category="Cooking", due_date="2026-12-10")

    def test_invalid_priority_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "Read a book", priority="Urgent", due_date="2026-12-10")

    def test_invalid_status_is_rejected(self):
        with self.assertRaises(tasks.TaskError):
            tasks.create([], "Read a book", status="Done", due_date="2026-12-10")

    def test_choice_is_not_case_sensitive(self):
        task = tasks.create(
            [], "Read a book", category="academic", priority="high",
            due_date="2026-12-10",
        )
        self.assertEqual(task["category"], "Academic")
        self.assertEqual(task["priority"], "High")

    def test_find_unknown_id_raises(self):
        with self.assertRaises(tasks.TaskError):
            tasks.find([], "T999")

    def test_edit_changes_a_field(self):
        rows = sample_rows()
        task = tasks.find(rows, "T002")
        tasks.edit(task, title="New title")
        self.assertEqual(task["title"], "New title")

    def test_status_completed_sets_date(self):
        rows = sample_rows()
        task = tasks.find(rows, "T002")
        tasks.edit(task, status="Completed")
        self.assertIsNotNone(task["completed_at"])

    def test_status_pending_clears_date(self):
        rows = sample_rows()
        task = tasks.find(rows, "T001")
        tasks.edit(task, status="Pending")
        self.assertIsNone(task["completed_at"])

    def test_remove_deletes_task(self):
        rows = sample_rows()
        removed = tasks.remove(rows, "T002")
        self.assertEqual(removed["task_id"], "T002")
        self.assertEqual(len(rows), 4)

    def test_remove_unknown_id_raises(self):
        with self.assertRaises(tasks.TaskError):
            tasks.remove([], "T999")

    def test_search_is_case_insensitive(self):
        results = tasks.search(sample_rows(), "STUDY")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["task_id"], "T002")

    def test_empty_search_returns_nothing(self):
        self.assertEqual(tasks.search(sample_rows(), "   "), [])

    def test_overdue(self):
        task = {"status": "Pending", "due_date": "2026-12-01"}
        self.assertTrue(tasks.overdue(task, date(2026, 12, 5)))
        self.assertFalse(tasks.overdue(task, date(2026, 11, 30)))
        task["status"] = "Completed"
        self.assertFalse(tasks.overdue(task, date(2026, 12, 5)))

    def test_ordered_puts_earliest_due_date_first(self):
        ordered = tasks.ordered(sample_rows())
        self.assertEqual(ordered[0]["task_id"], "T004")
        self.assertEqual(ordered[-1]["task_id"], "T005")
        self.assertEqual(
            [row["status"] for row in ordered],
            ["Pending", "In Progress", "Pending", "Completed", "Completed"],
        )


class ReportTests(unittest.TestCase):
    def test_summary_counts(self):
        data = reports.summary(sample_rows(), today="2026-12-05")
        self.assertEqual(data["total"], 5)
        self.assertEqual(data["completed"], 2)
        self.assertEqual(data["pending"], 2)
        self.assertEqual(data["in_progress"], 1)

    def test_completion_rate(self):
        data = reports.summary(sample_rows(), today="2026-12-05")
        self.assertEqual(data["completion_rate"], 40.0)

    def test_overdue_count(self):
        data = reports.summary(sample_rows(), today="2026-12-05")
        self.assertEqual(data["overdue"], 1)

    def test_category_counts(self):
        data = reports.summary(sample_rows(), today="2026-12-05")
        self.assertEqual(data["category_counts"]["Academic"], 2)
        self.assertEqual(data["category_counts"]["Health"], 1)
        self.assertEqual(data["completed_by_category"]["Academic"], 1)

    def test_priority_counts(self):
        data = reports.summary(sample_rows(), today="2026-12-05")
        self.assertEqual(data["priority_counts"], {"High": 2, "Medium": 2, "Low": 1})
        self.assertEqual(data["completed_by_priority"]["High"], 1)

    def test_empty_summary_is_safe(self):
        data = reports.summary([])
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["completion_rate"], 0.0)

    def test_report_text_contains_numbers(self):
        text = reports.report_text(sample_rows())
        self.assertIn("PRODUCTIVITY REPORT", text)
        self.assertIn("Total Tasks       : 5", text)
        self.assertIn("Completion Rate   : 40.0%", text)

    def test_draw_charts_creates_four_files(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = reports.draw_charts(sample_rows(), folder)
            self.assertEqual(len(paths), 4)
            for path in paths.values():
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 0)

    def test_write_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = reports.write_report(
                sample_rows(), Path(folder) / "report.md", chart_paths={}
            )
            self.assertIn("# Track Up Productivity Report", path.read_text(encoding="utf-8"))

    def test_render_console_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path = reports.render_console_png("Hello", Path(folder) / "screen.png")
            self.assertTrue(path.exists())


class MenuTests(unittest.TestCase):
    def run_app(self, data_file, user_input):
        return subprocess.run(
            [
                sys.executable,
                str(MAIN),
                "--data",
                str(data_file),
                "--charts",
                str(Path(data_file).parent / "charts"),
            ],
            input=user_input,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=ROOT,
            timeout=120,
        )

    def test_exit_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_app(Path(folder) / "tasks.json", "8\n")
            self.assertEqual(result.returncode, 0)
            self.assertIn("Goodbye", result.stdout)

    def test_invalid_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_app(Path(folder) / "tasks.json", "99\n8\n")
            self.assertEqual(result.returncode, 0)
            self.assertIn("Invalid choice", result.stdout)

    def test_add_task_flow(self):
        with tempfile.TemporaryDirectory() as folder:
            data_file = Path(folder) / "tasks.json"
            user_input = "\n".join(
                ["1", "Finish report", "", "1", "2", "2026-12-30", "1", "8"]
            ) + "\n"
            result = self.run_app(data_file, user_input)
            self.assertEqual(result.returncode, 0)
            rows = storage.load(data_file)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["title"], "Finish report")

    def test_invalid_date_is_asked_again(self):
        with tempfile.TemporaryDirectory() as folder:
            data_file = Path(folder) / "tasks.json"
            user_input = "\n".join(
                ["1", "Finish report", "", "1", "1", "2026-02-30", "2026-12-30", "1", "8"]
            ) + "\n"
            result = self.run_app(data_file, user_input)
            self.assertIn("Use a real date", result.stdout)
            self.assertEqual(len(storage.load(data_file)), 1)

    def test_unknown_task_shows_error(self):
        with tempfile.TemporaryDirectory() as folder:
            result = self.run_app(Path(folder) / "tasks.json", "4\nT999\n8\n")
            self.assertIn("No task found", result.stdout)


if __name__ == "__main__":
    unittest.main()
