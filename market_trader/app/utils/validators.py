from __future__ import annotations

import re


TICKER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9.\-=/]{0,14}$")


def normalize_ticker(raw_value: str) -> str:
    return raw_value.strip().upper().replace(" ", "")


def is_valid_ticker(value: str) -> bool:
    normalized = normalize_ticker(value)
    return bool(normalized) and bool(TICKER_PATTERN.fullmatch(normalized))
