from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import httpx
import pyotp
import pytest
import time_machine

from app.main import app
from app.modules.auth.deps import PREAUTH_COOKIE_NAME, get_auth_service
from app.modules.auth.service import AuthService
from app.modules.users.deps import get_user_service
from tests.test_auth_service import PASSWORD, FakePreSessionRepo, FakeSessionRepo
from tests.totp_helpers import fernet_box, make_user_service

NOW = datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    users = make_user_service()
    await users.create("me@example.com", PASSWORD)
    svc = AuthService(users, FakeSessionRepo(), FakePreSessionRepo())
    app.dependency_overrides[get_auth_service] = lambda: svc
    app.dependency_overrides[get_user_service] = lambda: users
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


async def test_totp_setup_confirm_and_two_step_login() -> None:
    users = make_user_service()
    user = await users.create("me@example.com", PASSWORD)
    sessions = FakeSessionRepo()
    pre = FakePreSessionRepo()
    svc = AuthService(users, sessions, pre)
    app.dependency_overrides[get_auth_service] = lambda: svc
    app.dependency_overrides[get_user_service] = lambda: users
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            with time_machine.travel(NOW, tick=False):
                await client.post(
                    "/auth/login", json={"email": "me@example.com", "password": PASSWORD}
                )
                setup = await client.post("/auth/totp/setup")
                assert setup.status_code == 200
                assert setup.json()["otpauth_uri"].startswith("otpauth://totp/")
                assert user.totp_secret_enc is not None
                secret = fernet_box().decrypt(user.totp_secret_enc)
                code = pyotp.TOTP(secret).at(NOW)
                confirm = await client.post("/auth/totp/confirm", json={"code": code})
                assert confirm.status_code == 204
                assert user.totp_enabled is True

            client.cookies.clear()
            with time_machine.travel(NOW + timedelta(seconds=30), tick=False):
                login = await client.post(
                    "/auth/login", json={"email": "me@example.com", "password": PASSWORD}
                )
                assert login.status_code == 200
                assert login.json() == {"status": "need_totp"}
                assert PREAUTH_COOKIE_NAME in client.cookies

                step_code = pyotp.TOTP(secret).at(NOW + timedelta(seconds=30))
                done = await client.post("/auth/login/totp", json={"code": step_code})
                assert done.status_code == 204
                assert "session" in done.headers.get("set-cookie", "").lower() or (
                    "session" in client.cookies
                )
                me = await client.get("/auth/me")
                assert me.status_code == 200
                assert me.json()["email"] == "me@example.com"
    finally:
        app.dependency_overrides.clear()
