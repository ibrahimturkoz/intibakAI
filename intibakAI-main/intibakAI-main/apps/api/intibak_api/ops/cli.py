import argparse
from pathlib import Path

from intibak_api.config import get_settings
from intibak_api.crypto.fields import configure_field_encryption
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.ops.backup import BackupError, backup_database, restore_database
from intibak_api.ops.explain import explain_application_indexes, plans_use_indexes
from intibak_api.seed import seed_fake_data


def main() -> None:
    parser = argparse.ArgumentParser(description="IntibakAI database operations")
    parser.add_argument("command", choices=("seed", "explain", "backup", "restore-test"))
    parser.add_argument("--dump", default="")
    parser.add_argument("--out", default="./data/backups")
    args = parser.parse_args()

    settings = get_settings()
    if settings.field_encryption_key:
        configure_field_encryption(settings.field_encryption_key)
    elif args.command in {"seed"}:
        raise SystemExit("FIELD_ENCRYPTION_KEY is required for seed")

    engine = make_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
    )

    if args.command == "seed":
        init_db(engine)
        session_factory = make_session_factory(engine)
        with session_factory() as session:
            result = seed_fake_data(session)
        print(f"seeded student_id={result['student_id']}")
        return

    if args.command == "explain":
        plans = explain_application_indexes(engine, user_id="00000000-0000-0000-0000-000000000001")
        for name, plan in plans.items():
            print(f"[{name}]\n{plan}")
        if not plans_use_indexes(plans):
            raise SystemExit("EXPLAIN did not show index usage")
        print("explain_ok=1")
        return

    if args.command == "backup":
        try:
            path = backup_database(_libpq_url(settings.database_url), args.out)
        except BackupError as exc:
            raise SystemExit(str(exc)) from exc
        print(f"backup_path={path}")
        return

    dump = Path(args.dump)
    if not dump.exists():
        raise SystemExit("restore-test requires --dump")
    try:
        restore_database(_libpq_url(settings.database_url), dump)
    except BackupError as exc:
        raise SystemExit(str(exc)) from exc
    print("restore_ok=1")


def _libpq_url(database_url: str) -> str:
    return database_url.replace("postgresql+psycopg://", "postgresql://")


if __name__ == "__main__":
    main()
