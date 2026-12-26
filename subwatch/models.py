from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Literal

Frequency = Literal["monthly", "yearly"]
FrequencyPreference = Literal["auto", "monthly", "yearly"]
ReviewStatus = Literal["unreviewed", "confirmed", "excluded"]
Confidence = Literal["high", "medium", "low"]


@dataclass(frozen=True, slots=True)
class Transaction:
    id: str
    booked_on: date
    description: str
    merchant_key: str
    amount: Decimal
    currency: str
    account: str = ""
    source_name: str = ""


@dataclass(frozen=True, slots=True)
class ImportIssue:
    row: int
    message: str


@dataclass(frozen=True, slots=True)
class ImportResult:
    transactions: tuple[Transaction, ...]
    issues: tuple[ImportIssue, ...]
    encoding: str
    delimiter: str


@dataclass(frozen=True, slots=True)
class Review:
    merchant_key: str
    currency: str
    status: ReviewStatus
    alias: str = ""
    frequency: FrequencyPreference = "auto"

    @property
    def key(self) -> tuple[str, str]:
        return self.merchant_key, self.currency


@dataclass(frozen=True, slots=True)
class Candidate:
    id: str
    merchant_key: str
    name: str
    currency: str
    frequency: Frequency
    amount: Decimal
    occurrences: int
    confidence: Confidence
    reasons: tuple[str, ...]
    next_expected: date | None
    status: ReviewStatus
    transactions: tuple[Transaction, ...] = field(compare=False)
    accounts: tuple[str, ...]
    possibly_stopped: bool = False

    @property
    def monthly_amount(self) -> Decimal:
        return self.amount if self.frequency == "monthly" else self.amount / Decimal(12)

    @property
    def annual_amount(self) -> Decimal:
        return self.amount * Decimal(12) if self.frequency == "monthly" else self.amount
