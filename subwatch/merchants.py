from __future__ import annotations

import re
import unicodedata

_PREFIXES_TO_DROP = {"PAYPAL", "STRIPE", "PAYJP"}
_TRAILING_NOISE = {"BILL", "BILLING", "PAYMENT", "RECURRING", "SUBSCRIPTION"}


def normalize_merchant(description: str) -> str:
    value = unicodedata.normalize("NFKC", description).upper().strip()
    value = value.replace("_", " ")
    value = re.sub(r"[^\w]+", " ", value, flags=re.UNICODE)
    tokens = [token for token in value.split() if token]

    while len(tokens) > 1 and tokens[0] in _PREFIXES_TO_DROP:
        tokens.pop(0)
    while len(tokens) > 1 and tokens[-1] in _TRAILING_NOISE:
        tokens.pop()
    while len(tokens) > 1:
        token = tokens[-1]
        is_long_number = token.isdigit() and len(token) >= 3
        is_long_reference = len(token) >= 8 and any(char.isdigit() for char in token)
        if not (is_long_number or is_long_reference):
            break
        tokens.pop()

    return " ".join(tokens) if tokens else "UNKNOWN"


def default_display_name(merchant_key: str) -> str:
    return merchant_key.title()
