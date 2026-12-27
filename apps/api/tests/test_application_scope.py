import pytest
from intibak_api.agents.scope import OutOfDefaultFlowError, assert_default_flow, is_default_flow
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import Application, Institution, Program, Role, User
from intibak_api.seed import seed_fake_data
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError


@pytest.mark.parametrize("kind", ["muafiyet", "dgs", "yatay_gecis", "YATAY-GECIS"])
def test_default_flow_accepts_md6_types(kind: str) -> None:
    accepted = assert_default_flow(kind, degree_level="bachelor")
    assert accepted in {"muafiyet", "dgs", "yatay_gecis"}


@pytest.mark.parametrize(
    ("kind", "level"),
    [
        ("lisansustu", "bachelor"),
        ("muafiyet", "master"),
        ("dgs", "phd"),
        ("yatay_gecis", "lisansustu"),
        ("kurum_ici", "bachelor"),
        ("unknown", "bachelor"),
    ],
)
def test_default_flow_rejects_graduate_and_unknown(kind: str, level: str) -> None:
    with pytest.raises(OutOfDefaultFlowError):
        assert_default_flow(kind, degree_level=level)
    assert is_default_flow(kind, degree_level=level) is False


def test_seed_application_is_muafiyet() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    seed_fake_data(session)
    application = session.scalar(select(Application))
    assert application is not None
    assert application.application_type == "muafiyet"


def test_application_type_column_and_index_exist() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    columns = {column["name"] for column in inspect(engine).get_columns("applications")}
    assert "application_type" in columns
    indexes = {index["name"] for index in inspect(engine).get_indexes("applications")}
    assert "ix_applications_application_type" in indexes


def test_database_rejects_lisansustu_application_type() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    role = Role(name="student")
    session.add(role)
    session.flush()
    user = User(role_id=role.id, auth_subject="scope-student")
    institution = Institution(name="Scope Uni")
    session.add_all([user, institution])
    session.flush()
    program = Program(institution_id=institution.id, name="CENG", degree_level="bachelor")
    session.add(program)
    session.flush()
    session.add(
        Application(
            user_id=user.id,
            target_program_id=program.id,
            application_type="lisansustu",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()
