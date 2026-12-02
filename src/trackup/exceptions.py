"""Application specific exceptions.

Using a small exception hierarchy keeps the CLI code readable and lets the
tests assert on *what kind* of failure happened instead of matching strings.
"""

from __future__ import annotations


class TrackUpError(Exception):
    """Base class for every expected (handled) Track Up error."""


class ValidationError(TrackUpError):
    """A user supplied value failed a business rule."""

    def __init__(self, message: str, field: str | None = None):
        self.message = message
        self.field = field
        super().__init__(f"{field}: {message}" if field else message)


class TaskNotFoundError(TrackUpError):
    """No task exists for the supplied identifier."""


class DuplicateTaskError(TrackUpError):
    """A task with the same identifier already exists."""


class StorageError(TrackUpError):
    """The data file could not be read, written or parsed."""
