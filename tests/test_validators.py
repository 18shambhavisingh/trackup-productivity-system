"""Validation rules: valid, invalid and boundary inputs."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest

from taskpulse import validators
from taskpulse.exceptions import ValidationError


# --------------------------------------------------------------------------- #
# titles
# --------------------------------------------------------------------------- #
def test_title_is_trimmed_and_collapsed():
    assert validators.validate_title("  Revise   DBMS  ") == "Revise DBMS"


@pytest.mark.parametrize("title", ["", "   ", "ab"])
def test_short_or_blank_titles_are_rejected(title):
    with pytest.raises(ValidationError, match="Title"):
        validators.validate_title(title)


def test_title_boundary_values_are_accepted():
    assert validators.validate_title("abc") == "abc"
    longest = "x" * 80
    assert validators.validate_title(longest) == longest


def test_title_one_over_the_limit_is_rejected():
    with pytest.raises(ValidationError, match="at most 80"):
        validators.validate_title("x" * 81)


# --------------------------------------------------------------------------- #
# description and tags
# --------------------------------------------------------------------------- #
def test_description_limit_and_optional_value():
    assert validators.validate_description(None) == ""
    assert validators.validate_description("x" * 300) == "x" * 300
    with pytest.raises(ValidationError, match="at most 300"):
        validators.validate_description("x" * 301)


def test_tags_are_lowercased_deduplicated_and_normalised():
    assert validators.validate_tags("Exam, exam, Deep Work") == ["exam", "deep-work"]


def test_too_many_tags_are_rejected():
    with pytest.raises(ValidationError, match="at most 5"):
        validators.validate_tags("a,b,c,d,e,f")


def test_invalid_tag_character_is_rejected():
    with pytest.raises(ValidationError, match="invalid characters"):
        validators.validate_tags("bad!tag")


# --------------------------------------------------------------------------- #
# controlled vocabularies
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("raw", "expected"),
    [("study", "Study"), ("WORK", "Work"), ("health", "Health")],
)
def test_category_is_case_insensitive(raw, expected):
    assert validators.validate_category(raw) == expected


def test_unknown_category_lists_the_allowed_values():
    with pytest.raises(ValidationError, match="Choose from"):
        validators.validate_category("Cooking")


def test_invalid_priority_is_rejected():
    with pytest.raises(ValidationError, match="valid priority"):
        validators.validate_priority("Urgent")


def test_invalid_status_is_rejected():
    with pytest.raises(ValidationError, match="valid status"):
        validators.validate_status("Finished")


# --------------------------------------------------------------------------- #
# dates and times
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "raw",
    ["2026-12-31", "31/12/2026", "31-12-2026", "2026/12/31"],
)
def test_supported_date_formats(raw):
    assert validators.validate_date(raw, "due_date") == date(2026, 12, 31)


@pytest.mark.parametrize("raw", ["2026-02-30", "2026-13-01", "not-a-date", ""])
def test_invalid_dates_are_rejected(raw):
    with pytest.raises(ValidationError):
        validators.validate_date(raw, "due_date")


def test_leap_day_rules():
    assert validators.validate_date("2024-02-29", "due_date") == date(2024, 2, 29)
    with pytest.raises(ValidationError):
        validators.validate_date("2023-02-29", "due_date")


def test_date_year_must_be_in_supported_range():
    with pytest.raises(ValidationError, match="year must be between"):
        validators.validate_date("1999-01-01", "due_date")


def test_future_created_at_is_rejected():
    future = datetime.now() + timedelta(days=1)
    with pytest.raises(ValidationError, match="future"):
        validators.validate_datetime(future, "created_at", allow_future=False)


# --------------------------------------------------------------------------- #
# minutes
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("value", [5, 60, 1440, "90"])
def test_minutes_inside_range(value):
    assert validators.validate_minutes(value, "estimated_minutes") in {5, 60, 1440, 90}


@pytest.mark.parametrize("value", [4, 1441, 0, -10])
def test_minutes_outside_range_are_rejected(value):
    with pytest.raises(ValidationError, match="between"):
        validators.validate_minutes(value, "estimated_minutes")


@pytest.mark.parametrize("value", ["abc", "5.5", True])
def test_minutes_must_be_a_whole_number(value):
    with pytest.raises(ValidationError):
        validators.validate_minutes(value, "estimated_minutes")


def test_optional_minutes_can_be_empty():
    assert validators.validate_minutes("", "actual_minutes", minimum=0) is None


# --------------------------------------------------------------------------- #
# identifiers and misc
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("value", ["T0001", "t999999"])
def test_task_ids(value):
    assert validators.validate_task_id(value).startswith("T")


@pytest.mark.parametrize("value", ["0001", "X1", "T", ""])
def test_invalid_task_ids(value):
    with pytest.raises(ValidationError, match="[Tt]ask ID"):
        validators.validate_task_id(value)


def test_yes_no_parsing():
    assert validators.parse_yes_no("yes") is True
    assert validators.parse_yes_no("n") is False
    assert validators.parse_yes_no("", default=True) is True
    with pytest.raises(ValidationError):
        validators.parse_yes_no("maybe")
