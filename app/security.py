from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, Request, Response, Security
from fastapi.security import APIKeyHeader

from app.config import settings
from app.errors import ApiError
from app.rate_limit import public_inference_limiter

operator_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def has_operator_access(key: Annotated[str | None, Security(operator_key_header)]) -> bool:
    if key is None:
        return False
    if settings.API_KEY and key.isascii() and compare_digest(key, settings.API_KEY.get_secret_value()):
        return True
    raise ApiError(401, "invalid_operator_key", "Operator authentication failed.")


def require_operator(response: Response, authorized: Annotated[bool, Depends(has_operator_access)]) -> None:
    if not authorized:
        raise ApiError(401, "operator_key_required", "Operator authentication is required.")
    response.headers["Cache-Control"] = "no-store"


def enforce_public_inference_rate_limit(request: Request) -> None:
    client_id = request.client.host if request.client else "unknown"
    public_inference_limiter.check(client_id)
