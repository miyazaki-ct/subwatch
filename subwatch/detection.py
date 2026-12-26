from __future__ import annotations

import calendar
import hashlib
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from .merchants import default_display_name
from .models import Candidate, Confidence, Frequency, Review, Transaction

_INTERVAL_WINDOWS: dict[Frequency, tuple[tuple[int, int, int], ...]] = {
    "monthly": ((25, 35, 1), (55, 70, 2)),
    "yearly": ((350, 380, 1), (715, 745, 2)),
}
_EXPECTED_DAYS: dict[Frequency, float] = {"monthly": 30.4375, "yearly": 365.25}


def add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _interval_matches(transactions: tuple[Transaction, ...], frequency: Frequency) -> list[int]:
    dates = [transaction.booked_on for transaction in transactions]
    matches: list[int] = []
    for current in range(1, len(dates)):
        choices: list[tuple[float, int]] = []
        for previous in range(current):
            delta = (dates[current] - dates[previous]).days
            for minimum, maximum, cycles in _INTERVAL_WINDOWS[frequency]:
                if minimum <= delta <= maximum:
                    expected = _EXPECTED_DAYS[frequency] * cycles
                    choices.append((abs(delta - expected), delta))
                    break
        if choices:
            matches.append(min(choices)[1])
    return matches


def _amount_stats(transactions: tuple[Transaction, ...]) -> tuple[Decimal, bool, Decimal]:
    amounts = [transaction.amount for transaction in transactions]
    typical = Decimal(median(amounts))
    max_deviation = max(abs(amount - typical) for amount in amounts)
    tolerance = max(Decimal(1), abs(typical) * Decimal("0.10"))
    return typical, max_deviation <= tolerance, max_deviation


def _candidate_id(merchant_key: str, currency: str) -> str:
    return hashlib.sha256(f"{merchant_key}|{currency}".encode("utf-8")).hexdigest()[:16]


def _next_date(last_charge: date, frequency: Frequency) -> date:
    return add_months(last_charge, 1 if frequency == "monthly" else 12)


def _build_candidate(
    merchant_key: str,
    currency: str,
    transactions: tuple[Transaction, ...],
    frequency: Frequency,
    matches: list[int],
    review: Review | None,
    as_of: date,
) -> Candidate:
    typical, stable, max_deviation = _amount_stats(transactions)
    count = len(transactions)
    distinct_charge_days = len({transaction.booked_on for transaction in transactions})
    coverage = len(matches) / max(1, count - 1)
    if review and review.frequency != "auto" and not matches:
        confidence: Confidence = "low"
    elif count >= 3 and distinct_charge_days >= 3 and len(matches) >= 2 and coverage >= 0.6 and stable:
        confidence = "high"
    elif count >= 3 or stable:
        confidence = "medium"
    else:
        confidence = "low"

    reasons = [f"{count} charge(s); {len(matches)} plausible {frequency} interval(s)."]
    if stable:
        reasons.append("Amounts are stable within 10% (or one currency unit).")
    else:
        reasons.append(f"Amounts vary by up to {max_deviation} {currency}; review the plan or usage pattern.")
    if len(matches) < count - 1:
        reasons.append("Some charges do not fit the expected interval; a payment may be missing or unrelated.")
    if review and review.frequency != "auto":
        reasons.append("The frequency was selected by the user.")

    next_expected = _next_date(transactions[-1].booked_on, frequency)
    grace = timedelta(days=15 if frequency == "monthly" else 30)
    possibly_stopped = next_expected + grace < as_of
    if possibly_stopped:
        reasons.append("No newer matching charge appears in the imported data; this does not prove cancellation.")

    accounts = tuple(sorted({transaction.account for transaction in transactions if transaction.account}))
    return Candidate(
        id=_candidate_id(merchant_key, currency),
        merchant_key=merchant_key,
        name=(review.alias.strip() if review and review.alias.strip() else default_display_name(merchant_key)),
        currency=currency,
        frequency=frequency,
        amount=typical,
        occurrences=count,
        confidence=confidence,
        reasons=tuple(reasons),
        next_expected=next_expected,
        status=review.status if review else "unreviewed",
        transactions=transactions,
        accounts=accounts,
        possibly_stopped=possibly_stopped,
    )


def _choose_frequency(
    transactions: tuple[Transaction, ...], review: Review | None
) -> tuple[Frequency, list[int]] | None:
    if review and review.frequency != "auto":
        frequency = review.frequency
        return frequency, _interval_matches(transactions, frequency)

    if len(transactions) >= 4:
        consecutive = [
            (transactions[index].booked_on - transactions[index - 1].booked_on).days
            for index in range(1, len(transactions))
        ]
        # Same-day observations can occur in overlapping statements. They must not
        # make a monthly series look high-frequency; positive intervals still can.
        positive_consecutive = [delta for delta in consecutive if delta > 0]
        if positive_consecutive and median(positive_consecutive) <= 14:
            return None

    scored: list[tuple[float, Frequency, list[int]]] = []
    for frequency in ("monthly", "yearly"):
        matches = _interval_matches(transactions, frequency)
        if not matches:
            continue
        coverage = len(matches) / max(1, len(transactions) - 1)
        scored.append((len(matches) + coverage, frequency, matches))
    if not scored:
        return None
    _, frequency, matches = max(scored, key=lambda item: item[0])
    return frequency, matches


def detect_candidates(
    transactions: list[Transaction] | tuple[Transaction, ...],
    reviews: dict[tuple[str, str], Review] | None = None,
    as_of: date | None = None,
) -> list[Candidate]:
    if not transactions:
        return []
    reviews = reviews or {}
    reference_date = as_of or max(transaction.booked_on for transaction in transactions)
    groups: dict[tuple[str, str], list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        if transaction.amount > 0:
            groups[(transaction.merchant_key, transaction.currency)].append(transaction)

    candidates: list[Candidate] = []
    for (merchant_key, currency), group in groups.items():
        ordered = tuple(sorted(group, key=lambda transaction: (transaction.booked_on, transaction.id)))
        if len(ordered) < 2:
            continue
        review = reviews.get((merchant_key, currency))
        selected = _choose_frequency(ordered, review)
        if selected is None:
            continue
        frequency, matches = selected
        candidates.append(
            _build_candidate(merchant_key, currency, ordered, frequency, matches, review, reference_date)
        )

    status_order = {"unreviewed": 0, "confirmed": 1, "excluded": 2}
    return sorted(
        candidates,
        key=lambda candidate: (
            status_order[candidate.status],
            candidate.next_expected or date.max,
            candidate.name.casefold(),
        ),
    )


def summarize(candidates: list[Candidate]) -> dict[str, dict[str, Decimal | int]]:
    summary: dict[str, dict[str, Decimal | int]] = {}
    for candidate in candidates:
        row = summary.setdefault(
            candidate.currency,
            {
                "confirmed_monthly": Decimal(0),
                "confirmed_annual": Decimal(0),
                "unreviewed_monthly": Decimal(0),
                "confirmed_count": 0,
                "unreviewed_count": 0,
            },
        )
        if candidate.status == "confirmed":
            row["confirmed_monthly"] += candidate.monthly_amount
            row["confirmed_annual"] += candidate.annual_amount
            row["confirmed_count"] += 1
        elif candidate.status == "unreviewed":
            row["unreviewed_monthly"] += candidate.monthly_amount
            row["unreviewed_count"] += 1
    return summary
