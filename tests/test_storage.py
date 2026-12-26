from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from subwatch.models import Review, Transaction
from subwatch.storage import Store


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.directory.name) / "test.sqlite3")
        self.transactions = [
            Transaction(
                id=f"id-{index}",
                booked_on=date(2026, index, 1),
                description="Example",
                merchant_key="EXAMPLE",
                amount=Decimal("10.00"),
                currency="USD",
                account="Synthetic",
            )
            for index in (1, 2, 3)
        ]

    def tearDown(self) -> None:
        self.store.close()
        self.directory.cleanup()

    def test_repeated_import_is_idempotent(self) -> None:
        self.assertEqual(self.store.add_transactions(self.transactions), 3)
        self.assertEqual(self.store.add_transactions(self.transactions), 0)
        self.assertEqual(len(self.store.list_transactions()), 3)

    def test_review_persists(self) -> None:
        review = Review("EXAMPLE", "USD", "confirmed", "Example plan", "monthly")
        self.store.save_review(review)
        self.assertEqual(self.store.get_reviews()[("EXAMPLE", "USD")], review)

    def test_backup_round_trip_merges_without_duplicates(self) -> None:
        self.store.add_transactions(self.transactions)
        self.store.save_review(Review("EXAMPLE", "USD", "confirmed"))
        backup = Path(self.directory.name) / "backup.json"
        self.store.export_backup(backup)
        if os.name == "posix":
            self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.store.path.stat().st_mode & 0o777, 0o600)

        restored_path = Path(self.directory.name) / "restored.sqlite3"
        with Store(restored_path) as restored:
            self.assertEqual(restored.restore_backup(backup), (3, 1))
            self.assertEqual(restored.restore_backup(backup), (0, 0))
            self.assertEqual(restored.list_transactions(), self.store.list_transactions())
            self.assertEqual(restored.get_reviews(), self.store.get_reviews())

    def test_invalid_backup_is_rejected(self) -> None:
        backup = Path(self.directory.name) / "invalid.json"
        backup.write_text(json.dumps({"format": "other", "version": 1}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            self.store.restore_backup(backup)

    def test_non_object_backup_roots_are_rejected_without_writes(self) -> None:
        for index, value in enumerate(([], 1, "text", None)):
            with self.subTest(value=value):
                backup = Path(self.directory.name) / f"invalid-root-{index}.json"
                backup.write_text(json.dumps(value), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Invalid backup root"):
                    self.store.restore_backup(backup)
                self.assertEqual(self.store.list_transactions(), [])


if __name__ == "__main__":
    unittest.main()
