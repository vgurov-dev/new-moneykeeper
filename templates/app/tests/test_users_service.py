import pytest

from app.core.security import verify_password
from app.modules.users.service import (
    EmailTakenError,
    UserService,
    normalize_email,
)
from tests.fakes import FakeUserRepo


def test_normalize_email() -> None:
    assert normalize_email("  Me@Example.COM ") == "me@example.com"


@pytest.mark.parametrize("bad", ["", "no-at", "a@", "@b.c", "a b@c.d"])
def test_bad_email_rejected(bad: str) -> None:
    with pytest.raises(ValueError, match="email"):
        normalize_email(bad)


async def test_create_hashes_password() -> None:
    svc = UserService(FakeUserRepo())
    user = await svc.create("Me@Example.com", "s3cret-pass-phrase")
    assert user.email == "me@example.com"
    assert user.password_hash != "s3cret-pass-phrase"
    assert verify_password("s3cret-pass-phrase", user.password_hash)[0]


async def test_duplicate_email_rejected() -> None:
    svc = UserService(FakeUserRepo())
    await svc.create("a@b.co", "s3cret-pass-phrase")
    with pytest.raises(EmailTakenError):
        await svc.create("A@B.co", "another-pass-phrase")


async def test_short_password_rejected() -> None:
    with pytest.raises(ValueError, match="password"):
        await UserService(FakeUserRepo()).create("a@b.co", "short")
