# templates/app/tests/unit/ledger/test_entry.py
from decimal import Decimal

import pytest

from app.modules.ledger.entry import (
    Direction,
    InvalidPostingError,
    Posting,
    UnbalancedEntryError,
    validate_entry,
)


def post(acc: str, amount: str, d: Direction) -> Posting:
    return Posting(acc, Decimal(amount), d)


def test_balanced_two_postings() -> None:
    validate_entry([post("w", "300.00", Direction.OUT), post("food", "300.00", Direction.IN)])


def test_split_entry() -> None:
    validate_entry(
        [
            post("w", "300", Direction.OUT),
            post("food", "100", Direction.IN),
            post("home", "200", Direction.IN),
        ]
    )


def test_accepts_tuple() -> None:
    validate_entry((post("w", "1", Direction.OUT), post("c", "1", Direction.IN)))


def test_empty_rejected() -> None:
    with pytest.raises(UnbalancedEntryError):
        validate_entry([])


def test_one_sided_rejected() -> None:
    with pytest.raises(UnbalancedEntryError):
        validate_entry([post("w", "5", Direction.IN)])


def test_unbalanced_rejected() -> None:
    with pytest.raises(UnbalancedEntryError):
        validate_entry([post("w", "300", Direction.OUT), post("c", "299.99", Direction.IN)])


@pytest.mark.parametrize("amount", ["0", "-1", "NaN", "Infinity", "0.001"])
def test_invalid_amount_rejected(amount: str) -> None:
    with pytest.raises(InvalidPostingError):
        post("w", amount, Direction.IN)


def test_empty_account_rejected() -> None:
    with pytest.raises(InvalidPostingError):
        post("", "1", Direction.IN)
