from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.example.repo import ExampleRepo
from app.modules.example.service import ExampleService


def get_example_service(session: AsyncSession = Depends(get_session)) -> ExampleService:
    return ExampleService(ExampleRepo(session))
