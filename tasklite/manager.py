"""Task operations, independent of any command-line concerns."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .models import DEFAULT_PRIORITY, PRIORITIES, Task
from .storage import SCHEMA_VERSION, StorageError, TaskStorage


class TaskNotFoundError(LookupError):
    """Raised when a task id is not present in the list."""

    def __init__(self, task_id: int) -> None:
        super().__init__(f"task #{task_id} does not exist")
        self.task_id = task_id


class TaskManager:
    """In-memory view of the tasks with write-through persistence."""

    def __init__(self, storage: TaskStorage) -> None:
        self._storage = storage
        state = storage.load()
        try:
            self._tasks: List[Task] = [Task.from_dict(item) for item in state["tasks"]]
        except (KeyError, TypeError, ValueError) as exc:
            raise StorageError(
                f"task file {storage.path} contains an invalid task entry: {exc}"
            ) from exc
        self._state: Dict[str, Any] = state
        # Never hand out an id that is already taken.
        try:
            next_id = int(state.get("next_id", 1))
        except (TypeError, ValueError):
            next_id = 1
        highest = max((task.id for task in self._tasks), default=0)
        state["next_id"] = max(next_id, highest + 1)

    def _commit(self) -> None:
        self._state["version"] = SCHEMA_VERSION
        self._state["tasks"] = [task.to_dict() for task in self._tasks]
        self._storage.save(self._state)

    # -- queries ---------------------------------------------------------
    def all(self) -> List[Task]:
        """Return every task in insertion order."""
        return list(self._tasks)

    def get(self, task_id: int) -> Task:
        """Return the task with ``task_id`` or raise :class:`TaskNotFoundError`."""
        for task in self._tasks:
            if task.id == task_id:
                return task
        raise TaskNotFoundError(task_id)

    def filter(self, status: str = "all", priority: Optional[str] = None) -> List[Task]:
        """Return tasks matching a status (all/pending/done) and optional priority."""
        if status not in ("all", "pending", "done"):
            raise ValueError(f"invalid status filter: {status!r}")
        if priority is not None and priority not in PRIORITIES:
            raise ValueError(f"invalid priority filter: {priority!r}")
        result = list(self._tasks)
        if status == "pending":
            result = [task for task in result if not task.done]
        elif status == "done":
            result = [task for task in result if task.done]
        if priority is not None:
            result = [task for task in result if task.priority == priority]
        return result

    def counts(self) -> Dict[str, int]:
        """Return the number of total, done and pending tasks."""
        done = sum(1 for task in self._tasks if task.done)
        total = len(self._tasks)
        return {"total": total, "done": done, "pending": total - done}

    # -- mutations -------------------------------------------------------
    def add(self, title: str, priority: str = DEFAULT_PRIORITY) -> Task:
        """Create a task, persist it and return it."""
        clean_title = " ".join(str(title).split())
        if not clean_title:
            raise ValueError("task title must not be empty")
        if priority not in PRIORITIES:
            raise ValueError(f"invalid priority: {priority!r}")
        task_id = int(self._state["next_id"])
        task = Task(id=task_id, title=clean_title, priority=priority)
        self._tasks.append(task)
        self._state["next_id"] = task_id + 1
        self._commit()
        return task

    def complete(self, task_id: int) -> Task:
        """Mark a task as done (idempotent)."""
        task = self.get(task_id)
        if not task.done:
            task.mark_done()
            self._commit()
        return task

    def reopen(self, task_id: int) -> Task:
        """Move a completed task back to pending (idempotent)."""
        task = self.get(task_id)
        if task.done:
            task.mark_undone()
            self._commit()
        return task

    def remove(self, task_id: int) -> Task:
        """Delete a task and return the removed task."""
        task = self.get(task_id)
        self._tasks.remove(task)
        self._commit()
        return task

    def clear_completed(self) -> int:
        """Delete every completed task and return how many were removed."""
        remaining = [task for task in self._tasks if not task.done]
        removed = len(self._tasks) - len(remaining)
        if removed:
            self._tasks = remaining
            self._commit()
        return removed
