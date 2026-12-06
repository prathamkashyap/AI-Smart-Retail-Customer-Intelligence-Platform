from __future__ import annotations

from pydantic import BaseModel
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.observability import request_id_context


class ErrorResponse(BaseModel):
    code: str
    message: str
    request_id: str


class ApiError(HTTPException):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(status_code=status_code, detail=message)


def error_payload(code: str, message: str) -> dict[str, str]:
    return {"code": code, "message": message, "request_id": request_id_context.get()}


async def api_error_handler(_request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse(error_payload(error.code, error.message), status_code=error.status_code)


async def http_error_handler(_request: Request, error: HTTPException) -> JSONResponse:
    code = "http_error"
    if error.status_code == 401:
        code = "authentication_required"
    elif error.status_code == 403:
        code = "forbidden"
    elif error.status_code == 404:
        code = "not_found"
    elif error.status_code == 410:
        code = "retired_endpoint"
    elif error.status_code == 413:
        code = "request_too_large"
    elif error.status_code == 429:
        code = "overloaded"
    elif error.status_code == 503:
        code = "dependency_unavailable"
    message = error.detail if isinstance(error.detail, str) else "Request failed."
    return JSONResponse(error_payload(code, message), status_code=error.status_code)


async def validation_error_handler(_request: Request, _error: RequestValidationError) -> JSONResponse:
    return JSONResponse(error_payload("validation_error", "Request validation failed."), status_code=422)


async def unhandled_error_handler(_request: Request, _error: Exception) -> JSONResponse:
    return JSONResponse(error_payload("internal_error", "An internal error occurred."), status_code=500)
