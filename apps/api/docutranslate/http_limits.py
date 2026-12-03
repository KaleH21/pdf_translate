import asyncio

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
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
        if scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return

        allowance = self.settings.upload_bytes + 64 * 1024 if is_upload else 5_000_000
        size_error = Problem(
            413,
            "UPLOAD_TOO_LARGE" if is_upload else "REQUEST_TOO_LARGE",
            max_bytes=self.settings.upload_bytes if is_upload else allowance,
        )
        length = headers.get("content-length", "")
        if length.isdecimal() and int(length) > allowance:
            await JSONResponse(size_error.envelope(), status_code=413)(
                scope, receive, send
            )
            return
        if is_upload and self.uploads.locked():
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
                if is_upload:
                    raise MultiPartException(BODY_EXCEEDED)
                raise HTTPException(413, "REQUEST_TOO_LARGE")
            return message

        if is_upload:
            async with self.uploads:
                await self.app(scope, bounded_receive, send)
        else:
            await self.app(scope, bounded_receive, send)
