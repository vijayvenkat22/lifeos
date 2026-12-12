from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.models import Base, User, Workspace, WorkspaceMember
from app.db.provisioning import provision_user


def create_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_first_login_provisions_personal_workspace() -> None:
    engine, db = create_session()

    user, workspace, membership = provision_user(
        db,
        {
            "sub": "cognito-user-1",
            "email": "one@example.com",
            "username": "one",
        },
    )

    assert user.cognito_sub == "cognito-user-1"
    assert workspace.workspace_type == "personal"
    assert workspace.owner_user_id == user.id
    assert membership.user_id == user.id
    assert membership.role == "owner"

    engine.dispose()


def test_repeated_login_is_idempotent() -> None:
    engine, db = create_session()
    claims = {"sub": "cognito-user-1", "email": "one@example.com"}

    first_user, first_workspace, _ = provision_user(db, claims)
    second_user, second_workspace, _ = provision_user(db, claims)

    assert second_user.id == first_user.id
    assert second_workspace.id == first_workspace.id
    assert (
        db.scalar(select(User).where(User.cognito_sub == "cognito-user-1")) is not None
    )
    assert len(db.scalars(select(User)).all()) == 1
    assert len(db.scalars(select(Workspace)).all()) == 1
    assert len(db.scalars(select(WorkspaceMember)).all()) == 1

    engine.dispose()


def test_two_cognito_users_receive_separate_workspaces() -> None:
    engine, db = create_session()

    user_a, workspace_a, _ = provision_user(db, {"sub": "cognito-user-a"})
    user_b, workspace_b, _ = provision_user(db, {"sub": "cognito-user-b"})

    assert user_a.id != user_b.id
    assert workspace_a.id != workspace_b.id

    memberships = db.scalars(select(WorkspaceMember)).all()
    assert {member.user_id for member in memberships} == {user_a.id, user_b.id}

    engine.dispose()
