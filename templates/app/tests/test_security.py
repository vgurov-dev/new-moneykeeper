from datetime import UTC, datetime, timedelta

import pyotp
import pytest
from cryptography.fernet import Fernet

from app.core.security import (
    SecretBox,
    hash_password,
    hash_token,
    new_recovery_code,
    new_token,
    new_totp_secret,
    totp_provisioning_uri,
    verify_password,
    verify_totp,
)

NOW = datetime(2026, 12, 19, 12, 0, 0, tzinfo=UTC)


def test_password_roundtrip() -> None:
    h = hash_password("correct horse")
    ok, _ = verify_password("correct horse", h)
    assert ok
    assert not verify_password("wrong", h)[0]


def test_password_hashes_are_salted() -> None:
    assert hash_password("same") != hash_password("same")


def test_unknown_user_returns_false() -> None:
    assert verify_password("anything", None) == (False, None)


def test_tokens_are_unique_and_hash_is_stable() -> None:
    a, b = new_token(), new_token()
    assert a != b
    assert hash_token(a) == hash_token(a) != hash_token(b)
    assert a not in hash_token(a)


def test_totp_current_step_ok() -> None:
    secret = new_totp_secret()
    code = pyotp.TOTP(secret).at(NOW)
    assert verify_totp(secret, code, now=NOW) == pyotp.TOTP(secret).timecode(NOW)


def test_totp_previous_step_ok_but_two_steps_old_rejected() -> None:
    secret = new_totp_secret()
    t = pyotp.TOTP(secret)
    assert verify_totp(secret, t.at(NOW - timedelta(seconds=30)), now=NOW) is not None
    assert verify_totp(secret, t.at(NOW - timedelta(seconds=90)), now=NOW) is None


def test_totp_replay_rejected() -> None:
    secret = new_totp_secret()
    code = pyotp.TOTP(secret).at(NOW)
    step = verify_totp(secret, code, now=NOW)
    assert step is not None
    assert verify_totp(secret, code, now=NOW, last_step=step) is None


@pytest.mark.parametrize("code", ["", "12345", "1234567", "abcdef", "١٢٣٤٥٦"])
def test_totp_malformed_code_rejected(code: str) -> None:
    assert verify_totp(new_totp_secret(), code, now=NOW) is None


def test_provisioning_uri() -> None:
    uri = totp_provisioning_uri(new_totp_secret(), account="me@example.com", issuer="Moneykeeper")
    assert uri.startswith("otpauth://totp/")
    assert "issuer=Moneykeeper" in uri


def test_secret_box_roundtrip_and_key_rotation() -> None:
    old, new = Fernet.generate_key().decode(), Fernet.generate_key().decode()
    token = SecretBox([old]).encrypt("JBSWY3DPEHPK3PXP")
    assert token != "JBSWY3DPEHPK3PXP"
    assert SecretBox([new, old]).decrypt(token) == "JBSWY3DPEHPK3PXP"


def test_recovery_code_format() -> None:
    code = new_recovery_code()
    assert len(code) == 11 and code[5] == "-"
