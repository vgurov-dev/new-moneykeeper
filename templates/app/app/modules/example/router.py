from fastapi import APIRouter, Depends

from app.modules.example.deps import get_example_service
from app.modules.example.schemas import ItemCreate, ItemOut, Page
from app.modules.example.service import ExampleService

router = APIRouter(prefix="/api/v1/example", tags=["example"])


@router.get("/items", response_model=Page)
async def list_items(svc: ExampleService = Depends(get_example_service)) -> Page:
    return await svc.list_items()


@router.post("/items", response_model=ItemOut, status_code=201)
async def create_item(
    payload: ItemCreate,
    svc: ExampleService = Depends(get_example_service),
) -> ItemOut:
    return await svc.create_item(payload)
