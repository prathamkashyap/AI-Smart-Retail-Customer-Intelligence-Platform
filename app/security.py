from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Response, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings

operator_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def has_operator_access(key: Annotated[str | None, Security(operator_key_header)]) -> bool:
    if key is None:
        return False
    if settings.API_KEY and key.isascii() and compare_digest(key, settings.API_KEY.get_secret_value()):
        return True
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid operator key.")


def require_operator(response: Response, authorized: Annotated[bool, Depends(has_operator_access)]) -> None:
    if not authorized:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Operator key required.")
    response.headers["Cache-Control"] = "no-store"
