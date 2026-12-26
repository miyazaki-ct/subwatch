from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from subwatch.csv_import import CSVTable, ColumnMapping, ImportOptions, import_transactions
from subwatch.detection import add_months, detect_candidates, summarize
from subwatch.models import Review, Transaction


def transaction(day: date, amount: str = "10.00", merchant: str = "NETFLIX", currency: str = "USD") -> Transaction:
    return Transaction(
        id=f"{merchant}-{day.isoformat()}-{amount}-{currency}",
        booked_on=day,
        description=merchant,
        merchant_key=merchant,
        amount=Decimal(amount),
        currency=currency,
        account="Test account",
    )


class DetectionTests(unittest.TestCase):
    def test_three_monthly_charges_are_high_confidence(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 31)),
            transaction(date(2026, 2, 28)),
            transaction(date(2026, 3, 31)),
        ])
        self.assertEqual(len(candidates), 1)
        candidate = candidates[0]
        self.assertEqual(candidate.frequency, "monthly")
        self.assertEqual(candidate.confidence, "high")
        self.assertEqual(candidate.next_expected, date(2026, 4, 30))
        self.assertEqual(candidate.occurrences, 3)

    def test_two_charges_remain_medium_confidence(self) -> None:
        candidate = detect_candidates([
            transaction(date(2026, 1, 1)), transaction(date(2026, 2, 1))
        ])[0]
        self.assertEqual(candidate.confidence, "medium")
        self.assertEqual(candidate.status, "unreviewed")

    def test_annual_subscription_and_leap_day(self) -> None:
        candidates = detect_candidates([
            transaction(date(2024, 2, 29), "120.00", "DOMAIN"),
            transaction(date(2025, 2, 28), "120.00", "DOMAIN"),
            transaction(date(2026, 2, 28), "120.00", "DOMAIN"),
        ])
        self.assertEqual(candidates[0].frequency, "yearly")
        self.assertEqual(candidates[0].next_expected, date(2027, 2, 28))
        self.assertEqual(add_months(date(2024, 2, 29), 12), date(2025, 2, 28))

    def test_one_off_and_close_purchases_are_not_recurring(self) -> None:
        self.assertEqual(detect_candidates([transaction(date(2026, 1, 1))]), [])
        self.assertEqual(
            detect_candidates([transaction(date(2026, 1, 1)), transaction(date(2026, 1, 10))]),
            [],
        )

    def test_missing_one_month_still_matches(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 3, 3)),
            transaction(date(2026, 4, 2)),
        ])
        self.assertEqual(candidates[0].frequency, "monthly")
        self.assertEqual(candidates[0].confidence, "high")

    def test_variable_amounts_reduce_confidence(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 1), "10.00"),
            transaction(date(2026, 2, 1), "10.00"),
            transaction(date(2026, 3, 1), "25.00"),
        ])
        self.assertEqual(candidates[0].confidence, "medium")
        self.assertTrue(any("vary" in reason for reason in candidates[0].reasons))

    def test_refunds_do_not_add_occurrences(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 2, 1)),
            transaction(date(2026, 2, 2), "-10.00"),
            transaction(date(2026, 3, 1)),
        ])
        self.assertEqual(candidates[0].occurrences, 3)

    def test_user_exclusion_and_forced_frequency(self) -> None:
        key = ("NETFLIX", "USD")
        excluded = {key: Review("NETFLIX", "USD", "excluded")}
        candidate = detect_candidates(
            [transaction(date(2026, 1, 1)), transaction(date(2026, 2, 1))], excluded
        )[0]
        self.assertEqual(candidate.status, "excluded")

        forced = {key: Review("NETFLIX", "USD", "confirmed", "My plan", "yearly")}
        candidate = detect_candidates(
            [transaction(date(2026, 1, 1)), transaction(date(2026, 2, 1))], forced
        )[0]
        self.assertEqual(candidate.name, "My plan")
        self.assertEqual(candidate.frequency, "yearly")
        self.assertEqual(candidate.confidence, "low")

    def test_stopped_is_not_a_cancellation_claim(self) -> None:
        candidates = detect_candidates(
            [transaction(date(2025, 1, 1)), transaction(date(2025, 2, 1)), transaction(date(2025, 3, 1))],
            as_of=date(2025, 8, 1),
        )
        self.assertTrue(candidates[0].possibly_stopped)
        self.assertTrue(any("does not prove cancellation" in reason for reason in candidates[0].reasons))

    def test_case_variant_overlapping_statements_keep_monthly_candidate(self) -> None:
        headers = ("Date", "Description", "Amount", "Currency")
        mapping = ColumnMapping(date="Date", description="Description", amount="Amount", currency="Currency")
        options = ImportOptions(mapping, default_currency="USD")

        def statement(description: str) -> CSVTable:
            rows = tuple(
                (f"2026-0{month}-05", description, "-12.50", "USD") for month in (1, 2, 3)
            )
            return CSVTable(headers, rows, "utf-8", ",")

        first = import_transactions(statement("Example Streaming"), options, "first.csv")
        second = import_transactions(statement("example streaming"), options, "second.csv")
        self.assertFalse(
            {item.id for item in first.transactions} & {item.id for item in second.transactions}
        )
        candidates = detect_candidates(first.transactions + second.transactions)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].frequency, "monthly")
        self.assertEqual(candidates[0].occurrences, 6)
        self.assertEqual(len(candidates[0].transactions), 6)

    def test_same_day_duplicates_do_not_inflate_confidence(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 2, 1)),
            transaction(date(2026, 2, 1)),
        ])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].occurrences, 4)
        self.assertEqual(candidates[0].confidence, "medium")

    def test_same_day_duplicates_do_not_disable_high_frequency_filter(self) -> None:
        candidates = detect_candidates([
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 1, 1)),
            transaction(date(2026, 1, 8)),
            transaction(date(2026, 1, 15)),
            transaction(date(2026, 1, 22)),
        ])
        self.assertEqual(candidates, [])

    def test_summary_keeps_currencies_separate(self) -> None:
        transactions = []
        for currency in ("USD", "JPY"):
            for day in (date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1)):
                transactions.append(transaction(day, "1200" if currency == "JPY" else "12.00", f"PLAN {currency}", currency))
        reviews = {
            ("PLAN USD", "USD"): Review("PLAN USD", "USD", "confirmed"),
            ("PLAN JPY", "JPY"): Review("PLAN JPY", "JPY", "confirmed"),
        }
        summary = summarize(detect_candidates(transactions, reviews))
        self.assertEqual(summary["USD"]["confirmed_annual"], Decimal("144.00"))
        self.assertEqual(summary["JPY"]["confirmed_annual"], Decimal("14400"))


if __name__ == "__main__":
    unittest.main()
