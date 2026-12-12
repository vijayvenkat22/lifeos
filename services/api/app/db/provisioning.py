from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User, Workspace, WorkspaceMember


def provision_user(
    db: Session, claims: dict
) -> tuple[User, Workspace, WorkspaceMember]:
    cognito_sub = claims["sub"]
    user = db.scalar(select(User).where(User.cognito_sub == cognito_sub))

    if user is None:
        user = User(
            cognito_sub=cognito_sub,
            email=claims.get("email"),
            display_name=claims.get("username") or claims.get("email"),
        )
        db.add(user)
        db.flush()

        workspace = Workspace(
            name="Personal workspace",
            owner_user_id=user.id,
            workspace_type="personal",
        )
        db.add(workspace)
        db.flush()

        membership = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role="owner",
            status="active",
        )
        db.add(membership)
        db.commit()
        db.refresh(user)
        db.refresh(workspace)
        db.refresh(membership)
        return user, workspace, membership

    membership = db.scalar(
        select(WorkspaceMember)
        .where(WorkspaceMember.user_id == user.id)
        .where(WorkspaceMember.status == "active")
    )
    if membership is None:
        raise RuntimeError("User has no active workspace")

    workspace = db.get(Workspace, membership.workspace_id)
    if workspace is None:
        raise RuntimeError("User workspace is missing")

    return user, workspace, membership
