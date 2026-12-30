"""Tests for tasklite.manager."""

import json
import tempfile
import unittest
from pathlib import Path

from tasklite.manager import TaskManager, TaskNotFoundError
from tasklite.storage import StorageError, TaskStorage


class TaskManagerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "tasks.json"
        self.manager = TaskManager(TaskStorage(self.path))

    def reload(self) -> TaskManager:
        return TaskManager(TaskStorage(self.path))

    def test_add_assigns_incrementing_ids(self):
        first = self.manager.add("Write weekly report")
        second = self.manager.add("Buy milk")
        self.assertEqual((first.id, second.id), (1, 2))
        self.assertEqual(first.priority, "medium")
        self.assertFalse(first.done)
        self.assertEqual([task.id for task in self.manager.all()], [1, 2])

    def test_add_collapses_whitespace(self):
        task = self.manager.add("  Write   weekly\t report ")
        self.assertEqual(task.title, "Write weekly report")

    def test_add_rejects_blank_title_and_unknown_priority(self):
        with self.assertRaises(ValueError):
            self.manager.add("   ")
        with self.assertRaises(ValueError):
            self.manager.add("Task", priority="urgent")
        self.assertEqual(self.manager.all(), [])

    def test_changes_are_persisted(self):
        task = self.manager.add("Persist me", priority="high")
        restored = self.reload().get(task.id)
        self.assertEqual(restored.title, "Persist me")
        self.assertEqual(restored.priority, "high")
        self.assertEqual(restored.created_at, task.created_at)

    def test_complete_is_idempotent_and_reopen_resets_state(self):
        task = self.manager.add("Finish task")
        self.assertIsNone(task.completed_at)

        self.manager.complete(task.id)
        self.assertTrue(task.done)
        self.assertIsNotNone(task.completed_at)
        completed_at = task.completed_at

        self.manager.complete(task.id)
        self.assertEqual(task.completed_at, completed_at)

        self.manager.reopen(task.id)
        self.assertFalse(task.done)
        self.assertIsNone(task.completed_at)
        self.assertFalse(self.reload().get(task.id).done)

    def test_unknown_id_raises_task_not_found(self):
        self.manager.add("Only task")
        with self.assertRaises(TaskNotFoundError):
            self.manager.get(42)
        for method in (self.manager.complete, self.manager.reopen, self.manager.remove):
            with self.subTest(method=method.__name__):
                with self.assertRaises(TaskNotFoundError):
                    method(42)

    def test_remove_and_ids_are_never_reused(self):
        first = self.manager.add("One")
        self.manager.add("Two")
        removed = self.manager.remove(first.id)
        self.assertEqual(removed.title, "One")
        third = self.manager.add("Three")
        self.assertEqual(third.id, 3)
        self.assertEqual([task.id for task in self.reload().all()], [2, 3])

    def test_clear_completed_only_removes_done_tasks(self):
        first = self.manager.add("A")
        self.manager.add("B")
        self.manager.add("C")
        self.manager.complete(first.id)

        self.assertEqual(self.manager.clear_completed(), 1)
        self.assertEqual([task.title for task in self.manager.all()], ["B", "C"])
        self.assertEqual(self.manager.clear_completed(), 0)
        self.assertEqual([task.title for task in self.reload().all()], ["B", "C"])

    def test_filter_by_status_and_priority(self):
        self.manager.add("Low item", priority="low")
        high = self.manager.add("High item", priority="high")
        self.manager.complete(high.id)
        self.manager.add("Another low", priority="low")

        titles = lambda tasks: [task.title for task in tasks]  # noqa: E731
        self.assertEqual(titles(self.manager.filter("pending")), ["Low item", "Another low"])
        self.assertEqual(titles(self.manager.filter("done")), ["High item"])
        self.assertEqual(titles(self.manager.filter()), ["Low item", "High item", "Another low"])
        self.assertEqual(titles(self.manager.filter("all", "low")), ["Low item", "Another low"])
        self.assertEqual(self.manager.filter("pending", "high"), [])
        with self.assertRaises(ValueError):
            self.manager.filter("bogus")
        with self.assertRaises(ValueError):
            self.manager.filter("all", "urgent")

    def test_counts(self):
        first = self.manager.add("A")
        self.manager.add("B")
        self.manager.complete(first.id)
        self.assertEqual(self.manager.counts(), {"total": 2, "done": 1, "pending": 1})

    def test_next_id_is_repaired_when_stale(self):
        payload = {
            "version": 1,
            "next_id": 1,
            "tasks": [
                {"id": 5, "title": "Existing", "priority": "medium", "done": False},
            ],
        }
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        manager = self.reload()
        self.assertEqual(manager.add("New").id, 6)

    def test_invalid_task_entry_raises_storage_error(self):
        payload = {"version": 1, "next_id": 2, "tasks": [{"title": "missing id"}]}
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaises(StorageError):
            self.reload()


if __name__ == "__main__":
    unittest.main()
