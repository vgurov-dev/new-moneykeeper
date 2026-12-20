# app/modules/auth/service.py
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol

from app.core.security import hash_password, hash_token, new_token, verify_password
from app.modules.auth.models import AuthPreSession, AuthSession
from app.modules.users.models import User
from app.modules.users.service import UserService

SESSION_TTL = timedelta(days=7)
PREAUTH_TTL = timedelta(minutes=5)
_DUMMY_HASH = hash_password("dummy-password-for-timing")


class InvalidCredentialsError(Exception):
    pass


class InvalidTotpError(Exception):
    pass


class SessionRepoProtocol(Protocol):
    async def add(self, s: AuthSession) -> AuthSession: ...
    async def get_by_token_hash(self, token_hash: str) -> AuthSession | None: ...


class PreSessionRepoProtocol(Protocol):
    async def add(self, s: AuthPreSession) -> AuthPreSession: ...
    async def get_by_token_hash(self, token_hash: str) -> AuthPreSession | None: ...


@dataclass(frozen=True)
class LoginResult:
    kind: Literal["session", "need_totp"]
    token: str


class AuthService:
    def __init__(
        self,
        users: UserService,
        sessions: SessionRepoProtocol,
        pre_sessions: PreSessionRepoProtocol,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._pre_sessions = pre_sessions

    async def login(self, email: str, password: str) -> LoginResult:
        user = await self._users.get_by_email(email)
        ok, new_hash = verify_password(password, user.password_hash if user else _DUMMY_HASH)
        if user is None or not ok or not user.is_active:
            raise InvalidCredentialsError
        if new_hash is not None:
            await self._users.update_password_hash(user, new_hash)
        if user.totp_enabled:
            token = new_token()
            await self._pre_sessions.add(
                AuthPreSession(
                    user_id=user.id,
                    token_hash=hash_token(token),
                    expires_at=datetime.now(UTC) + PREAUTH_TTL,
                )
            )
            return LoginResult(kind="need_totp", token=token)
        return LoginResult(kind="session", token=await self._issue_session(user))

    async def complete_login_totp(
        self, preauth_token: str, code: str, *, now: datetime | None = None
    ) -> str:
        pre = await self._pre_sessions.get_by_token_hash(hash_token(preauth_token))
        when = now if now is not None else datetime.now(UTC)
        if pre is None or pre.revoked_at is not None or pre.expires_at <= when:
            raise InvalidTotpError
        user = await self._users.get_by_id(pre.user_id)
        if user is None or not user.is_active or not user.totp_enabled:
            raise InvalidTotpError
        if not await self._users.verify_totp_code(user, code, now=when):
            raise InvalidTotpError
        pre.revoked_at = when
        return await self._issue_session(user)

    async def _issue_session(self, user: User) -> str:
        token = new_token()
        await self._sessions.add(
            AuthSession(
                user_id=user.id,
                token_hash=hash_token(token),
                expires_at=datetime.now(UTC) + SESSION_TTL,
            )
        )
        return token

    async def authenticate(self, token: str) -> User | None:
        s = await self._sessions.get_by_token_hash(hash_token(token))
        now = datetime.now(UTC)
        if s is None or s.revoked_at is not None or s.expires_at <= now:
            return None
        user = await self._users.get_by_id(s.user_id)
        return user if user and user.is_active else None

    async def logout(self, token: str) -> None:
        s = await self._sessions.get_by_token_hash(hash_token(token))
        if s is not None and s.revoked_at is None:
            s.revoked_at = datetime.now(UTC)
