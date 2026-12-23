from intibak_api.config import get_settings
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.retention.anonymize import anonymize_expired_records
from intibak_api.storage.local import LocalFileStorage


def main() -> None:
    settings = get_settings()
    engine = make_engine(settings.database_url)
    init_db(engine)
    session_factory = make_session_factory(engine)
    storage = LocalFileStorage(settings.storage_path)
    with session_factory() as session:
        count = anonymize_expired_records(session, storage)
    print(f"anonymized_applications={count}")


if __name__ == "__main__":
    main()
