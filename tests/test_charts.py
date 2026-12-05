"""Tests for chart generation."""

from trackup.charts import generate_all_charts


def sample_tasks():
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
            "title": "Read book",
            "description": "",
            "category": "Personal",
            "priority": "Low",
            "due_date": "2026-12-10",
            "status": "Pending",
            "created_at": "2026-11-25T09:00:00",
            "completed_at": None,
        },
    ]


def test_generate_all_charts_creates_four_files(tmp_path):
    paths = generate_all_charts(sample_tasks(), tmp_path)

    assert set(paths) == {
        "status_pie",
        "category_tasks",
        "priority_tasks",
        "completion_over_time",
    }
    for path in paths.values():
        assert path.exists()
        assert path.stat().st_size > 0


def test_charts_work_with_no_tasks(tmp_path):
    paths = generate_all_charts([], tmp_path)
    assert all(path.exists() for path in paths.values())
