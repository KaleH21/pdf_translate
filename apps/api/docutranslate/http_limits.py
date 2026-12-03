import asyncio

from starlette.datastructures import Headers
from starlette.formparsers import MultiPartException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from docutranslate.contracts import Problem
from docutranslate.settings import Settings

BODY_EXCEEDED = "docutranslate_request_body_limit"


class RequestLimits:
    def __init__(self, app: ASGIApp, settings: Settings):
        self.app = app
        self.settings = settings
        self.uploads = asyncio.Semaphore(2)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        origin = headers.get("origin")
        if origin and origin not in self.settings.origins:
            error = Problem(403, "ORIGIN_NOT_ALLOWED")
            await JSONResponse(error.envelope(), status_code=403)(scope, receive, send)
            return

        is_upload = (
            scope["method"] == "POST" and scope["path"] == "/api/v1/documents/upload"
        )
        if not is_upload:
            await self.app(scope, receive, send)
            return

        allowance = self.settings.upload_bytes + 64 * 1024
        length = headers.get("content-length", "")
        if length.isdecimal() and int(length) > allowance:
            error = Problem(
                413, "UPLOAD_TOO_LARGE", max_bytes=self.settings.upload_bytes
            )
            await JSONResponse(error.envelope(), status_code=413)(scope, receive, send)
            return
        if self.uploads.locked():
            error = Problem(503, "STORAGE_UNAVAILABLE")
            await JSONResponse(error.envelope(), status_code=503)(scope, receive, send)
            return

        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > allowance:
                # Starlette closes staged multipart files when this exception is raised.
                raise MultiPartException(BODY_EXCEEDED)
            return message

        async with self.uploads:
            await self.app(scope, bounded_receive, send)
