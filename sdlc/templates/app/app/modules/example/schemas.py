from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ItemCreate(BaseModel):
    model_config = ConfigDict(strict=True)
    title: str = Field(min_length=1, max_length=200)


class ItemOut(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)
    id: UUID
    title: str


class Page(BaseModel):
    model_config = ConfigDict(strict=True)
    items: list[ItemOut]
    next_cursor: str | None = None
