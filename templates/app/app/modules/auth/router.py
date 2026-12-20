from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.errors import Problem
from app.core.settings import get_settings
from app.modules.auth.deps import (
    COOKIE_NAME,
    PREAUTH_COOKIE_NAME,
    AuthServiceDep,
    CurrentUser,
)
from app.modules.auth.schemas import (
    LoginNeedTotpOut,
    LoginRequest,
    MeOut,
    TotpCodeIn,
    TotpSetupOut,
)
from app.modules.auth.service import (
    PREAUTH_TTL,
    SESSION_TTL,
    InvalidCredentialsError,
    InvalidTotpError,
)
from app.modules.users.deps import UserServiceDep
from app.modules.users.service import (
    TotpAlreadyEnabledError,
    TotpInvalidCodeError,
    TotpNotPendingError,
)

router = APIRouter(prefix="/auth", tags=["auth"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


def _set_preauth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        PREAUTH_COOKIE_NAME,
        token,
        max_age=int(PREAUTH_TTL.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=get_settings().cookie_secure,
    )


@router.post(
    "/login",
    response_model=None,
    responses={
        200: {"model": LoginNeedTotpOut},
        204: {"description": "Session cookie issued"},
        401: {"description": "Invalid credentials"},
    },
)
async def login(
    body: LoginRequest, svc: AuthServiceDep, db: SessionDep, response: Response
) -> LoginNeedTotpOut | None:
    try:
        result = await svc.login(body.email, body.password)
    except InvalidCredentialsError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid credentials") from None
    await db.commit()
    if result.kind == "need_totp":
        _set_preauth_cookie(response, result.token)
        response.status_code = status.HTTP_200_OK
        return LoginNeedTotpOut()
    _set_session_cookie(response, result.token)
    response.status_code = status.HTTP_204_NO_CONTENT
    return None


@router.post("/login/totp", status_code=status.HTTP_204_NO_CONTENT)
async def login_totp(
    body: TotpCodeIn,
    svc: AuthServiceDep,
    db: SessionDep,
    response: Response,
    preauth: Annotated[str | None, Cookie(alias=PREAUTH_COOKIE_NAME)] = None,
) -> None:
    if not preauth:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "preauth required")
    try:
        token = await svc.complete_login_totp(preauth, body.code)
    except InvalidTotpError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid totp") from None
    await db.commit()
    response.delete_cookie(PREAUTH_COOKIE_NAME)
    _set_session_cookie(response, token)


@router.post("/totp/setup", response_model=TotpSetupOut)
async def totp_setup(user: CurrentUser, users: UserServiceDep, db: SessionDep) -> TotpSetupOut:
    try:
        uri = await users.begin_totp_setup(user)
    except TotpAlreadyEnabledError as exc:
        raise Problem(
            status=409,
            title="TOTP already enabled",
            detail="Disable 2FA before starting a new enrollment",
            type_="https://moneykeeper.local/problems/totp-already-enabled",
        ) from exc
    await db.commit()
    return TotpSetupOut(otpauth_uri=uri)


@router.post("/totp/confirm", status_code=status.HTTP_204_NO_CONTENT)
async def totp_confirm(
    body: TotpCodeIn, user: CurrentUser, users: UserServiceDep, db: SessionDep
) -> None:
    try:
        await users.enable_totp(user, body.code)
    except TotpAlreadyEnabledError as exc:
        raise Problem(
            status=409,
            title="TOTP already enabled",
            type_="https://moneykeeper.local/problems/totp-already-enabled",
        ) from exc
    except TotpNotPendingError as exc:
        raise Problem(
            status=400,
            title="TOTP setup not started",
            detail="Call /auth/totp/setup first",
            type_="https://moneykeeper.local/problems/totp-not-pending",
        ) from exc
    except TotpInvalidCodeError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid totp code") from exc
    await db.commit()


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
