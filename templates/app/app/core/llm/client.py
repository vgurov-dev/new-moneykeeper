from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import TypeVar

from pydantic import BaseModel

from app.core.settings import get_settings

T = TypeVar("T", bound=BaseModel)


class LLMClient(ABC):
    @abstractmethod
    async def complete_json(self, prompt: str, model: type[T]) -> T:
        raise NotImplementedError


class FakeLLMClient(LLMClient):
    """Deterministic client for tests and T0 (no network)."""

    def __init__(self, fixtures: dict[str, str] | None = None) -> None:
        self._fixtures = fixtures or {}

    async def complete_json(self, prompt: str, model: type[T]) -> T:
        raw = self._fixtures.get(prompt, '{"title":"example"}')
        data = json.loads(raw)
        return model.model_validate(data)


def get_llm_client() -> LLMClient:
    settings = get_settings()
    if not settings.llm_enabled:
        return FakeLLMClient()
    return FakeLLMClient()
