# app/modules/users/service.py
import re
import uuid
from typing import Protocol

from app.core.security import hash_password
from app.modules.users.models import User

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LEN = 12


class EmailTakenError(ValueError):
    pass


class UserRepoProtocol(Protocol):
    async def get_by_email(self, email: str) -> User | None: ...
    async def add(self, user: User) -> User: ...
    async def get_by_id(self, user_id: uuid.UUID) -> User | None: ...


def normalize_email(raw: str) -> str:
    email = raw.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("invalid email")
    return email


class UserService:
    def __init__(self, repo: UserRepoProtocol) -> None:
        self._repo = repo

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
