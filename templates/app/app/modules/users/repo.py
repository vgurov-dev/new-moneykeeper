# app/modules/users/repo.py
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User


class UserRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_email(self, email: str) -> User | None:
        return await self._s.scalar(select(User).where(User.email == email))

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self._s.get(User, user_id)

    async def add(self, user: User) -> User:
        self._s.add(user)
        await self._s.flush()
        return user

    async def save(self, user: User) -> User:
        self._s.add(user)
        await self._s.flush()
        return user
