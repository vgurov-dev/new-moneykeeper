import pytest


@pytest.mark.asyncio
async def test_health(app_with_db):
    resp = await app_with_db.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_ready(app_with_db):
    resp = await app_with_db.get("/ready")
    assert resp.status_code == 200
