# tests/test_auth_service.py
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.auth.models import AuthSession
from app.modules.auth.service import AuthService, InvalidCredentialsError
from app.modules.users.models import User
from app.modules.users.service import UserService
from tests.fakes import FakeUserRepo

PASSWORD = "s3cret-pass-phrase"


class FakeSessionRepo:
    def __init__(self) -> None:
        self.items: dict[str, AuthSession] = {}

    async def add(self, s: AuthSession) -> AuthSession:
        self.items[s.token_hash] = s
        return s

    async def get_by_token_hash(self, token_hash: str) -> AuthSession | None:
        return self.items.get(token_hash)


async def make() -> tuple[AuthService, FakeSessionRepo, User]:
    users = UserService(FakeUserRepo())
    user = await users.create("me@example.com", PASSWORD)
    sessions = FakeSessionRepo()
    return AuthService(users, sessions), sessions, user


async def test_login_returns_token_and_stores_only_hash() -> None:
    svc, sessions, _ = await make()
    token = await svc.login("Me@Example.com", PASSWORD)
    assert token not in sessions.items
    assert len(sessions.items) == 1


async def test_wrong_password() -> None:
    svc, _, _ = await make()
    with pytest.raises(InvalidCredentialsError):
        await svc.login("me@example.com", "wrong-password-123")


async def test_unknown_email_same_error() -> None:
    svc, _, _ = await make()
    with pytest.raises(InvalidCredentialsError):
        await svc.login("nobody@example.com", PASSWORD)


async def test_inactive_user_rejected() -> None:
    svc, _, user = await make()
    user.is_active = False
    with pytest.raises(InvalidCredentialsError):
        await svc.login("me@example.com", PASSWORD)


async def test_authenticate_valid_token() -> None:
    svc, _, user = await make()
    token = await svc.login("me@example.com", PASSWORD)
    auth_user = await svc.authenticate(token)
    assert auth_user is not None
    assert auth_user.id == user.id


async def test_authenticate_unknown_token() -> None:
    svc, _, _ = await make()
    assert await svc.authenticate("garbage") is None


async def test_authenticate_expired() -> None:
    svc, sessions, _ = await make()
    token = await svc.login("me@example.com", PASSWORD)
    s = next(iter(sessions.items.values()))
    s.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    assert await svc.authenticate(token) is None


async def test_logout_revokes() -> None:
    svc, _, _ = await make()
    token = await svc.login("me@example.com", PASSWORD)
    await svc.logout(token)
    assert await svc.authenticate(token) is None
