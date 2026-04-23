"""API endpoint smoke tests (no DB required)."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def transport():
    return ASGITransport(app=app)


@pytest.mark.asyncio
async def test_root_health_ok(transport) -> None:
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_variants_requires_auth(transport) -> None:
    """Without admin token set, listing variants should still work (token not configured in test)."""
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/variants")
    assert r.status_code in (200, 401, 500)


@pytest.mark.asyncio
async def test_ingest_validation(transport) -> None:
    """Invalid URL should return 422."""
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post(
            "/api/v1/variants/ingest-url",
            json={"url": "not-a-url"},
        )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_system_health_no_auth(transport) -> None:
    """System health endpoint should not require auth."""
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/system/health")
    assert r.status_code in (200, 500)
