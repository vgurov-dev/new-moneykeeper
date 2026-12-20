"""Shared Fernet / UserService helpers for TOTP tests."""

from cryptography.fernet import Fernet

from app.core.security import SecretBox
from app.modules.users.service import UserService
from tests.fakes import FakeUserRepo

TEST_FERNET_KEY = Fernet.generate_key().decode()


def fernet_box() -> SecretBox:
    return SecretBox([TEST_FERNET_KEY])


def make_user_service(repo: FakeUserRepo | None = None) -> UserService:
    return UserService(repo or FakeUserRepo(), fernet_box(), issuer="Moneykeeper")
