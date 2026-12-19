from collections.abc import AsyncIterator

import httpx
import pytest

from app.main import app
from app.modules.auth.deps import get_auth_service
from app.modules.auth.service import AuthService
from app.modules.users.service import UserService
from tests.fakes import FakeUserRepo
from tests.test_auth_service import PASSWORD, FakeSessionRepo


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    users = UserService(FakeUserRepo())
    await users.create("me@example.com", PASSWORD)
    svc = AuthService(users, FakeSessionRepo())
    app.dependency_overrides[get_auth_service] = lambda: svc
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


async def test_login_sets_cookie(client: httpx.AsyncClient) -> None:
    r = await client.post("/auth/login", json={"email": "me@example.com", "password": PASSWORD})
    assert r.status_code == 204
    assert "httponly" in r.headers["set-cookie"].lower()


async def test_login_bad_password_401(client: httpx.AsyncClient) -> None:
    r = await client.post(
        "/auth/login", json={"email": "me@example.com", "password": "wrong-password-123"}
    )
    assert r.status_code == 401
    assert "set-cookie" not in r.headers


async def test_me_requires_cookie(client: httpx.AsyncClient) -> None:
    assert (await client.get("/auth/me")).status_code == 401


async def test_me_after_login(client: httpx.AsyncClient) -> None:
    await client.post("/auth/login", json={"email": "me@example.com", "password": PASSWORD})
    r = await client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "me@example.com"


async def test_logout_invalidates(client: httpx.AsyncClient) -> None:
    await client.post("/auth/login", json={"email": "me@example.com", "password": PASSWORD})
    assert (await client.post("/auth/logout")).status_code == 204
    assert (await client.get("/auth/me")).status_code == 401
