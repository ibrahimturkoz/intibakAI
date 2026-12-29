from intibak_api.config import get_settings
from intibak_api.crypto.fields import configure_field_encryption
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.retention.anonymize import anonymize_expired_records
from intibak_api.storage.factory import create_storage


def main() -> None:
    settings = get_settings()
    if settings.retention_days is None:
        print("anonymized_applications=0 retention_closed=1")
        return
    if settings.field_encryption_key:
        configure_field_encryption(settings.field_encryption_key)
    engine = make_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
    )
    init_db(engine)
    session_factory = make_session_factory(engine)
    storage = create_storage(settings)
    with session_factory() as session:
        count = anonymize_expired_records(session, storage)
    print(f"anonymized_applications={count}")


if __name__ == "__main__":
    main()
