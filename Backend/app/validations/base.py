from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# чем больше число, тем важнее статус
SEVERITY_ORDER = {"INFO": 0, "WARNING": 1, "ERROR": 2}

VALID_DTYPES = {
    "string",
    "number",
    "integer",
    "date",
    "datetime",
    "flag",
    "isin",
    "currency",
}


@dataclass(frozen=True)
class Check:
    """Одна проверка столбца."""

    code: str
    severity: str = "ERROR"
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ColumnRule:
    """Правило одного столбца таблицы."""

    name: str
    dtype: str = "string"
    required: bool = False
    checks: tuple[Check, ...] = ()
    description: str = ""


@dataclass(frozen=True)
class TableDefinition:
    """Полное описание проверяемой таблицы."""

    name: str
    title: str
    process: str
    priority: str
    file_glob: str
    business_date_column: str
    key_columns: tuple[str, ...] = ()
    columns: tuple[ColumnRule, ...] = ()
    sheet: str | None = None
    business_date_mode: str = "exact"  # exact или latest_le
    file_exclude_prefixes: tuple[str, ...] = ()
    row_count_warning_pct: float = 20.0
    row_count_error_pct: float = 50.0


def col(
    name: str,
    dtype: str = "string",
    required: bool = False,
    checks: tuple[Check, ...] = (),
    description: str = "",
) -> ColumnRule:
    if dtype not in VALID_DTYPES:
        raise ValueError(f"Неизвестный тип столбца: {dtype!r}")
    return ColumnRule(
        name=name,
        dtype=dtype,
        required=required,
        checks=checks,
        description=description,
    )


def chk(code: str, severity: str = "ERROR", **params: Any) -> Check:
    if severity not in SEVERITY_ORDER:
        raise ValueError(f"Неизвестная важность проверки: {severity!r}")
    return Check(code=code, severity=severity, params=params)
