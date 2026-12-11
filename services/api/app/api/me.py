from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.auth import get_current_claims

router = APIRouter(prefix="/api/v1", tags=["identity"])


@router.get("/me")
def me(claims: Annotated[dict, Depends(get_current_claims)]) -> dict:
    return {
        "sub": claims["sub"],
        "username": claims.get("username"),
        "token_use": claims["token_use"],
    }
