"""JSON-backed persistence for tasklite tasks."""

from __future__ import annotations

import json
import os
import platform
import tempfile
from pathlib import Path
from typing import Any, Dict, Union

SCHEMA_VERSION = 1
DATA_FILE_NAME = "tasks.json"


class StorageError(RuntimeError):
    """Raised when the task database cannot be read or written."""


def default_data_dir() -> Path:
    """Return the per-user directory where tasklite keeps its data."""
    override = os.environ.get("TASKLITE_HOME")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base) / "tasklite"
        return Path.home() / "AppData" / "Roaming" / "tasklite"
    if platform.system() == "Darwin":
        return Path.home() / "Library" / "Application Support" / "tasklite"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "tasklite"


def default_data_file() -> Path:
    """Return the path of the task database (``TASKLITE_FILE`` wins if set)."""
    override = os.environ.get("TASKLITE_FILE")
    if override:
        return Path(override).expanduser()
    return default_data_dir() / DATA_FILE_NAME


def empty_state() -> Dict[str, Any]:
    """Return a fresh, empty database document."""
    return {"version": SCHEMA_VERSION, "next_id": 1, "tasks": []}


class TaskStorage:
    """Read and write the task database as a small JSON document."""

    def __init__(self, path: Union[str, "os.PathLike[str]"]) -> None:
        self.path = Path(path)

    def load(self) -> Dict[str, Any]:
        """Load the database. A missing or empty file yields an empty state."""
        if not self.path.exists():
            return empty_state()
        try:
            raw = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"cannot read task file {self.path}: {exc}") from exc
        if not raw.strip():
            return empty_state()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StorageError(f"task file {self.path} is not valid JSON: {exc}") from exc
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise StorageError(f"task file {self.path} has an unexpected structure")
        data.setdefault("version", SCHEMA_VERSION)
        data.setdefault("next_id", 1)
        return data

    def save(self, state: Dict[str, Any]) -> None:
        """Write the database atomically, creating parent directories as needed."""
        tmp_name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                dir=str(self.path.parent), prefix=".tasks-", suffix=".tmp"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(state, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp_name, self.path)
            except BaseException:
                if os.path.exists(tmp_name):
                    try:
                        os.unlink(tmp_name)
                    except OSError:
                        pass
                raise
        except OSError as exc:
            raise StorageError(f"cannot write task file {self.path}: {exc}") from exc
