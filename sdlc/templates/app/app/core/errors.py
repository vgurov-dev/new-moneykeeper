from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class Problem(Exception):
    def __init__(
        self,
        *,
        status: int,
        title: str,
        detail: str | None = None,
        type_: str = "about:blank",
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.title = title
        self.detail = detail
        self.type_ = type_
        self.extra = extra or {}


async def problem_handler(_request: Request, exc: Problem) -> JSONResponse:
    body: dict[str, Any] = {
        "type": exc.type_,
        "title": exc.title,
        "status": exc.status,
    }
    if exc.detail:
        body["detail"] = exc.detail
    body.update(exc.extra)
    return JSONResponse(body, status_code=exc.status, media_type="application/problem+json")
