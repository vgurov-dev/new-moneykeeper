# app/modules/auth/repo.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import AuthSession


class SessionRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(self, s: AuthSession) -> AuthSession:
        self._s.add(s)
        await self._s.flush()
        return s

    async def get_by_token_hash(self, token_hash: str) -> AuthSession | None:
        return await self._s.scalar(select(AuthSession).where(AuthSession.token_hash == token_hash))
