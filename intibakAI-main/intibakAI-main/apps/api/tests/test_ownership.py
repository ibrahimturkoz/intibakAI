import pytest
from intibak_api.auth.base import Principal
from intibak_api.authz.ownership import AccessDeniedError, assert_application_access
from intibak_api.db import init_db, make_engine, make_session_factory
from intibak_api.models.entities import Application, Role, User


def test_student_cannot_access_another_students_application() -> None:
    engine = make_engine("sqlite:///:memory:")
    init_db(engine)
    session = make_session_factory(engine)()
    student_role = Role(name="student")
    owner = User(role=student_role, auth_subject="owner", email="owner@example.com")
    application = Application(user=owner, status="draft")
    session.add_all([student_role, owner, application])
    session.commit()

    stranger = Principal(subject="other", role="student", display_name="Other")
    with pytest.raises(AccessDeniedError):
        assert_application_access(stranger, application, owner)

    owner_principal = Principal(subject="owner", role="student", display_name="Owner")
    assert_application_access(owner_principal, application, owner)

    chair = Principal(subject="chair", role="commission_chair", display_name="Chair")
    assert_application_access(chair, application, owner)
