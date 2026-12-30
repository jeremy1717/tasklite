"""Data model for tasklite tasks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

PRIORITIES = ("low", "medium", "high")
DEFAULT_PRIORITY = "medium"


def utc_now() -> str:
    """Return the current UTC time as an ISO 8601 string, e.g. ``2026-12-30T08:00:00Z``."""
    now = datetime.now(timezone.utc).replace(microsecond=0)
    return now.isoformat().replace("+00:00", "Z")


@dataclass
class Task:
    """A single task."""

    id: int
    title: str
    priority: str = DEFAULT_PRIORITY
    done: bool = False
    created_at: str = field(default_factory=utc_now)
    completed_at: Optional[str] = None

    def __post_init__(self) -> None:
        if not str(self.title).strip():
            raise ValueError("task title must not be empty")
        if self.priority not in PRIORITIES:
            raise ValueError(f"invalid priority: {self.priority!r}")

    def mark_done(self) -> None:
        """Mark the task as done, recording when it was completed."""
        if not self.done:
            self.done = True
            self.completed_at = utc_now()

    def mark_undone(self) -> None:
        """Reopen the task."""
        self.done = False
        self.completed_at = None

    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable representation of the task."""
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "done": self.done,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        """Build a task from a JSON-style mapping."""
        if not isinstance(data, dict):
            raise ValueError("task entry must be an object")
        return cls(
            id=int(data["id"]),
            title=str(data["title"]),
            priority=str(data.get("priority", DEFAULT_PRIORITY)),
            done=bool(data.get("done", False)),
            created_at=str(data.get("created_at") or utc_now()),
            completed_at=data.get("completed_at"),
        )
