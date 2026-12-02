from typing import Literal

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


router = APIRouter(prefix="/api/v1")


@router.get("/health", tags=["system"])
def health() -> HealthResponse:
    return HealthResponse()


app = FastAPI(title="DocuTranslate API", docs_url=None, redoc_url=None)
app.include_router(router)
