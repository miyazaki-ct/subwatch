from __future__ import annotations

import csv
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from subwatch.csv_import import (
    ImportOptions,
    auto_mapping,
    import_csv,
    import_transactions,
    parse_date,
    parse_decimal,
    read_csv_table,
)


class CSVImportTests(unittest.TestCase):
    def test_utf8_single_amount_and_sign_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "statement.csv"
            path.write_text(
                "Date,Description,Amount,Currency\n"
                "2026-01-31,NETFLIX,-12.50,USD\n"
                "2026-02-01,Employer,2500.00,USD\n",
                encoding="utf-8",
            )
            table = read_csv_table(path)
            options = ImportOptions(auto_mapping(table.headers), default_currency="USD")
            result = import_csv(path, options)

        self.assertEqual(result.encoding, "utf-8-sig")
        self.assertEqual(len(result.transactions), 2)
        self.assertEqual(result.transactions[0].amount, Decimal("12.50"))
        self.assertEqual(result.transactions[1].amount, Decimal("-2500.00"))
        self.assertEqual(result.transactions[0].booked_on, date(2026, 1, 31))
        self.assertFalse(result.issues)

    def test_cp932_japanese_headers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "card.csv"
            content = "利用日,利用先,利用金額\n2026/01/05,ﾖﾓﾀﾞｿﾌﾄ,1200\n2026/02/05,ﾖﾓﾀﾞｿﾌﾄ,1200\n"
            path.write_bytes(content.encode("cp932"))
            table = read_csv_table(path)
            result = import_transactions(
                table,
                ImportOptions(
                    auto_mapping(table.headers),
                    default_currency="JPY",
                    amount_convention="positive_expenses",
                ),
                path.name,
            )

        self.assertEqual(table.encoding, "cp932")
        self.assertEqual(len(result.transactions), 2)
        self.assertEqual(result.transactions[0].amount, Decimal(1200))
        self.assertFalse(result.issues)

    def test_split_debit_credit_and_duplicate_occurrences(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bank.csv"
            path.write_text(
                "Date,Description,Debit,Credit\n"
                "2026-01-01,Gym,50.00,\n"
                "2026-01-01,Gym,50.00,\n"
                "2026-01-02,Refund,,5.00\n",
                encoding="utf-8",
            )
            table = read_csv_table(path)
            options = ImportOptions(auto_mapping(table.headers), default_currency="USD")
            first = import_transactions(table, options)
            second = import_transactions(table, options)

        self.assertEqual(len(first.transactions), 3)
        self.assertEqual(first.transactions[0].amount, Decimal("50.00"))
        self.assertEqual(first.transactions[1].amount, Decimal("50.00"))
        self.assertEqual(first.transactions[2].amount, Decimal("-5.00"))
        self.assertNotEqual(first.transactions[0].id, first.transactions[1].id)
        self.assertEqual([item.id for item in first.transactions], [item.id for item in second.transactions])

    def test_bad_rows_are_reported_without_losing_valid_rows(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text(
                "Date,Description,Amount\n"
                "not-a-date,NETFLIX,-10.00\n"
                "2026-01-01,NETFLIX,-10.00\n"
                "2026-01-02,,abc\n",
                encoding="utf-8",
            )
            table = read_csv_table(path)
            result = import_transactions(table, ImportOptions(auto_mapping(table.headers)))

        self.assertEqual(len(result.transactions), 1)
        self.assertEqual([issue.row for issue in result.issues], [2, 4])

    def test_date_and_decimal_formats(self) -> None:
        self.assertEqual(parse_date("2028年2月29日"), date(2028, 2, 29))
        self.assertEqual(parse_date("20260228"), date(2026, 2, 28))
        self.assertEqual(parse_decimal("(1,234.50)"), Decimal("-1234.50"))
        self.assertEqual(parse_decimal("1.234,50"), Decimal("1234.50"))
        self.assertEqual(parse_decimal("JPY 1,200"), Decimal(1200))

    def test_missing_mapping_fails_clearly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "statement.csv"
            path.write_text("A,B,C\n1,2,3\n", encoding="utf-8")
            table = read_csv_table(path)
            with self.assertRaisesRegex(ValueError, "date and description"):
                import_transactions(table, ImportOptions(auto_mapping(table.headers)))

    def test_csv_semicolon_and_quoted_delimiter(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "statement.csv"
            path.write_text(
                'Date;Description;Amount\n2026-01-01;"SERVICE; TOKYO";-10.00\n',
                encoding="utf-8",
            )
            table = read_csv_table(path)
            result = import_transactions(table, ImportOptions(auto_mapping(table.headers)))

        self.assertEqual(table.delimiter, ";")
        self.assertEqual(result.transactions[0].description, "SERVICE; TOKYO")


if __name__ == "__main__":
    unittest.main()
