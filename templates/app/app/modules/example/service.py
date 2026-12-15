from app.modules.example.repo import ExampleRepo
from app.modules.example.schemas import ItemCreate, ItemOut, Page


class ExampleService:
    def __init__(self, repo: ExampleRepo) -> None:
        self._repo = repo

    async def list_items(self) -> Page:
        rows = await self._repo.list_items()
        return Page(items=[ItemOut.model_validate(r) for r in rows], next_cursor=None)

    async def create_item(self, payload: ItemCreate) -> ItemOut:
        row = await self._repo.create(payload.title)
        return ItemOut.model_validate(row)
