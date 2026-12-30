# Contributing to tasklite

Thanks for taking the time to improve **tasklite**! Contributions of every size —
bug reports, documentation fixes, new features and tests — are welcome.

## Reporting bugs and requesting features

- Please search the [existing issues](https://github.com/jeremy1717/tasklite/issues)
  first to avoid duplicates.
- Use the issue templates (bug report / feature request) when opening a new issue.
- For security problems, please do **not** open a public issue; contact the
  maintainer privately instead.

## Development setup

tasklite supports Python 3.10 and newer and has **no runtime dependencies**.

```bash
git clone https://github.com/jeremy1717/tasklite.git
cd tasklite

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"
```

You can also run the project without installing it:

```bash
python -m tasklite --help
python -m unittest discover -v   # tests need no extra packages
```

## Project layout

| Path | Purpose |
| --- | --- |
| `tasklite/models.py` | `Task` dataclass and JSON (de)serialisation |
| `tasklite/storage.py` | Atomic JSON persistence and default data paths |
| `tasklite/manager.py` | Task operations (add, complete, reopen, remove, filter) |
| `tasklite/cli.py` | Argument parsing, command handlers and output formatting |
| `tests/` | `unittest` test suite (also runs under `pytest`) |

The CLI layer should stay thin: business rules belong in `manager.py`, data
handling in `storage.py`, and `cli.py` only parses arguments and formats output.

## Running the tests

```bash
python -m unittest discover -v
```

or, with development dependencies installed:

```bash
python -m pytest
```

Please add tests for every behaviour change and make sure the whole suite passes
on your platform before opening a pull request.

## Coding style

- Use only the Python standard library at runtime.
- Follow [PEP 8](https://peps.python.org/pep-0008/) and the existing code style
  (4-space indentation, type hints, short docstrings).
- Keep user-facing CLI output in English, plain ASCII and script friendly.
- Write clear commit messages using
  [Conventional Commits](https://www.conventionalcommits.org/):

  ```text
  feat(cli): add --priority filter to list
  fix(storage): keep original file when an atomic write fails
  docs: describe the TASKLITE_HOME variable
  test: cover reopening a completed task
  ```

## Pull requests

1. Fork the repository and create a topic branch:
   `git switch -c feat/my-new-feature`.
2. Make your change, add tests and run the test suite.
3. Update `CHANGELOG.md` under the `[Unreleased]` section for user-facing changes.
4. Open a pull request and fill in the pull request template.

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).
