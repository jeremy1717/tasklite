"""Tests for tasklite.storage."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tasklite.storage import (
    SCHEMA_VERSION,
    StorageError,
    TaskStorage,
    default_data_dir,
    default_data_file,
    empty_state,
)


class TaskStorageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.path = self.dir / "nested" / "tasks.json"

    def test_load_missing_file_returns_empty_state(self):
        state = TaskStorage(self.path).load()
        self.assertEqual(state, empty_state())
        self.assertEqual(state["version"], SCHEMA_VERSION)
        self.assertEqual(state["next_id"], 1)

    def test_load_empty_file_returns_empty_state(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("   \n", encoding="utf-8")
        self.assertEqual(TaskStorage(self.path).load(), empty_state())

    def test_save_and_load_round_trip(self):
        storage = TaskStorage(self.path)
        state = {
            "version": SCHEMA_VERSION,
            "next_id": 2,
            "tasks": [
                {
                    "id": 1,
                    "title": "写周报",
                    "priority": "high",
                    "done": False,
                    "created_at": "2026-12-30T08:00:00Z",
                    "completed_at": None,
                }
            ],
        }
        storage.save(state)
        self.assertEqual(storage.load(), state)
        raw = self.path.read_text(encoding="utf-8")
        self.assertIn("写周报", raw)  # saved as readable UTF-8, not \u escapes

    def test_save_creates_parent_directories_and_leaves_no_temp_files(self):
        TaskStorage(self.path).save(empty_state())
        self.assertTrue(self.path.is_file())
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), ["tasks.json"])

    def test_save_replaces_existing_file(self):
        storage = TaskStorage(self.path)
        storage.save({"version": 1, "next_id": 1, "tasks": []})
        updated = {"version": 1, "next_id": 2, "tasks": [{"id": 1, "title": "x"}]}
        storage.save(updated)
        self.assertEqual(storage.load(), updated)

    def test_invalid_json_raises_storage_error(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(StorageError):
            TaskStorage(self.path).load()

    def test_unexpected_structure_raises_storage_error(self):
        self.path.parent.mkdir(parents=True)
        for payload in ("[]", '{"tasks": {}}', '"just a string"'):
            with self.subTest(payload=payload):
                self.path.write_text(payload, encoding="utf-8")
                with self.assertRaises(StorageError):
                    TaskStorage(self.path).load()

    def test_save_failure_is_wrapped_in_storage_error(self):
        # A directory at the target path cannot be replaced by a file.
        self.path.mkdir(parents=True)
        with self.assertRaises(StorageError):
            TaskStorage(self.path).save(empty_state())


class DefaultPathTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def test_tasklite_file_overrides_database_path(self):
        custom = str(self.dir / "custom.json")
        with mock.patch.dict(os.environ, {"TASKLITE_FILE": custom}):
            self.assertEqual(default_data_file(), self.dir / "custom.json")

    def test_tasklite_home_overrides_data_dir(self):
        home = str(self.dir / "home")
        with mock.patch.dict(os.environ, {"TASKLITE_HOME": home}):
            self.assertEqual(default_data_dir(), self.dir / "home")
            self.assertEqual(default_data_file(), self.dir / "home" / "tasks.json")

    def test_default_location_is_named_tasks_json(self):
        env = {"TASKLITE_HOME": str(self.dir / "home")}
        env.pop("TASKLITE_FILE", None)
        with mock.patch.dict(os.environ, env):
            os.environ.pop("TASKLITE_FILE", None)
            self.assertEqual(default_data_file().name, "tasks.json")


if __name__ == "__main__":
    unittest.main()
