from __future__ import annotations

import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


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


def table_row_counts(engine: Engine) -> dict[str, int]:
    inspector = inspect(engine)
    counts: dict[str, int] = {}
    with engine.connect() as connection:
        for table in sorted(inspector.get_table_names()):
            quoted = engine.dialect.identifier_preparer.quote(table)
            counts[table] = int(
                connection.execute(text(f"SELECT COUNT(*) FROM {quoted}")).scalar_one()
            )
    return counts


def compare_row_counts(source: dict[str, int], restored: dict[str, int]) -> list[str]:
    problems: list[str] = []
    for table in sorted(source.keys() | restored.keys()):
        if table not in restored:
            problems.append(f"{table}: missing after restore")
        elif table not in source:
            problems.append(f"{table}: unexpected table after restore")
        elif source[table] != restored[table]:
            problems.append(f"{table}: {source[table]} != {restored[table]}")
    return problems
