from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.settings import get_settings
from app.modules.auth.deps import COOKIE_NAME, AuthServiceDep, CurrentUser
from app.modules.auth.schemas import LoginRequest, MeOut
from app.modules.auth.service import SESSION_TTL, InvalidCredentialsError

router = APIRouter(prefix="/auth", tags=["auth"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
async def login(
    body: LoginRequest, svc: AuthServiceDep, db: SessionDep, response: Response
) -> None:
    try:
        token = await svc.login(body.email, body.password)
    except InvalidCredentialsError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid credentials") from None
    await db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    svc: AuthServiceDep,
    db: SessionDep,
    response: Response,
    token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> None:
    if token:
        await svc.logout(token)
        await db.commit()
    response.delete_cookie(COOKIE_NAME)


@router.get("/me", response_model=MeOut)
async def me(user: CurrentUser) -> MeOut:
    return MeOut.model_validate(user)
