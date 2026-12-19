from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.modules.auth.repo import SessionRepo
from app.modules.auth.service import AuthService
from app.modules.users.models import User
from app.modules.users.repo import UserRepo
from app.modules.users.service import UserService

COOKIE_NAME = "session"


def get_auth_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AuthService:
    return AuthService(UserService(UserRepo(session)), SessionRepo(session))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def current_user(
    svc: AuthServiceDep,
    token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> User:
    user = await svc.authenticate(token) if token else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    return user


CurrentUser = Annotated[User, Depends(current_user)]
