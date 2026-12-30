# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-30

### Added

- `add`, `list`, `done`, `reopen`, `remove` and `clear` commands.
- Priorities (`low`, `medium`, `high`) with status and priority filters.
- Machine-readable `list --json` output and meaningful exit codes.
- Atomic JSON persistence with `--file`, `TASKLITE_FILE` and `TASKLITE_HOME` overrides.
- Coloured terminal output that honours `NO_COLOR` and `--no-color`.
- `unittest` test suite, GitHub Actions CI and issue/PR templates.

[Unreleased]: https://github.com/jeremy1717/tasklite/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/jeremy1717/tasklite/releases/tag/v0.1.0
