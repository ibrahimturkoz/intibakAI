from __future__ import annotations

import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path


class BackupError(RuntimeError):
    """Raised when backup or restore commands cannot run."""


def _require_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise BackupError(f"{name} is not installed")
    return path


def backup_database(database_url: str, output_dir: str | Path) -> Path:
    pg_dump = _require_tool("pg_dump")
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    dump_path = target_dir / f"intibak-{stamp}.dump"
    env = os.environ.copy()
    result = subprocess.run(
        [pg_dump, "--format=custom", "--dbname", database_url, "--file", str(dump_path)],
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise BackupError("pg_dump failed")
    return dump_path


def restore_database(database_url: str, dump_path: str | Path) -> None:
    pg_restore = _require_tool("pg_restore")
    result = subprocess.run(
        [
            pg_restore,
            "--clean",
            "--if-exists",
            "--no-owner",
            "--dbname",
            database_url,
            str(dump_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise BackupError("pg_restore failed")
