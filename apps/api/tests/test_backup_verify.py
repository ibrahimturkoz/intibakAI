from intibak_api.db import make_engine
from intibak_api.ops.backup import compare_row_counts, table_row_counts
from sqlalchemy import text


def test_table_row_counts_counts_every_table() -> None:
    engine = make_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE a (id INTEGER)"))
        connection.execute(text("CREATE TABLE b (id INTEGER)"))
        connection.execute(text("INSERT INTO a VALUES (1), (2)"))
    assert table_row_counts(engine) == {"a": 2, "b": 0}


def test_compare_row_counts_matches() -> None:
    assert compare_row_counts({"a": 2, "b": 0}, {"a": 2, "b": 0}) == []


def test_compare_row_counts_reports_differences() -> None:
    problems = compare_row_counts({"a": 2, "b": 1}, {"a": 3, "c": 0})
    assert problems == [
        "a: 2 != 3",
        "b: missing after restore",
        "c: unexpected table after restore",
    ]
