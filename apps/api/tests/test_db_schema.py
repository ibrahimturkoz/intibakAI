from pathlib import Path

from alembic import command
from alembic.config import Config
from intibak_api.db import init_db, make_engine
from intibak_api.models import Base
from sqlalchemy import inspect

EXPECTED_TABLES = {
    "users",
    "roles",
    "institutions",
    "programs",
    "courses",
    "syllabi",
    "applications",
    "documents",
    "extractions",
    "matches",
    "decisions",
    "reports",
    "audit_logs",
    "regulation_rules",
}


def test_metadata_contains_required_tables() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES.issubset(tables)
    user_columns = {column["name"] for column in inspect(engine).get_columns("users")}
    required = {"id", "created_at", "updated_at", "deleted_at", "national_id", "student_number"}
    assert required <= user_columns
    pk = inspect(engine).get_pk_constraint("users")
    assert pk["constrained_columns"] == ["id"]


def test_application_indexes_exist() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    indexes = {index["name"] for index in inspect(engine).get_indexes("applications")}
    assert "ix_applications_status" in indexes
    assert "ix_applications_user_id" in indexes
    assert "ix_applications_created_at" in indexes
    assert "ix_applications_application_type" in indexes
    columns = {column["name"] for column in inspect(engine).get_columns("applications")}
    assert "application_type" in columns


def test_alembic_upgrade_and_downgrade(tmp_path: Path) -> None:
    db_path = tmp_path / "migrate.db"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    command.upgrade(cfg, "head")
    engine = make_engine(f"sqlite:///{db_path.as_posix()}")
    tables = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES.issubset(tables)
    command.downgrade(cfg, "base")
    tables_after = set(inspect(engine).get_table_names())
    assert EXPECTED_TABLES.isdisjoint(tables_after)
    _ = Base
