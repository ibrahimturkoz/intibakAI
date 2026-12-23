from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import User
from intibak_api.seed import seed_fake_data
from sqlalchemy import select


def test_seed_contains_only_fake_example_data() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    seed_fake_data(session)
    users = session.scalars(select(User)).all()
    assert users
    for user in users:
        assert user.email is not None
        assert user.email.endswith("@example.com")
        if user.national_id is not None:
            assert user.national_id == "10000000146"
        if user.student_number is not None:
            assert user.student_number.startswith("000")
