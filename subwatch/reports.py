from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from .detection import summarize
from .local_files import write_private_text
from .models import Candidate

_ZERO_DECIMAL_CURRENCIES = {"JPY", "KRW", "VND"}


def format_money(amount: Decimal, currency: str) -> str:
    digits = 0 if currency.upper() in _ZERO_DECIMAL_CURRENCIES else 2
    quantum = Decimal(1).scaleb(-digits)
    rounded = amount.quantize(quantum)
    return f"{rounded:,.{digits}f} {currency.upper()}"


def export_report(destination: str | Path, candidates: list[Candidate]) -> None:
    summary = summarize(candidates)
    payload = {
        "format": "subwatch-analysis",
        "version": 1,
        "summary": {
            currency: {
                key: str(value) if isinstance(value, Decimal) else value
                for key, value in values.items()
            }
            for currency, values in summary.items()
        },
        "candidates": [
            {
                "name": candidate.name,
                "merchant_key": candidate.merchant_key,
                "currency": candidate.currency,
                "frequency": candidate.frequency,
                "typical_amount": str(candidate.amount),
                "monthly_equivalent": str(candidate.monthly_amount),
                "annual_equivalent": str(candidate.annual_amount),
                "occurrences": candidate.occurrences,
                "confidence": candidate.confidence,
                "status": candidate.status,
                "next_expected": candidate.next_expected.isoformat() if candidate.next_expected else None,
                "possibly_stopped": candidate.possibly_stopped,
                "reasons": list(candidate.reasons),
                "accounts": list(candidate.accounts),
                "evidence": [
                    {
                        "date": transaction.booked_on.isoformat(),
                        "description": transaction.description,
                        "amount": str(transaction.amount),
                        "currency": transaction.currency,
                        "account": transaction.account,
                    }
                    for transaction in candidate.transactions
                ],
            }
            for candidate in candidates
        ],
    }
    write_private_text(destination, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
