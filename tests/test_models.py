"""Tests for tasklite.models."""

import re
import unittest

from tasklite.models import DEFAULT_PRIORITY, PRIORITIES, Task, utc_now


class UtcNowTests(unittest.TestCase):
    def test_format_is_iso_8601_utc(self):
        self.assertRegex(utc_now(), r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class TaskTests(unittest.TestCase):
    def test_defaults(self):
        task = Task(id=1, title="Write weekly report")
        self.assertEqual(task.priority, DEFAULT_PRIORITY)
        self.assertFalse(task.done)
        self.assertIsNone(task.completed_at)
        self.assertEqual(task.created_at, task.created_at.strip())

    def test_rejects_blank_title(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="   ")

    def test_rejects_unknown_priority(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="Task", priority="urgent")

    def test_accepts_every_known_priority(self):
        for priority in PRIORITIES:
            with self.subTest(priority=priority):
                self.assertEqual(Task(id=1, title="Task", priority=priority).priority, priority)

    def test_mark_done_and_undone(self):
        task = Task(id=1, title="Task")
        task.mark_done()
        self.assertTrue(task.done)
        self.assertIsNotNone(task.completed_at)
        completed_at = task.completed_at
        task.mark_done()  # idempotent: keeps the original completion time
        self.assertEqual(task.completed_at, completed_at)
        task.mark_undone()
        self.assertFalse(task.done)
        self.assertIsNone(task.completed_at)

    def test_dict_round_trip(self):
        task = Task(id=7, title="Ship release", priority="high")
        task.mark_done()
        restored = Task.from_dict(task.to_dict())
        self.assertEqual(restored, task)

    def test_from_dict_rejects_non_mapping(self):
        with self.assertRaises(ValueError):
            Task.from_dict(["not", "a", "mapping"])  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
