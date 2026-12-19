import hashlib
import hmac
import secrets
from collections.abc import Sequence
from datetime import datetime

import pyotp
from cryptography.fernet import Fernet, MultiFernet
from fastapi import Header
from pwdlib import PasswordHash
from pyotp.totp import TOTP

_hasher = PasswordHash.recommended()
_DUMMY_HASH = _hasher.hash("timing-equalizer")
_RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # без 0/O/1/I


# TODO(auth): заменить на current_user
async def optional_user(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> str | None:
    return x_user_id


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, stored_hash: str | None) -> tuple[bool, str | None]:
    """(valid, new_hash). new_hash не None, если хэш надо обновить в БД."""
    if stored_hash is None:
        _hasher.verify(password, _DUMMY_HASH)
        return False, None
    return _hasher.verify_and_update(password, stored_hash)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_totp_secret() -> str:
    return pyotp.random_base32()


def totp_provisioning_uri(secret: str, *, account: str, issuer: str) -> str:
    return TOTP(secret).provisioning_uri(name=account, issuer_name=issuer)


def verify_totp(
    secret: str,
    code: str,
    *,
    now: datetime,
    last_step: int | None = None,
    window: int = 1,
) -> int | None:
    """Возвращает номер шага совпавшего кода или None. Шаг <= last_step отклоняется (replay)."""
    if len(code) != 6 or not (code.isascii() and code.isdigit()):
        return None
    totp = TOTP(secret)
    current = totp.timecode(now)
    for step in range(current - window, current + window + 1):
        if last_step is not None and step <= last_step:
            continue
        if hmac.compare_digest(totp.at(step * totp.interval), code):
            return step
    return None


def new_recovery_code() -> str:
    raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(10))
    return f"{raw[:5]}-{raw[5:]}"


class SecretBox:
    """Шифрует короткие секреты (TOTP seed). Первый ключ шифрует, остальные только читают."""

    def __init__(self, keys: Sequence[str]) -> None:
        if not keys:
            raise ValueError("at least one key is required")
        self._fernet = MultiFernet([Fernet(k.encode()) for k in keys])

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, token: str) -> str:
        return self._fernet.decrypt(token).decode()
