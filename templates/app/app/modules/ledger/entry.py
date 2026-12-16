# templates/app/app/modules/ledger/entry.py
"""Ledger entry validation: unsigned amounts with explicit in/out sides."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

_CENT = Decimal("0.01")


class Direction(StrEnum):
    IN = "in"  # increases the account balance
    OUT = "out"  # decreases the account balance


class UnbalancedEntryError(ValueError):
    """Sum of IN postings does not equal sum of OUT postings."""


class InvalidPostingError(ValueError):
    """Posting amount or account is invalid."""


@dataclass(frozen=True, slots=True)
class Posting:
    account_id: str
    amount: Decimal
    direction: Direction

    def __post_init__(self) -> None:
        if not self.account_id:
            raise InvalidPostingError("account_id must be non-empty")
        if not self.amount.is_finite():
            raise InvalidPostingError("amount must be finite")
        if self.amount <= 0:
            raise InvalidPostingError("amount must be strictly positive")
        if self.amount != self.amount.quantize(_CENT):
            raise InvalidPostingError("amount must have at most 2 decimal places")


def _side_total(postings: Sequence[Posting], direction: Direction) -> Decimal:
    return sum((p.amount for p in postings if p.direction == direction), start=Decimal(0))


def validate_entry(postings: Sequence[Posting]) -> None:
    """Require a non-empty entry where sum(IN) == sum(OUT)."""
    if not postings:
        raise UnbalancedEntryError("entry must contain postings")
    total_in = _side_total(postings, Direction.IN)
    total_out = _side_total(postings, Direction.OUT)
    if total_in != total_out:
        raise UnbalancedEntryError(f"unbalanced entry: in={total_in} out={total_out}")
