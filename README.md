# tasklite

[![CI](https://github.com/jeremy1717/tasklite/actions/workflows/ci.yml/badge.svg)](https://github.com/jeremy1717/tasklite/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> A tiny, zero-dependency command-line task manager.

English | [简体中文](README.zh-CN.md)

`tasklite` keeps your to-do list in a single JSON file and gives you a handful of
fast commands to add, finish and clean up tasks — no account, no sync, no
dependencies.

## Features

- **Zero dependencies** — pure Python standard library; runs anywhere Python 3.10+ is available.
- **Simple commands** — `add`, `list`, `done`, `reopen`, `remove`, `clear`.
- **Priorities and filters** — `low` / `medium` / `high`, filter by status or priority.
- **Script friendly** — `list --json` for machine-readable output and meaningful exit codes.
- **Safe storage** — atomic JSON writes in a human-readable data file.
- **Colour when it should be** — colours on terminals, honours [`NO_COLOR`](https://no-color.org/) and `--no-color`.
- **Tested and cross-platform** — unit test suite with CI on Linux, macOS and Windows.

## Installation

### From source

```bash
git clone https://github.com/jeremy1717/tasklite.git
cd tasklite
python -m pip install -e .
```

Or run it straight from a clone without installing anything:

```bash
python -m tasklite --help
```

Requirements: Python 3.10 or newer.

## Quick start

```console
$ tasklite add "Write weekly report" --priority high
Added task #1: Write weekly report [high]
$ tasklite add "Buy milk"
Added task #2: Buy milk [medium]
$ tasklite add "Read a book" --priority low
Added task #3: Read a book [low]
$ tasklite done 2
Completed task #2: Buy milk
$ tasklite list
[ ] #1  Write weekly report  (high, created 2026-12-30)
[ ] #3  Read a book  (low, created 2026-12-30)

2 pending tasks, 1 done
$ tasklite list --all
[ ] #1  Write weekly report  (high, created 2026-12-30)
[x] #2  Buy milk  (medium, done 2026-12-30)
[ ] #3  Read a book  (low, created 2026-12-30)

2 pending tasks, 1 done
```

## Usage

```text
tasklite [--version] [--file PATH] [--no-color] <command> ...
```

| Command | Description |
| --- | --- |
| `tasklite add TITLE... [-p PRIORITY]` | Add a task. Priority is `low`, `medium` (default) or `high`. |
| `tasklite list [-a \| -d] [-p PRIORITY] [--json]` | List pending tasks. `-a/--all` includes completed tasks, `-d/--done` shows only completed tasks. |
| `tasklite done ID` | Mark a task as done. |
| `tasklite reopen ID` | Move a completed task back to pending. |
| `tasklite remove ID` | Delete a task. |
| `tasklite clear` | Delete all completed tasks. |

Global options:

| Option | Description |
| --- | --- |
| `--file PATH` | Use a specific task database instead of the default one. |
| `--no-color` | Disable coloured output. |
| `--version` | Print the version and exit. |

### Examples

```bash
# Add a high-priority task
tasklite add "Ship the release" --priority high

# Only high-priority pending tasks, as JSON
tasklite list --priority high --json

# Finish task #3 and delete everything that is completed
tasklite done 3
tasklite clear
```

## Data storage

Tasks are stored as a small JSON document (`tasks.json`) in a per-user data
directory:

| Platform | Default location |
| --- | --- |
| Windows | `%APPDATA%\tasklite\tasks.json` |
| macOS | `~/Library/Application Support/tasklite/tasks.json` |
| Linux | `$XDG_DATA_HOME/tasklite/tasks.json` (or `~/.local/share/tasklite/tasks.json`) |

Override the location with any of:

- `--file PATH` — highest precedence.
- `TASKLITE_FILE` — full path to the database file.
- `TASKLITE_HOME` — directory that holds `tasks.json`.

## Project structure

```text
tasklite/
├── .github/              # CI workflow, issue forms, PR template, Dependabot
├── tasklite/             # Python package
│   ├── __init__.py       # version information
│   ├── __main__.py       # `python -m tasklite` entry point
│   ├── cli.py            # argument parser, command handlers, formatting
│   ├── manager.py        # task operations and filtering
│   ├── models.py         # Task dataclass and serialisation
│   └── storage.py        # atomic JSON persistence
├── tests/                # unittest suite (pytest compatible)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"

python -m unittest discover -v   # or: python -m pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

[MIT](LICENSE) © 2026 Jack Mart
