from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import engine
from app.core.errors import Problem, problem_handler
from app.core.logging import configure_logging
from app.core.settings import get_settings
from app.modules.auth.router import router as auth_router
from app.modules.example.router import router as example_router
from app.modules.health.router import router as health_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(get_settings().log_level)
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.api_title, lifespan=lifespan)

    app.add_exception_handler(Problem, problem_handler)  # pyright: ignore[reportArgumentType]
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(example_router)
    return app


app = create_app()
