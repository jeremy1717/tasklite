"""Command-line interface for tasklite."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Optional, Sequence, TextIO

from . import __version__
from .manager import TaskManager, TaskNotFoundError
from .models import DEFAULT_PRIORITY, PRIORITIES, Task
from .storage import StorageError, TaskStorage, default_data_file

ANSI_RESET = "\033[0m"
ANSI_BOLD = "\033[1m"
ANSI_DIM = "\033[2m"
ANSI_RED = "\033[31m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_CYAN = "\033[36m"

_PRIORITY_COLORS = {"high": ANSI_RED, "medium": ANSI_YELLOW, "low": ANSI_CYAN}


class Painter:
    """Apply ANSI styling when colour output is enabled."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def paint(self, text: str, *codes: str) -> str:
        if not self.enabled or not codes:
            return text
        return f"{''.join(codes)}{text}{ANSI_RESET}"


def _stream_supports_color(stream: TextIO) -> bool:
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


def _plural(count: int, singular: str, plural: Optional[str] = None) -> str:
    word = singular if count == 1 else (plural or singular + "s")
    return f"{count} {word}"


def _task_line(task: Task, id_width: int, painter: Painter) -> str:
    if task.done:
        mark = painter.paint("[x]", ANSI_BOLD, ANSI_GREEN)
        title = painter.paint(task.title, ANSI_DIM)
        priority = painter.paint(task.priority, ANSI_DIM)
        done_at = task.completed_at[:10] if task.completed_at else "unknown"
        meta = f"done {done_at}"
    else:
        mark = painter.paint("[ ]", ANSI_BOLD, ANSI_YELLOW)
        title = task.title
        priority = painter.paint(task.priority, ANSI_BOLD, _PRIORITY_COLORS[task.priority])
        meta = f"created {task.created_at[:10]}"
    return f"{mark} #{task.id:<{id_width}}  {title}  ({priority}, {meta})"


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------
def _cmd_add(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    try:
        task = manager.add(" ".join(args.title), priority=args.priority)
    except ValueError as exc:
        print(f"Error: {exc}", file=err)
        return 1
    print(f"Added task #{task.id}: {task.title} [{task.priority}]", file=out)
    return 0


def _cmd_list(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    tasks = manager.filter(status=args.status, priority=args.priority)
    if args.json:
        payload = [task.to_dict() for task in tasks]
        print(json.dumps(payload, ensure_ascii=False, indent=2), file=out)
        return 0
    if not tasks:
        if manager.counts()["total"] == 0 and args.status != "done":
            print('No tasks yet. Add one with: tasklite add "Buy milk"', file=out)
        else:
            print("No tasks found.", file=out)
        return 0
    id_width = max(len(str(task.id)) for task in tasks)
    for task in tasks:
        print(_task_line(task, id_width, painter), file=out)
    counts = manager.counts()
    summary = f"{_plural(counts['pending'], 'pending task')}, {counts['done']} done"
    print(file=out)
    print(painter.paint(summary, ANSI_DIM), file=out)
    return 0


def _cmd_done(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    try:
        task = manager.get(args.id)
    except TaskNotFoundError as exc:
        print(f"Error: {exc}.", file=err)
        return 1
    if task.done:
        print(f"Task #{task.id} is already done.", file=out)
        return 0
    manager.complete(task.id)
    print(f"Completed task #{task.id}: {task.title}", file=out)
    return 0


def _cmd_reopen(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    try:
        task = manager.get(args.id)
    except TaskNotFoundError as exc:
        print(f"Error: {exc}.", file=err)
        return 1
    if not task.done:
        print(f"Task #{task.id} is not done.", file=out)
        return 0
    manager.reopen(task.id)
    print(f"Reopened task #{task.id}: {task.title}", file=out)
    return 0


def _cmd_remove(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    try:
        task = manager.remove(args.id)
    except TaskNotFoundError as exc:
        print(f"Error: {exc}.", file=err)
        return 1
    print(f"Removed task #{task.id}: {task.title}", file=out)
    return 0


def _cmd_clear(
    args: argparse.Namespace,
    manager: TaskManager,
    out: TextIO,
    err: TextIO,
    painter: Painter,
) -> int:
    removed = manager.clear_completed()
    if removed == 0:
        print("No completed tasks to clear.", file=out)
    else:
        print(f"Cleared {_plural(removed, 'completed task')}.", file=out)
    return 0


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    """Create the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="tasklite",
        description="A tiny, zero-dependency command-line task manager.",
        epilog='Run "tasklite <command> --help" for details on a command.',
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--file",
        metavar="PATH",
        help="Path to the task database (default: $TASKLITE_FILE or the user data directory).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable coloured output.",
    )

    sub = parser.add_subparsers(dest="command", metavar="<command>")

    p_add = sub.add_parser("add", help="Add a new task.")
    p_add.add_argument("title", nargs="+", metavar="TITLE", help="Text of the task.")
    p_add.add_argument(
        "-p",
        "--priority",
        choices=PRIORITIES,
        default=DEFAULT_PRIORITY,
        help="Task priority (default: %(default)s).",
    )
    p_add.set_defaults(handler=_cmd_add)

    p_list = sub.add_parser("list", help="List tasks (pending by default).")
    group = p_list.add_mutually_exclusive_group()
    group.add_argument(
        "-a",
        "--all",
        dest="status",
        action="store_const",
        const="all",
        help="Show pending and completed tasks.",
    )
    group.add_argument(
        "-d",
        "--done",
        dest="status",
        action="store_const",
        const="done",
        help="Show completed tasks only.",
    )
    p_list.add_argument(
        "-p",
        "--priority",
        choices=PRIORITIES,
        help="Only show tasks with this priority.",
    )
    p_list.add_argument("--json", action="store_true", help="Print tasks as JSON.")
    p_list.set_defaults(status="pending", handler=_cmd_list)

    p_done = sub.add_parser("done", help="Mark a task as done.")
    p_done.add_argument("id", type=int, metavar="ID", help="Id of the task.")
    p_done.set_defaults(handler=_cmd_done)

    p_reopen = sub.add_parser("reopen", help="Move a completed task back to pending.")
    p_reopen.add_argument("id", type=int, metavar="ID", help="Id of the task.")
    p_reopen.set_defaults(handler=_cmd_reopen)

    p_remove = sub.add_parser("remove", help="Delete a task.")
    p_remove.add_argument("id", type=int, metavar="ID", help="Id of the task.")
    p_remove.set_defaults(handler=_cmd_remove)

    p_clear = sub.add_parser("clear", help="Delete all completed tasks.")
    p_clear.set_defaults(handler=_cmd_clear)

    return parser


def main(
    argv: Optional[Sequence[str]] = None,
    out: Optional[TextIO] = None,
    err: Optional[TextIO] = None,
) -> int:
    """Run the CLI and return a process exit code."""
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = build_parser()
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        parser.print_help(out)
        return 0
    try:
        args = parser.parse_args(args_list)
    except SystemExit as exc:  # --help and --version exit here
        return int(exc.code) if isinstance(exc.code, int) else 0
    if args.command is None:
        parser.print_help(out)
        return 0

    data_file = args.file if args.file else default_data_file()
    painter = Painter(enabled=(not args.no_color) and _stream_supports_color(out))
    try:
        manager = TaskManager(TaskStorage(data_file))
        handler: Any = args.handler
        return int(handler(args, manager, out, err, painter))
    except StorageError as exc:
        print(f"Error: {exc}", file=err)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
