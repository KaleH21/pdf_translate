from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from docutranslate.contracts import ModelStatus, Problem
from docutranslate.database import create_sqlite_engine
from docutranslate.http_limits import BODY_EXCEEDED, RequestLimits
from docutranslate.routes import create_router
from docutranslate.settings import Settings
from docutranslate.technical_routes import create_technical_router
from docutranslate.translation.local_model import model_status


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


router = APIRouter(prefix="/api/v1")


@router.get("/health", tags=["system"])
def health() -> HealthResponse:
    return HealthResponse()


def create_app(
    settings: Settings | None = None,
    readiness: Callable[[], ModelStatus] | None = None,
) -> FastAPI:
    settings = settings or Settings.from_environment()
    engine = create_sqlite_engine(settings.paths.database)
    app = FastAPI(title="DocuTranslate API", docs_url=None, redoc_url=None)
    app.add_middleware(RequestLimits, settings=settings)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    app.include_router(router)
    app.include_router(create_technical_router(engine, settings))
    app.include_router(
        create_router(engine, settings, readiness or (lambda: model_status(settings)))
    )

    @app.exception_handler(Problem)
    async def problem_handler(_: Request, error: Problem) -> JSONResponse:
        return JSONResponse(error.envelope(), status_code=error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(
        request: Request, _: RequestValidationError
    ) -> JSONResponse:
        return await problem_handler(request, Problem(422, "INVALID_REQUEST"))

    @app.exception_handler(HTTPException)
    async def http_handler(request: Request, error: HTTPException) -> JSONResponse:
        if error.detail == BODY_EXCEEDED:
            problem = Problem(413, "UPLOAD_TOO_LARGE", max_bytes=settings.upload_bytes)
        elif error.status_code == 413:
            problem = Problem(413, "REQUEST_TOO_LARGE")
        else:
            code = "NOT_FOUND" if error.status_code == 404 else "INVALID_REQUEST"
            problem = Problem(error.status_code, code)
        return await problem_handler(request, problem)

    @app.exception_handler(OSError)
    @app.exception_handler(OperationalError)
    async def storage_handler(request: Request, _: Exception) -> JSONResponse:
        return await problem_handler(request, Problem(503, "STORAGE_UNAVAILABLE"))

    return app


app = create_app()
