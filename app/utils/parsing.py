"""Разбор значений из excel: даты, числа, флаги, isin, валюты."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

BLANK_STRINGS = {"", "none", "null", "nan", "nat", "n/a", "na", "-", "—"}
TRUE_STRINGS = {"1", "true", "yes", "y", "да"}
FALSE_STRINGS = {"0", "false", "no", "n", "нет"}

ISIN_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")
CURRENCY_RE = re.compile(r"^(?:[A-Z]{3}|\d{1,4})$")
DATE_RE = re.compile(r"^\d{8}$")


def is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in BLANK_STRINGS
    return False


def to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def parse_number(value: Any) -> float | None:
    if is_blank(value):
        return None
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float, Decimal)):
        return float(value)
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if not text:
        return None
    # в выгрузках встречается запятая как десятичный разделитель
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parse_date(value: Any) -> date | None:
    if is_blank(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        number = float(value)
        if number.is_integer() and 19000101 <= int(number) <= 22001231:
            try:
                return datetime.strptime(str(int(number)), "%Y%m%d").date()
            except ValueError:
                return None
        # excel хранит дату числом от 1899-12-30
        if 1 <= number <= 100000:
            return (datetime(1899, 12, 30) + timedelta(days=number)).date()
        return None

    text = str(value).strip()
    if not text:
        return None
    if DATE_RE.fullmatch(text):
        try:
            return datetime.strptime(text, "%Y%m%d").date()
        except ValueError:
            return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        pass
    for fmt in (
        "%d.%m.%Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y%m%d",
        "%d.%m.%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    try:
        return parse_date(float(text))
    except (TypeError, ValueError):
        return None


def parse_datetime(value: Any) -> datetime | None:
    if is_blank(value):
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    parsed = parse_date(value)
    if parsed is not None:
        return datetime.combine(parsed, datetime.min.time())
    return None


def parse_flag(value: Any) -> int | None:
    if is_blank(value):
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float, Decimal)):
        number = float(value)
        if number == 1:
            return 1
        if number == 0:
            return 0
        return None
    text = str(value).strip().lower()
    if text in TRUE_STRINGS:
        return 1
    if text in FALSE_STRINGS:
        return 0
    number = parse_number(text)
    if number == 1:
        return 1
    if number == 0:
        return 0
    return None


def parse_isin(value: Any) -> str | None:
    if is_blank(value):
        return None
    text = str(value).strip().upper()
    return text if ISIN_RE.fullmatch(text) else None


def parse_currency(value: Any) -> str | None:
    if is_blank(value):
        return None
    text = str(value).strip().upper()
    return text if CURRENCY_RE.fullmatch(text) else None


def coerce(value: Any, dtype: str) -> tuple[bool, Any]:
    """Проверить, что значение подходит под тип столбца."""
    if dtype == "string":
        return True, to_text(value)
    if dtype == "number":
        parsed = parse_number(value)
        return parsed is not None, parsed
    if dtype == "integer":
        parsed = parse_number(value)
        ok = parsed is not None and float(parsed).is_integer()
        return ok, int(parsed) if ok else None
    if dtype == "date":
        parsed = parse_date(value)
        return parsed is not None, parsed
    if dtype == "datetime":
        parsed = parse_datetime(value)
        return parsed is not None, parsed
    if dtype == "flag":
        parsed = parse_flag(value)
        return parsed is not None, parsed
    if dtype == "isin":
        parsed = parse_isin(value)
        return parsed is not None, parsed
    if dtype == "currency":
        parsed = parse_currency(value)
        return parsed is not None, parsed
    return False, None
