from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.security import SecretBox
from app.core.settings import get_settings
from app.modules.users.repo import UserRepo
from app.modules.users.service import UserService


def get_secret_box() -> SecretBox:
    keys = [k.get_secret_value() for k in get_settings().fernet_keys]
    if not keys:
        raise RuntimeError("FERNET_KEYS must contain at least one Fernet key")
    return SecretBox(keys)


def get_user_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    box: Annotated[SecretBox, Depends(get_secret_box)],
) -> UserService:
    return UserService(UserRepo(session), box, issuer=get_settings().totp_issuer)


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
