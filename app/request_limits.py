from fastapi import HTTPException
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors import error_payload

MAX_IMAGE_BYTES = 5 * 1024 * 1024
BODY_LIMITS = {
    "/api/v1/classify-product": MAX_IMAGE_BYTES + 64 * 1024,
    "/api/v1/visual-search": MAX_IMAGE_BYTES + 64 * 1024,
    "/api/v1/analyze-sentiment": 64 * 1024,
    "/api/v1/chatbot": 64 * 1024,
    "/classify-product": MAX_IMAGE_BYTES + 64 * 1024,
    "/visual-search": MAX_IMAGE_BYTES + 64 * 1024,
    "/analyze-sentiment": 64 * 1024,
    "/chatbot": 64 * 1024,
}
TOO_LARGE = "Request body exceeds the allowed size."


class InferenceBodyLimitMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        limit = None
        if scope["type"] == "http" and scope["method"] == "POST":
            root_path = scope.get("root_path", "").rstrip("/")
            limit = BODY_LIMITS.get(scope["path"].removeprefix(root_path))
        if limit is None:
            await self.app(scope, receive, send)
            return

        content_length = Headers(scope=scope).get("content-length")
        if content_length is not None and content_length.isdecimal() and len(content_length) <= 20:
            if int(content_length) > limit:
                await JSONResponse(error_payload("request_too_large", TOO_LARGE), status_code=413)(scope, receive, send)
                return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(status_code=413, detail=TOO_LARGE)
            return message

        await self.app(scope, limited_receive, send)
