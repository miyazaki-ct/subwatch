from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from subwatch.detection import detect_candidates
from subwatch.local_files import write_private_text
from subwatch.models import Transaction
from subwatch.reports import export_report, format_money


class ReportTests(unittest.TestCase):
    def test_money_format_and_json_report(self) -> None:
        transactions = [
            Transaction(
                id=f"report-{index}",
                booked_on=date(2026, month, 1),
                description="Example",
                merchant_key="EXAMPLE",
                amount=Decimal("12.50"),
                currency="USD",
            )
            for index, month in enumerate((1, 2, 3))
        ]
        candidates = detect_candidates(transactions)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "analysis.json"
            export_report(destination, candidates)
            payload = json.loads(destination.read_text(encoding="utf-8"))
            if os.name == "posix":
                self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
        self.assertEqual(payload["format"], "subwatch-analysis")
        self.assertEqual(payload["candidates"][0]["monthly_equivalent"], "12.50")
        self.assertEqual(len(payload["candidates"][0]["evidence"]), 3)
        self.assertEqual(format_money(Decimal("1200"), "JPY"), "1,200 JPY")
        self.assertEqual(format_money(Decimal("12.5"), "USD"), "12.50 USD")

    def test_private_write_replaces_atomically_without_temp_residue(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "private.json"
            destination.write_text("old", encoding="utf-8")
            write_private_text(destination, "new\n")
            self.assertEqual(destination.read_text(encoding="utf-8"), "new\n")
            self.assertEqual(list(Path(directory).glob("*.tmp")), [])
            if os.name == "posix":
                self.assertEqual(destination.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
