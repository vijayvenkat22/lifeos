from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import get_current_claims
from app.db.provisioning import provision_user
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1", tags=["identity"])


@router.get("/me")
def me(
    claims: Annotated[dict, Depends(get_current_claims)],
    db: Annotated[Session, Depends(get_db_session)],
) -> dict:
    user, workspace, membership = provision_user(db, claims)

    return {
        "user": {
            "id": str(user.id),
            "cognito_sub": user.cognito_sub,
            "email": user.email,
            "display_name": user.display_name,
        },
        "workspace": {
            "id": str(workspace.id),
            "name": workspace.name,
            "type": workspace.workspace_type,
            "role": membership.role,
        },
    }
