# app/modules/users/service.py
import re
import uuid
from datetime import UTC, datetime
from typing import Protocol

from app.core.security import (
    SecretBox,
    hash_password,
    new_totp_secret,
    totp_provisioning_uri,
    verify_totp,
)
from app.modules.users.models import User

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 12


class EmailTakenError(ValueError):
    pass


class TotpNotPendingError(ValueError):
    pass


class TotpAlreadyEnabledError(ValueError):
    pass


class TotpInvalidCodeError(ValueError):
    pass


class UserRepoProtocol(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...
    async def add(self, user: User) -> User: ...
    async def get_by_id(self, user_id: uuid.UUID) -> User | None: ...
    async def save(self, user: User) -> User: ...


def normalize_email(raw: str) -> str:
    email = raw.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("invalid email")
    return email


class UserService:
    def __init__(
        self, repo: UserRepoProtocol, box: SecretBox, *, issuer: str = "Moneykeeper"
    ) -> None:
        self._repo = repo
        self._box = box
        self._issuer = issuer

    async def get_by_email(self, raw_email: str) -> User | None:
        try:
            return await self._repo.get_by_email(normalize_email(raw_email))
        except ValueError:
            return None

    async def create(self, raw_email: str, password: str) -> User:
        email = normalize_email(raw_email)
        if len(password) < MIN_PASSWORD_LEN:
            raise ValueError(f"password must be at least {MIN_PASSWORD_LEN} chars")
        if await self._repo.get_by_email(email):
            raise EmailTakenError(email)
        return await self._repo.add(
            User(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password(password),
                is_active=True,
            )
        )

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self._repo.get_by_id(user_id)

    async def update_password_hash(self, user: User, new_hash: str) -> User:
        user.password_hash = new_hash
        return await self._repo.save(user)

    async def begin_totp_setup(self, user: User) -> str:
        """Store encrypted pending TOTP seed; returns otpauth URI. Does not enable 2FA."""
        if user.totp_enabled:
            raise TotpAlreadyEnabledError
        secret = new_totp_secret()
        user.totp_secret_enc = self._box.encrypt(secret)
        user.totp_enabled = False
        user.totp_last_step = None
        await self._repo.save(user)
        return totp_provisioning_uri(secret, account=user.email, issuer=self._issuer)

    async def enable_totp(self, user: User, code: str, *, now: datetime | None = None) -> User:
        if user.totp_enabled:
            raise TotpAlreadyEnabledError
        if not user.totp_secret_enc:
            raise TotpNotPendingError
        secret = self._box.decrypt(user.totp_secret_enc)
        when = now if now is not None else datetime.now(UTC)
        step = verify_totp(secret, code, now=when, last_step=user.totp_last_step)
        if step is None:
            raise TotpInvalidCodeError
        user.totp_enabled = True
        user.totp_last_step = step
        return await self._repo.save(user)

    async def verify_totp_code(self, user: User, code: str, *, now: datetime | None = None) -> bool:
        """Verify login TOTP and bump totp_last_step. Returns False on failure."""
        if not user.totp_enabled or not user.totp_secret_enc:
            return False
        secret = self._box.decrypt(user.totp_secret_enc)
        when = now if now is not None else datetime.now(UTC)
        step = verify_totp(secret, code, now=when, last_step=user.totp_last_step)
        if step is None:
            return False
        user.totp_last_step = step
        await self._repo.save(user)
        return True
