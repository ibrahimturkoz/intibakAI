from sqlalchemy import text
from sqlalchemy.engine import Engine

INDEX_CHECKS: tuple[tuple[str, str], ...] = (
    (
        "status",
        "SELECT id FROM applications WHERE status = 'draft'",
    ),
    (
        "user_id",
        "SELECT id FROM applications WHERE user_id = :user_id",
    ),
    (
        "created_at",
        "SELECT id FROM applications WHERE created_at >= :created_at",
    ),
)


def explain_application_indexes(engine: Engine, user_id: str) -> dict[str, str]:
    dialect = engine.dialect.name
    prefix = "EXPLAIN QUERY PLAN " if dialect == "sqlite" else "EXPLAIN "
    plans: dict[str, str] = {}
    with engine.connect() as connection:
        if dialect == "postgresql":
            connection.execute(text("SET enable_seqscan = off"))
        for name, sql in INDEX_CHECKS:
            params: dict[str, object] = {}
            if ":user_id" in sql:
                params["user_id"] = user_id
            if ":created_at" in sql:
                params["created_at"] = "2020-01-01"
            rows = connection.execute(text(prefix + sql), params).all()
            plans[name] = "\n".join(str(tuple(row)) for row in rows)
    return plans


def plans_use_indexes(plans: dict[str, str]) -> bool:
    expected = {
        "status": "ix_applications_status",
        "user_id": "ix_applications_user_id",
        "created_at": "ix_applications_created_at",
    }
    for key, index_name in expected.items():
        plan = plans.get(key, "").lower()
        if index_name not in plan and "index" not in plan:
            return False
    return True
