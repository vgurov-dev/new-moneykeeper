# app/modules/auth/service.py
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Protocol

from app.core.security import hash_password, verify_password
from app.modules.auth.models import AuthSession
from app.modules.users.models import User
from app.modules.users.service import UserService

SESSION_TTL = timedelta(days=7)
_DUMMY_HASH = hash_password("dummy-password-for-timing")


class InvalidCredentialsError(Exception):
    pass


class SessionRepoProtocol(Protocol):
    async def add(self, s: AuthSession) -> AuthSession: ...
    async def get_by_token_hash(self, token_hash: str) -> AuthSession | None: ...


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    def __init__(self, users: UserService, sessions: SessionRepoProtocol) -> None:
        self._users = users
        self._sessions = sessions

    async def login(self, email: str, password: str) -> str:
        user = await self._users.get_by_email(email)
        ok, _ = verify_password(password, user.password_hash if user else _DUMMY_HASH)
        if user is None or not ok or not user.is_active:
            raise InvalidCredentialsError
        token = secrets.token_urlsafe(32)
        await self._sessions.add(
            AuthSession(
                user_id=user.id,
                token_hash=_hash_token(token),
                expires_at=datetime.now(UTC) + SESSION_TTL,
            )
        )
        return token

    async def authenticate(self, token: str) -> User | None:
        s = await self._sessions.get_by_token_hash(_hash_token(token))
        now = datetime.now(UTC)
        if s is None or s.revoked_at is not None or s.expires_at <= now:
            return None
        user = await self._users.get_by_id(s.user_id)
        return user if user and user.is_active else None

    async def logout(self, token: str) -> None:
        s = await self._sessions.get_by_token_hash(_hash_token(token))
        if s is not None and s.revoked_at is None:
            s.revoked_at = datetime.now(UTC)
