from __future__ import annotations

import csv
import hashlib
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from .merchants import normalize_merchant
from .models import ImportIssue, ImportResult, Transaction

MAX_FILE_BYTES = 50 * 1024 * 1024
AmountConvention = Literal["negative_expenses", "positive_expenses"]


@dataclass(frozen=True, slots=True)
class ColumnMapping:
    date: str
    description: str
    amount: str = ""
    debit: str = ""
    credit: str = ""
    currency: str = ""
    account: str = ""


@dataclass(frozen=True, slots=True)
class ImportOptions:
    mapping: ColumnMapping
    default_currency: str = "JPY"
    default_account: str = ""
    amount_convention: AmountConvention = "negative_expenses"


@dataclass(frozen=True, slots=True)
class CSVTable:
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    encoding: str
    delimiter: str

    def row_dict(self, row: tuple[str, ...]) -> dict[str, str]:
        return {header: row[index] if index < len(row) else "" for index, header in enumerate(self.headers)}


_HEADER_ALIASES: dict[str, set[str]] = {
    "date": {
        "date", "transactiondate", "postingdate", "posteddate", "bookeddate",
        "日付", "取引日", "利用日", "利用年月日", "ご利用日", "確定日",
    },
    "description": {
        "description", "merchant", "merchantname", "name", "details", "memo",
        "narrative", "payee", "摘要", "内容", "取引内容", "利用先", "加盟店", "ご利用先",
    },
    "amount": {"amount", "transactionamount", "金額", "取引金額", "利用金額", "ご利用金額"},
    "debit": {
        "debit", "debitamount", "withdrawal", "withdrawalamount", "paidout",
        "出金", "出金額", "引出し", "お引出し", "円貨出金", "支払金額",
    },
    "credit": {
        "credit", "creditamount", "deposit", "depositamount", "paidin",
        "入金", "入金額", "預入れ", "お預入れ", "円貨入金", "返金",
    },
    "currency": {"currency", "currencycode", "通貨", "通貨コード"},
    "account": {"account", "accountname", "accountnumber", "口座", "口座名", "口座番号"},
}


def _normalize_header(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return "".join(char for char in value if char.isalnum())


def auto_mapping(headers: tuple[str, ...]) -> ColumnMapping:
    selected: dict[str, str] = {}
    for header in headers:
        normalized = _normalize_header(header)
        for field, aliases in _HEADER_ALIASES.items():
            if field not in selected and normalized in {_normalize_header(alias) for alias in aliases}:
                selected[field] = header
                break
    return ColumnMapping(
        date=selected.get("date", ""),
        description=selected.get("description", ""),
        amount=selected.get("amount", ""),
        debit=selected.get("debit", ""),
        credit=selected.get("credit", ""),
        currency=selected.get("currency", ""),
        account=selected.get("account", ""),
    )


def _decode(data: bytes, requested_encoding: str | None) -> tuple[str, str]:
    if requested_encoding:
        candidates = [requested_encoding]
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        candidates = ["utf-16", "utf-8-sig", "cp932", "shift_jis", "gb18030"]
    else:
        candidates = ["utf-8-sig", "cp932", "shift_jis", "gb18030"]

    errors: list[str] = []
    for encoding in candidates:
        try:
            return data.decode(encoding), encoding
        except UnicodeDecodeError as exc:
            errors.append(f"{encoding}: {exc}")
    raise ValueError("Unable to decode CSV. Select the correct encoding. " + "; ".join(errors))


def read_csv_table(path: str | Path, encoding: str | None = None) -> CSVTable:
    source = Path(path)
    if source.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("CSV is larger than the 50 MiB import limit.")
    data = source.read_bytes()
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("CSV is larger than the 50 MiB import limit.")
    text, used_encoding = _decode(data, encoding)
    if not text.strip():
        raise ValueError("The CSV file is empty.")

    sample = text[:16384]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","
    reader = csv.reader(text.splitlines(), delimiter=delimiter)
    raw_rows = [tuple(cell.strip() for cell in row) for row in reader if any(cell.strip() for cell in row)]
    if not raw_rows:
        raise ValueError("The CSV file has no rows.")

    headers = list(raw_rows[0])
    if not any(headers):
        raise ValueError("The first non-empty row must contain column names.")
    seen: dict[str, int] = {}
    for index, header in enumerate(headers):
        base = header or f"Column {index + 1}"
        seen[base] = seen.get(base, 0) + 1
        headers[index] = base if seen[base] == 1 else f"{base} ({seen[base]})"

    rows: list[tuple[str, ...]] = []
    for raw in raw_rows[1:]:
        if len(raw) > len(headers):
            for index in range(len(headers), len(raw)):
                headers.append(f"Column {index + 1}")
        rows.append(raw)
    if not rows:
        raise ValueError("The CSV file contains headers but no transactions.")
    return CSVTable(tuple(headers), tuple(rows), used_encoding, delimiter)


def parse_date(value: str) -> date:
    value = unicodedata.normalize("NFKC", value).strip()
    japanese = re.fullmatch(r"(\d{4})年(\d{1,2})月(\d{1,2})日?", value)
    if japanese:
        return date(*(int(part) for part in japanese.groups()))
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y%m%d", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unsupported date: {value!r}")


def parse_decimal(value: str) -> Decimal:
    value = unicodedata.normalize("NFKC", value).strip()
    if not value:
        raise ValueError("Missing amount")
    negative = value.startswith("(") and value.endswith(")")
    if negative:
        value = value[1:-1]
    value = re.sub(r"^[A-Z]{3}\s+", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+[A-Z]{3}$", "", value, flags=re.IGNORECASE)
    value = re.sub(r"[\s¥￥$€£]", "", value)

    if "," in value and "." in value:
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+", value):
            value = value.replace(",", "")
        else:
            value = value.replace(",", ".")
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Unsupported amount: {value!r}") from exc
    if not result.is_finite():
        raise ValueError("Amount must be finite")
    return -result if negative else result


def _cell(row: dict[str, str], column: str) -> str:
    return row.get(column, "").strip() if column else ""


def _transaction_amount(row: dict[str, str], options: ImportOptions) -> Decimal:
    mapping = options.mapping
    if mapping.amount:
        raw = parse_decimal(_cell(row, mapping.amount))
        return -raw if options.amount_convention == "negative_expenses" else raw

    debit_text = _cell(row, mapping.debit)
    credit_text = _cell(row, mapping.credit)
    debit = abs(parse_decimal(debit_text)) if debit_text else Decimal(0)
    credit = abs(parse_decimal(credit_text)) if credit_text else Decimal(0)
    if debit and credit:
        raise ValueError("Both debit and credit contain non-zero amounts")
    if not debit and not credit:
        raise ValueError("Both debit and credit are empty or zero")
    return debit if debit else -credit


def import_transactions(table: CSVTable, options: ImportOptions, source_name: str = "") -> ImportResult:
    mapping = options.mapping
    if mapping.date not in table.headers or mapping.description not in table.headers:
        raise ValueError("Map both the date and description columns.")
    has_single_amount = mapping.amount in table.headers and bool(mapping.amount)
    has_split_amount = all(column in table.headers and bool(column) for column in (mapping.debit, mapping.credit))
    if not has_single_amount and not has_split_amount:
        raise ValueError("Map either one amount column or both debit and credit columns.")
    if has_single_amount and (mapping.debit or mapping.credit):
        raise ValueError("Use either a single amount mapping or split debit/credit mappings, not both.")

    default_currency = options.default_currency.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", default_currency):
        raise ValueError("Default currency must be a three-letter code such as JPY or USD.")

    transactions: list[Transaction] = []
    issues: list[ImportIssue] = []
    occurrences: dict[str, int] = {}
    for row_number, raw_row in enumerate(table.rows, start=2):
        row = table.row_dict(raw_row)
        try:
            booked_on = parse_date(_cell(row, mapping.date))
            description = _cell(row, mapping.description)
            if not description:
                raise ValueError("Description is empty")
            amount = _transaction_amount(row, options)
            currency = (_cell(row, mapping.currency) or default_currency).upper()
            if not re.fullmatch(r"[A-Z]{3}", currency):
                raise ValueError(f"Invalid currency: {currency!r}")
            account = _cell(row, mapping.account) or options.default_account.strip()
            normalized_description = " ".join(unicodedata.normalize("NFKC", description).split())
            identity = "|".join(
                (booked_on.isoformat(), normalized_description, str(amount), currency, account)
            )
            base_hash = hashlib.sha256(identity.encode("utf-8")).hexdigest()
            occurrence = occurrences.get(base_hash, 0)
            occurrences[base_hash] = occurrence + 1
            transaction_id = hashlib.sha256(f"{base_hash}|{occurrence}".encode("ascii")).hexdigest()
            transactions.append(
                Transaction(
                    id=transaction_id,
                    booked_on=booked_on,
                    description=normalized_description,
                    merchant_key=normalize_merchant(normalized_description),
                    amount=amount,
                    currency=currency,
                    account=account,
                    source_name=source_name,
                )
            )
        except (ValueError, InvalidOperation) as exc:
            issues.append(ImportIssue(row_number, str(exc)))
    return ImportResult(tuple(transactions), tuple(issues), table.encoding, table.delimiter)


def import_csv(path: str | Path, options: ImportOptions) -> ImportResult:
    source = Path(path)
    table = read_csv_table(source)
    return import_transactions(table, options, source.name)
