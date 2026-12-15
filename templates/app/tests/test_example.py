import pytest


@pytest.mark.asyncio
async def test_list_items_empty(app_with_db):
    resp = await app_with_db.get("/api/v1/example/items")
    assert resp.status_code == 200
    body = resp.json()
    assert body["items"] == []


@pytest.mark.asyncio
async def test_create_item(app_with_db):
    resp = await app_with_db.post("/api/v1/example/items", json={"title": "demo"})
    assert resp.status_code == 201
    assert resp.json()["title"] == "demo"
