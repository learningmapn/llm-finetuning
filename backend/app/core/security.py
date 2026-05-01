from __future__ import annotations

import hmac

from fastapi import HTTPException, Request, status

from .config import get_settings


def _extract_token(request: Request) -> str | None:
    auth = request.headers.get("Authorization") or request.headers.get("authorization")
    if auth:
        parts = auth.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1]
    return request.query_params.get("token")


async def require_token(request: Request) -> None:
    settings = get_settings()
    token = _extract_token(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API token")
    if not hmac.compare_digest(token, settings.app_api_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API token")


def verify_token_value(token: str | None) -> bool:
    if not token:
        return False
    return hmac.compare_digest(token, get_settings().app_api_token)
