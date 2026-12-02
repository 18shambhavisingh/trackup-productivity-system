"""Reusable input validation.

Every public validator either returns a clean value or raises
``ValidationError`` with a message that is safe to show to a human.  The CLI,
the CSV importer and the JSON loader all share these rules, so a record can
never enter the system through a side door.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from . import config
from .exceptions import ValidationError

_TAG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_TASK_ID_PATTERN = re.compile(r"^T\d{3,6}$")
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def validate_title(value: object) -> str:
    text = " ".join(_text(value).split())
    if not text:
        raise ValidationError("Title is required and cannot be blank.", "title")
    if _CONTROL_CHARS.search(text):
        raise ValidationError("Title cannot contain control characters.", "title")
    if len(text) < config.TITLE_MIN_LENGTH:
        raise ValidationError(
            f"Title must be at least {config.TITLE_MIN_LENGTH} characters "
            f"(got {len(text)}).",
            "title",
        )
    if len(text) > config.TITLE_MAX_LENGTH:
        raise ValidationError(
            f"Title must be at most {config.TITLE_MAX_LENGTH} characters "
            f"(got {len(text)}).",
            "title",
        )
    return text


def validate_description(value: object) -> str:
    text = "" if value is None else str(value).strip()
    if len(text) > config.DESCRIPTION_MAX_LENGTH:
        raise ValidationError(
            f"Description must be at most {config.DESCRIPTION_MAX_LENGTH} "
            f"characters (got {len(text)}).",
            "description",
        )
    return text


def validate_choice(value: object, field: str, choices: tuple[str, ...]) -> str:
    text = _text(value)
    if not text:
        raise ValidationError(f"{field.capitalize()} is required.", field)
    lookup = {choice.casefold(): choice for choice in choices}
    key = text.casefold()
    if key in lookup:
        return lookup[key]
    raise ValidationError(
        f"'{text}' is not a valid {field}. Choose from: {', '.join(choices)}.",
        field,
    )


def validate_category(value: object) -> str:
    return validate_choice(value, "category", config.CATEGORIES)


def validate_priority(value: object) -> str:
    return validate_choice(value, "priority", config.PRIORITIES)


def validate_status(value: object) -> str:
    return validate_choice(value, "status", config.STATUSES)


def validate_task_id(value: object) -> str:
    text = _text(value).upper()
    if not text:
        raise ValidationError("Task ID is required.", "task_id")
    if not _TASK_ID_PATTERN.fullmatch(text):
        raise ValidationError(
            f"'{text}' is not a valid task ID. Expected a value such as T0001.",
            "task_id",
        )
    return text


def validate_date(
    value: object,
    field: str = "date",
    *,
    required: bool = True,
) -> date | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise ValidationError(
                f"{field.capitalize()} is required. Use the format YYYY-MM-DD.",
                field,
            )
        return None

    parsed: date | None = None
    if isinstance(value, datetime):
        parsed = value.date()
    elif isinstance(value, date):
        parsed = value
    else:
        text = _text(value)
        for fmt in (config.DATE_FORMAT, "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                parsed = datetime.strptime(text, fmt).date()
                break
            except ValueError:
                continue
        if parsed is None:
            raise ValidationError(
                f"'{text}' is not a valid date. Use YYYY-MM-DD "
                "(for example 2026-12-31).",
                field,
            )

    if not (config.MIN_YEAR <= parsed.year <= config.MAX_YEAR):
        raise ValidationError(
            f"{field.capitalize()} year must be between "
            f"{config.MIN_YEAR} and {config.MAX_YEAR}.",
            field,
        )
    return parsed


def validate_datetime(
    value: object,
    field: str,
    *,
    required: bool = False,
    allow_future: bool = True,
) -> datetime | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise ValidationError(f"{field.replace('_', ' ').capitalize()} is required.", field)
        return None

    parsed: datetime | None = None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    else:
        text = _text(value)
        if text.endswith("Z"):
            text = text[:-1]
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"):
                try:
                    parsed = datetime.strptime(text, fmt)
                    break
                except ValueError:
                    continue
        if parsed is None:
            raise ValidationError(
                f"'{_text(value)}' is not a valid date/time. "
                "Use YYYY-MM-DD or YYYY-MM-DD HH:MM.",
                field,
            )

    parsed = parsed.replace(microsecond=0)
    if not allow_future and parsed > datetime.now():
        raise ValidationError(
            "Date/time cannot be in the future for this field.", field
        )
    if not (config.MIN_YEAR <= parsed.year <= config.MAX_YEAR):
        raise ValidationError(
            f"{field.replace('_', ' ').capitalize()} year must be between "
            f"{config.MIN_YEAR} and {config.MAX_YEAR}.",
            field,
        )
    return parsed


def validate_minutes(
    value: object,
    field: str,
    *,
    required: bool = False,
    minimum: int = config.MIN_ESTIMATE,
    maximum: int = config.MAX_ESTIMATE,
) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            raise ValidationError(
                f"{field.replace('_', ' ').capitalize()} is required.", field
            )
        return None
    if isinstance(value, bool):
        raise ValidationError("Expected a whole number of minutes.", field)
    if isinstance(value, float):
        if not value.is_integer():
            raise ValidationError("Minutes must be a whole number.", field)
        value = int(value)
    try:
        number = int(str(value).strip()) if isinstance(value, str) else int(value)
    except (TypeError, ValueError):
        raise ValidationError("Minutes must be a whole number.", field) from None

    if not (minimum <= number <= maximum):
        raise ValidationError(
            f"{field.replace('_', ' ').capitalize()} must be between "
            f"{minimum} and {maximum} minutes (got {number}).",
            field,
        )
    return number


def validate_tags(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw_items: list[object] = value.split(",")
    elif isinstance(value, (list, tuple, set)):
        raw_items = list(value)
    else:
        raise ValidationError(
            "Tags must be a comma separated list of short words.", "tags"
        )

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        tag = re.sub(r"\s+", "-", _text(item).lower())
        if not tag:
            continue
        if len(tag) > config.TAG_MAX_LENGTH:
            raise ValidationError(
                f"Tag '{tag}' is longer than {config.TAG_MAX_LENGTH} characters.",
                "tags",
            )
        if not _TAG_PATTERN.fullmatch(tag):
            raise ValidationError(
                f"Tag '{tag}' contains invalid characters. "
                "Use letters, numbers, '-' or '_'.",
                "tags",
            )
        if tag not in seen:
            seen.add(tag)
            cleaned.append(tag)

    if len(cleaned) > config.MAX_TAGS:
        raise ValidationError(
            f"A task can have at most {config.MAX_TAGS} tags (got {len(cleaned)}).",
            "tags",
        )
    return cleaned


def parse_yes_no(value: object, default: bool = False) -> bool:
    text = _text(value).casefold()
    if not text:
        return default
    if text in {"y", "yes", "1", "true"}:
        return True
    if text in {"n", "no", "0", "false"}:
        return False
    raise ValidationError("Please answer 'y' or 'n'.", "confirmation")
