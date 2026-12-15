import pytest
from pydantic import BaseModel, ConfigDict

from app.core.errors import Problem, problem_handler
from app.core.llm.client import FakeLLMClient
from app.core.logging import configure_logging
from app.core.security import optional_user


class _Title(BaseModel):
    model_config = ConfigDict(strict=True)
    title: str


@pytest.mark.asyncio
async def test_fake_llm_client():
    client = FakeLLMClient({"ping": '{"title":"ok"}'})
    out = await client.complete_json("ping", _Title)
    assert out.title == "ok"


@pytest.mark.asyncio
async def test_problem_handler():
    exc = Problem(status=400, title="Bad", detail="nope")
    resp = await problem_handler(None, exc)  # type: ignore[arg-type]
    assert resp.status_code == 400
    assert resp.media_type == "application/problem+json"


def test_configure_logging():
    configure_logging("DEBUG")


@pytest.mark.asyncio
async def test_optional_user():
    assert await optional_user(None) is None
    assert await optional_user("user-1") == "user-1"
