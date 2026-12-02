import asyncio

from httpx import ASGITransport, AsyncClient

from docutranslate.main import app


def test_versioned_health_route() -> None:
    async def request_health() -> None:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://127.0.0.1"
        ) as client:
            response = await client.get("/api/v1/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    asyncio.run(request_health())
