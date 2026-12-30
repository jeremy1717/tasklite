"""Tests for tasklite.cli."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from tasklite import __version__
from tasklite.cli import main


class TtyStringIO(io.StringIO):
    """A text stream that pretends to be an interactive terminal."""

    def isatty(self) -> bool:
        return True


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.db = str(Path(self._tmp.name) / "tasks.json")

    def run_cli(self, *args, db=None):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--file", db or self.db, *args], out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    # -- help & version ---------------------------------------------------
    def test_no_arguments_prints_help(self):
        out = io.StringIO()
        self.assertEqual(main([], out=out, err=io.StringIO()), 0)
        self.assertIn("usage: tasklite", out.getvalue())

    def test_help_flag(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--help"], out=io.StringIO(), err=io.StringIO())
        self.assertEqual(code, 0)
        self.assertIn("usage: tasklite", buf.getvalue())

    def test_version_flag(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--version"], out=io.StringIO(), err=io.StringIO())
        self.assertEqual(code, 0)
        self.assertIn(f"tasklite {__version__}", buf.getvalue())

    def test_missing_subcommand_arguments_exit_with_code_2(self):
        with redirect_stderr(io.StringIO()):
            code = main(["--file", self.db, "add"], out=io.StringIO(), err=io.StringIO())
            code_done = main(["--file", self.db, "done"], out=io.StringIO(), err=io.StringIO())
            code_bad = main(["--file", self.db, "frobnicate"], out=io.StringIO(), err=io.StringIO())
        self.assertEqual((code, code_done, code_bad), (2, 2, 2))

    # -- add & list -------------------------------------------------------
    def test_add_then_list(self):
        code, out, err = self.run_cli("add", "Write", "weekly", "report", "--priority", "high")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(out.strip(), "Added task #1: Write weekly report [high]")

        code, out, err = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("[ ] #1  Write weekly report  (high, created ", out)
        self.assertIn("1 pending task, 0 done", out)

    def test_add_blank_title_fails_cleanly(self):
        code, out, err = self.run_cli("add", "   ")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Error: task title must not be empty", err)

    def test_list_without_tasks_gives_hint(self):
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("No tasks yet.", out)

    def test_list_shows_pending_by_default_and_filters(self):
        self.run_cli("add", "Pending low", "--priority", "low")
        self.run_cli("add", "Done high", "--priority", "high")
        self.run_cli("add", "Pending high", "--priority", "high")
        self.run_cli("done", "2")

        _, pending, _ = self.run_cli("list")
        self.assertIn("Pending low", pending)
        self.assertIn("Pending high", pending)
        self.assertNotIn("Done high", pending)

        _, done, _ = self.run_cli("list", "--done")
        self.assertIn("[x] #2  Done high", done)
        self.assertNotIn("Pending", done)

        _, everything, _ = self.run_cli("list", "--all")
        self.assertIn("Done high", everything)
        self.assertIn("2 pending tasks, 1 done", everything)

        _, high, _ = self.run_cli("list", "--priority", "high")
        self.assertIn("Pending high", high)
        self.assertNotIn("Pending low", high)

        _, empty, _ = self.run_cli("list", "--priority", "low", "--done")
        self.assertIn("No tasks found.", empty)

    def test_list_conflicting_flags_are_rejected(self):
        with redirect_stderr(io.StringIO()):
            code = main(
                ["--file", self.db, "list", "--all", "--done"],
                out=io.StringIO(),
                err=io.StringIO(),
            )
        self.assertEqual(code, 2)

    def test_list_json(self):
        self.run_cli("add", "第一件事", "--priority", "high")
        self.run_cli("add", "第二件事")
        self.run_cli("done", "2")

        code, out, err = self.run_cli("list", "--all", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertEqual(len(payload), 2)
        self.assertEqual(payload[0]["title"], "第一件事")
        self.assertEqual(payload[0]["priority"], "high")
        self.assertFalse(payload[0]["done"])
        self.assertTrue(payload[1]["done"])
        self.assertIsNotNone(payload[1]["completed_at"])
        self.assertEqual(
            set(payload[0]),
            {"id", "title", "priority", "done", "created_at", "completed_at"},
        )

    # -- done / reopen / remove / clear ------------------------------------
    def test_done_reopen_remove_flow(self):
        self.run_cli("add", "Buy milk")

        code, out, _ = self.run_cli("done", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Completed task #1: Buy milk")

        code, out, _ = self.run_cli("done", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Task #1 is already done.")

        code, out, _ = self.run_cli("reopen", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Reopened task #1: Buy milk")

        code, out, _ = self.run_cli("reopen", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Task #1 is not done.")

        code, out, _ = self.run_cli("remove", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Removed task #1: Buy milk")
        self.assertIn("No tasks yet.", self.run_cli("list")[1])

    def test_unknown_id_returns_error_exit_code(self):
        self.run_cli("add", "Only task")
        for command in ("done", "reopen", "remove"):
            with self.subTest(command=command):
                code, out, err = self.run_cli(command, "99")
                self.assertEqual(code, 1)
                self.assertEqual(out, "")
                self.assertIn("Error: task #99 does not exist.", err)

    def test_clear(self):
        self.run_cli("add", "One")
        self.run_cli("add", "Two")
        self.run_cli("add", "Three")
        self.run_cli("done", "1")
        self.run_cli("done", "3")

        code, out, _ = self.run_cli("clear")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Cleared 2 completed tasks.")
        self.assertEqual([t["title"] for t in json.loads(self.run_cli("list", "--all", "--json")[1])], ["Two"])

        code, out, _ = self.run_cli("clear")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "No completed tasks to clear.")

    # -- storage / environment behaviour -----------------------------------
    def test_file_flag_isolates_databases(self):
        other_db = str(Path(self._tmp.name) / "other.json")
        self.run_cli("add", "In first database")
        self.run_cli("add", "In second database", db=other_db)
        self.assertIn("In first database", self.run_cli("list")[1])
        self.assertNotIn("In second database", self.run_cli("list")[1])
        self.assertIn("In second database", self.run_cli("list", db=other_db)[1])

    def test_tasklite_file_environment_variable(self):
        env_db = str(Path(self._tmp.name) / "env.json")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"TASKLITE_FILE": env_db}):
            code = main(["add", "From environment"], out=out, err=err)
        self.assertEqual(code, 0)
        self.assertTrue(Path(env_db).is_file())

    def test_corrupted_database_reports_error(self):
        Path(self.db).write_text("not json at all", encoding="utf-8")
        code, out, err = self.run_cli("list")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("Error:", err)
        self.assertIn("not valid JSON", err)

    # -- colour handling ---------------------------------------------------
    def test_colour_is_used_on_a_tty(self):
        self.run_cli("add", "Coloured task", "--priority", "high")
        out = TtyStringIO()
        with mock.patch.dict(os.environ, {}, clear=True):
            code = main(["--file", self.db, "list"], out=out, err=io.StringIO())
        self.assertEqual(code, 0)
        self.assertIn("\033[", out.getvalue())

    def test_no_color_environment_variable_disables_colour(self):
        self.run_cli("add", "Coloured task")
        out = TtyStringIO()
        with mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            code = main(["--file", self.db, "list"], out=out, err=io.StringIO())
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", out.getvalue())

    def test_no_color_flag_disables_colour(self):
        self.run_cli("add", "Coloured task")
        out = TtyStringIO()
        with mock.patch.dict(os.environ, {}, clear=True):
            code = main(["--file", self.db, "--no-color", "list"], out=out, err=io.StringIO())
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", out.getvalue())

    def test_non_tty_output_has_no_escape_codes(self):
        self.run_cli("add", "Plain task")
        code, out, _ = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertNotIn("\033[", out)


if __name__ == "__main__":
    unittest.main()
