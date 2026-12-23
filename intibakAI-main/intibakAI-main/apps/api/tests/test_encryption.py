from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import Role, User
from sqlalchemy import text


def test_national_id_and_student_number_are_encrypted_at_rest() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    role = Role(name="student")
    user = User(
        role=role,
        auth_subject="enc-student",
        national_id="10000000146",
        student_number="202312345",
        email="enc@example.com",
    )
    session.add_all([role, user])
    session.commit()

    raw = session.execute(text("SELECT national_id, student_number FROM users")).one()
    assert raw[0] != "10000000146"
    assert raw[1] != "202312345"
    assert raw[0] is not None and raw[0].startswith("gAAAA")
    session.refresh(user)
    assert user.national_id == "10000000146"
    assert user.student_number == "202312345"
