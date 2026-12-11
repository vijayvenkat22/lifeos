from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException

from app.core.config import Settings, get_settings


@lru_cache
def get_jwk_client(jwks_url: str):
    return jwt.PyJWKClient(jwks_url, cache_keys=True)


SettingsDependency = Annotated[Settings, Depends(get_settings)]


def get_current_claims(
    settings: SettingsDependency,
    authorization: Annotated[str | None, Header()] = None,
) -> dict:
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing access token")

    token = authorization.removeprefix("Bearer ").strip()

    try:
        signing_key = get_jwk_client(
            settings.cognito_jwks_url
        ).get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=settings.cognito_issuer,
            options={"verify_aud": False},
        )
    except (jwt.PyJWTError, jwt.PyJWKClientError):
        raise HTTPException(status_code=401, detail="Invalid access token")

    if claims.get("token_use") != "access":
        raise HTTPException(status_code=401, detail="Invalid access token")

    if claims.get("client_id") != settings.cognito_app_client_id:
        raise HTTPException(status_code=401, detail="Invalid access token")

    return claims
