"""Application specific exceptions.

Using a small exception hierarchy keeps the CLI code readable and lets the
tests assert on *what kind* of failure happened instead of matching strings.
"""

from __future__ import annotations


class TaskPulseError(Exception):
    """Base class for every expected (handled) TaskPulse error."""


class ValidationError(TaskPulseError):
    """A user supplied value failed a business rule."""

    def __init__(self, message: str, field: str | None = None):
        self.message = message
        self.field = field
        super().__init__(f"{field}: {message}" if field else message)


class TaskNotFoundError(TaskPulseError):
    """No task exists for the supplied identifier."""


class DuplicateTaskError(TaskPulseError):
    """A task with the same identifier already exists."""


class StorageError(TaskPulseError):
    """The data file could not be read, written or parsed."""
