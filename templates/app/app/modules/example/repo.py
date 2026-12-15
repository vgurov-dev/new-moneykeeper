from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.example.models import ExampleItem


class ExampleRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_items(self, limit: int = 50) -> list[ExampleItem]:
        result = await self._session.scalars(select(ExampleItem).limit(limit))
        return list(result)

    async def create(self, title: str) -> ExampleItem:
        item = ExampleItem(title=title)
        self._session.add(item)
        await self._session.flush()
        await self._session.refresh(item)
        return item

    async def get(self, item_id: UUID) -> ExampleItem | None:
        return await self._session.get(ExampleItem, item_id)
