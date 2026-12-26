from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, cast

from .local_files import restrict_private_file, write_private_text
from .models import Review, Transaction

_SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    booked_on TEXT NOT NULL,
    description TEXT NOT NULL,
    merchant_key TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    account TEXT NOT NULL DEFAULT '',
    source_name TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_transactions_merchant
    ON transactions(merchant_key, currency, booked_on);
CREATE TABLE IF NOT EXISTS reviews (
    merchant_key TEXT NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('unreviewed', 'confirmed', 'excluded')),
    alias TEXT NOT NULL DEFAULT '',
    frequency TEXT NOT NULL CHECK(frequency IN ('auto', 'monthly', 'yearly')),
    PRIMARY KEY (merchant_key, currency)
);
"""


def default_data_file() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "Subwatch" / "subwatch.sqlite3"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Subwatch" / "subwatch.sqlite3"
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "subwatch" / "subwatch.sqlite3"


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self.path)
        restrict_private_file(self.path)
        self._connection.row_factory = sqlite3.Row
        with self._connection:
            self._connection.executescript(_SCHEMA)
            self._connection.execute("PRAGMA user_version = 1")

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def add_transactions(self, transactions: tuple[Transaction, ...] | list[Transaction]) -> int:
        inserted = 0
        with self._connection:
            for transaction in transactions:
                cursor = self._connection.execute(
                    """
                    INSERT OR IGNORE INTO transactions
                    (id, booked_on, description, merchant_key, amount, currency, account, source_name)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        transaction.id,
                        transaction.booked_on.isoformat(),
                        transaction.description,
                        transaction.merchant_key,
                        str(transaction.amount),
                        transaction.currency,
                        transaction.account,
                        transaction.source_name,
                    ),
                )
                inserted += max(0, cursor.rowcount)
        return inserted

    def list_transactions(self) -> list[Transaction]:
        rows = self._connection.execute(
            """
            SELECT id, booked_on, description, merchant_key, amount, currency, account, source_name
            FROM transactions ORDER BY booked_on, id
            """
        ).fetchall()
        return [
            Transaction(
                id=row["id"],
                booked_on=date.fromisoformat(row["booked_on"]),
                description=row["description"],
                merchant_key=row["merchant_key"],
                amount=Decimal(row["amount"]),
                currency=row["currency"],
                account=row["account"],
                source_name=row["source_name"],
            )
            for row in rows
        ]

    def get_reviews(self) -> dict[tuple[str, str], Review]:
        rows = self._connection.execute(
            "SELECT merchant_key, currency, status, alias, frequency FROM reviews"
        ).fetchall()
        return {
            (row["merchant_key"], row["currency"]): Review(
                merchant_key=row["merchant_key"],
                currency=row["currency"],
                status=cast(Any, row["status"]),
                alias=row["alias"],
                frequency=cast(Any, row["frequency"]),
            )
            for row in rows
        }

    def save_review(self, review: Review) -> None:
        if review.status not in ("unreviewed", "confirmed", "excluded"):
            raise ValueError("Invalid review status")
        if review.frequency not in ("auto", "monthly", "yearly"):
            raise ValueError("Invalid frequency")
        with self._connection:
            self._connection.execute(
                """
                INSERT INTO reviews (merchant_key, currency, status, alias, frequency)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(merchant_key, currency) DO UPDATE SET
                    status = excluded.status,
                    alias = excluded.alias,
                    frequency = excluded.frequency
                """,
                (
                    review.merchant_key,
                    review.currency,
                    review.status,
                    review.alias.strip(),
                    review.frequency,
                ),
            )

    def export_backup(self, destination: str | Path) -> None:
        payload = {
            "format": "subwatch-backup",
            "version": 1,
            "transactions": [_transaction_to_dict(item) for item in self.list_transactions()],
            "reviews": [
                {
                    "merchant_key": review.merchant_key,
                    "currency": review.currency,
                    "status": review.status,
                    "alias": review.alias,
                    "frequency": review.frequency,
                }
                for review in self.get_reviews().values()
            ],
        }
        write_private_text(destination, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")

    def restore_backup(self, source: str | Path) -> tuple[int, int]:
        payload = json.loads(Path(source).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Invalid backup root: expected a JSON object")
        if payload.get("format") != "subwatch-backup" or payload.get("version") != 1:
            raise ValueError("Unsupported Subwatch backup")
        if not isinstance(payload.get("transactions"), list) or not isinstance(payload.get("reviews"), list):
            raise ValueError("Backup transactions and reviews must be lists")

        transactions = [_transaction_from_dict(item) for item in payload["transactions"]]
        reviews = [_review_from_dict(item) for item in payload["reviews"]]
        inserted = self.add_transactions(transactions)
        review_count = 0
        with self._connection:
            for review in reviews:
                cursor = self._connection.execute(
                    """
                    INSERT OR IGNORE INTO reviews
                    (merchant_key, currency, status, alias, frequency) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        review.merchant_key,
                        review.currency,
                        review.status,
                        review.alias,
                        review.frequency,
                    ),
                )
                review_count += max(0, cursor.rowcount)
        return inserted, review_count


def _transaction_to_dict(transaction: Transaction) -> dict[str, str]:
    return {
        "id": transaction.id,
        "booked_on": transaction.booked_on.isoformat(),
        "description": transaction.description,
        "merchant_key": transaction.merchant_key,
        "amount": str(transaction.amount),
        "currency": transaction.currency,
        "account": transaction.account,
        "source_name": transaction.source_name,
    }


def _transaction_from_dict(item: object) -> Transaction:
    if not isinstance(item, dict):
        raise ValueError("Invalid transaction in backup")
    try:
        transaction_id = str(item["id"])
        if not transaction_id or len(transaction_id) > 128:
            raise ValueError("Invalid transaction ID")
        amount = Decimal(str(item["amount"]))
        if not amount.is_finite():
            raise ValueError("Amount must be finite")
        currency = str(item["currency"]).upper()
        if len(currency) != 3 or not currency.isalpha():
            raise ValueError("Invalid currency")
        return Transaction(
            id=transaction_id,
            booked_on=date.fromisoformat(str(item["booked_on"])),
            description=str(item["description"]),
            merchant_key=str(item["merchant_key"]),
            amount=amount,
            currency=currency,
            account=str(item.get("account", "")),
            source_name=str(item.get("source_name", "")),
        )
    except (KeyError, ValueError, InvalidOperation) as exc:
        raise ValueError(f"Invalid transaction in backup: {exc}") from exc


def _review_from_dict(item: object) -> Review:
    if not isinstance(item, dict):
        raise ValueError("Invalid review in backup")
    status = str(item.get("status", ""))
    frequency = str(item.get("frequency", ""))
    if status not in ("unreviewed", "confirmed", "excluded"):
        raise ValueError("Invalid review status")
    if frequency not in ("auto", "monthly", "yearly"):
        raise ValueError("Invalid review frequency")
    merchant_key = str(item.get("merchant_key", ""))
    currency = str(item.get("currency", "")).upper()
    if not merchant_key or len(currency) != 3 or not currency.isalpha():
        raise ValueError("Invalid review identity")
    return Review(
        merchant_key=merchant_key,
        currency=currency,
        status=cast(Any, status),
        alias=str(item.get("alias", "")),
        frequency=cast(Any, frequency),
    )
