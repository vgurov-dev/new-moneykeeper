from datetime import UTC, datetime

import pyotp
import pytest

from app.core.security import verify_password
from app.modules.users.service import (
    EmailTakenError,
    TotpAlreadyEnabledError,
    TotpInvalidCodeError,
    normalize_email,
)
from tests.totp_helpers import fernet_box, make_user_service

NOW = datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC)


def test_normalize_email() -> None:
    assert normalize_email("  Me@Example.COM ") == "me@example.com"


@pytest.mark.parametrize("bad", ["", "no-at", "a@", "@b.c", "a b@c.d"])
def test_bad_email_rejected(bad: str) -> None:
    with pytest.raises(ValueError, match="email"):
        normalize_email(bad)


async def test_create_hashes_password() -> None:
    svc = make_user_service()
    user = await svc.create("Me@Example.com", "s3cret-pass-phrase")
    assert user.email == "me@example.com"
    assert user.password_hash != "s3cret-pass-phrase"
    assert verify_password("s3cret-pass-phrase", user.password_hash)[0]


async def test_duplicate_email_rejected() -> None:
    svc = make_user_service()
    await svc.create("a@b.co", "s3cret-pass-phrase")
    with pytest.raises(EmailTakenError):
        await svc.create("A@B.co", "another-pass-phrase")


async def test_short_password_rejected() -> None:
    with pytest.raises(ValueError, match="password"):
        await make_user_service().create("a@b.co", "short")


async def test_enable_totp_and_replay() -> None:
    svc = make_user_service()
    user = await svc.create("me@example.com", "s3cret-pass-phrase")
    uri = await svc.begin_totp_setup(user)
    assert uri.startswith("otpauth://totp/")
    assert user.totp_secret_enc
    assert user.totp_enabled is False

    secret = fernet_box().decrypt(user.totp_secret_enc)
    code = pyotp.TOTP(secret).at(NOW)
    await svc.enable_totp(user, code, now=NOW)
    assert user.totp_enabled is True
    assert user.totp_last_step is not None

    assert await svc.verify_totp_code(user, code, now=NOW) is False  # replay
    with pytest.raises(TotpAlreadyEnabledError):
        await svc.begin_totp_setup(user)


async def test_enable_totp_bad_code() -> None:
    svc = make_user_service()
    user = await svc.create("me@example.com", "s3cret-pass-phrase")
    await svc.begin_totp_setup(user)
    with pytest.raises(TotpInvalidCodeError):
        await svc.enable_totp(user, "000000", now=NOW)
