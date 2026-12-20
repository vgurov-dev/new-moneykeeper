# tests/test_auth_service.py
from datetime import UTC, datetime, timedelta

import pyotp
import pytest

from app.modules.auth.models import AuthPreSession, AuthSession
from app.modules.auth.service import AuthService, InvalidCredentialsError, InvalidTotpError
from app.modules.users.models import User
from tests.totp_helpers import fernet_box, make_user_service

PASSWORD = "s3cret-pass-phrase"
NOW = datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC)


class FakeSessionRepo:
    def __init__(self) -> None:
        self.items: dict[str, AuthSession] = {}

    async def add(self, s: AuthSession) -> AuthSession:
        self.items[s.token_hash] = s
        return s

    async def get_by_token_hash(self, token_hash: str) -> AuthSession | None:
        return self.items.get(token_hash)


class FakePreSessionRepo:
    def __init__(self) -> None:
        self.items: dict[str, AuthPreSession] = {}

    async def add(self, s: AuthPreSession) -> AuthPreSession:
        self.items[s.token_hash] = s
        return s

    async def get_by_token_hash(self, token_hash: str) -> AuthPreSession | None:
        return self.items.get(token_hash)


async def make() -> tuple[AuthService, FakeSessionRepo, FakePreSessionRepo, User]:
    users = make_user_service()
    user = await users.create("me@example.com", PASSWORD)
    sessions = FakeSessionRepo()
    pre = FakePreSessionRepo()
    return AuthService(users, sessions, pre), sessions, pre, user


async def test_login_returns_token_and_stores_only_hash() -> None:
    svc, sessions, pre, _ = await make()
    result = await svc.login("Me@Example.com", PASSWORD)
    assert result.kind == "session"
    assert result.token not in sessions.items
    assert len(sessions.items) == 1
    assert len(pre.items) == 0


async def test_wrong_password() -> None:
    svc, _, _, _ = await make()
    with pytest.raises(InvalidCredentialsError):
        await svc.login("me@example.com", "wrong-password-123")


async def test_unknown_email_same_error() -> None:
    svc, _, _, _ = await make()
    with pytest.raises(InvalidCredentialsError):
        await svc.login("nobody@example.com", PASSWORD)


async def test_inactive_user_rejected() -> None:
    svc, _, _, user = await make()
    user.is_active = False
    with pytest.raises(InvalidCredentialsError):
        await svc.login("me@example.com", PASSWORD)


async def test_authenticate_valid_token() -> None:
    svc, _, _, user = await make()
    result = await svc.login("me@example.com", PASSWORD)
    auth_user = await svc.authenticate(result.token)
    assert auth_user is not None
    assert auth_user.id == user.id


async def test_authenticate_unknown_token() -> None:
    svc, _, _, _ = await make()
    assert await svc.authenticate("garbage") is None


async def test_authenticate_expired() -> None:
    svc, sessions, _, _ = await make()
    result = await svc.login("me@example.com", PASSWORD)
    s = next(iter(sessions.items.values()))
    s.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    assert await svc.authenticate(result.token) is None


async def test_logout_revokes() -> None:
    svc, _, _, _ = await make()
    result = await svc.login("me@example.com", PASSWORD)
    await svc.logout(result.token)
    assert await svc.authenticate(result.token) is None


async def test_two_step_login_and_totp_replay() -> None:
    users = make_user_service()
    user = await users.create("me@example.com", PASSWORD)
    await users.begin_totp_setup(user)
    assert user.totp_secret_enc is not None
    secret = fernet_box().decrypt(user.totp_secret_enc)
    code = pyotp.TOTP(secret).at(NOW)
    await users.enable_totp(user, code, now=NOW)

    sessions = FakeSessionRepo()
    pre = FakePreSessionRepo()
    svc = AuthService(users, sessions, pre)

    first = await svc.login("me@example.com", PASSWORD)
    assert first.kind == "need_totp"
    assert len(pre.items) == 1
    assert len(sessions.items) == 0

    later = NOW + timedelta(seconds=30)
    next_code = pyotp.TOTP(secret).at(later)
    session_token = await svc.complete_login_totp(first.token, next_code, now=later)
    assert len(sessions.items) == 1
    assert await svc.authenticate(session_token) is not None

    with pytest.raises(InvalidTotpError):
        await svc.complete_login_totp(first.token, next_code, now=later)
