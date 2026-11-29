from __future__ import annotations

import time
from datetime import date, timedelta
from typing import Iterable

from openpyxl.utils.exceptions import InvalidFileException

from app.schemas.common import CheckResult, ColumnResult
from app.schemas.run import TableResult
from app.services.checks import _check, _examples, _passed, _worst_status, validate_column
from app.services.excel_loader import (
    count_rows_on_date,
    read_dataset,
    resolve_file,
    select_slice,
)
from app.utils.parsing import to_text
from app.validations.base import TableDefinition


def _table_status(
    checks: list[CheckResult],
    columns: list[ColumnResult],
    priority: str,
) -> str:
    statuses: list[str] = [check.severity for check in checks if check.status == "FAIL"]
    statuses += [column.status for column in columns]
    status = _worst_status(statuses)
    # р1 таблицы не блокируют процесс: ошибка понижается до предупреждения
    if status == "ERROR" and priority != "P0":
        return "WARNING"
    return status


def _fmt_date(value: date | None) -> str:
    return value.isoformat() if value else "—"


def validate_table(
    table: TableDefinition,
    business_date: date,
    require_t2: bool = False,
    explicit_path: str | None = None,
) -> TableResult:
    started = time.perf_counter()
    checks: list[CheckResult] = []
    columns: list[ColumnResult] = []
    result = TableResult(
        table=table.name,
        display_name=table.title,
        process=table.process,
        priority=table.priority,
        status="ERROR",
        requested_business_date=business_date.isoformat(),
    )

    path = resolve_file(table, explicit_path=explicit_path)
    if path is None:
        message = f"Не найден файл по маске {table.file_glob!r}"
        checks.append(_check("file_present", "ERROR", message))
        result.checks = checks
        result.checks_total = 1
        result.checks_failed = 1
        result.error = message
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    result.file = str(path)
    checks.append(_passed("file_present", f"Используется файл {path.name}"))

    try:
        dataset = read_dataset(table, path)
    except (OSError, ValueError, InvalidFileException, KeyError) as exc:
        message = f"Не удалось прочитать файл {path.name}: {exc}"
        checks.append(_check("file_readable", "ERROR", message))
        result.checks = checks
        result.checks_total = 1
        result.checks_failed = 1
        result.error = message
        result.duration_ms = int((time.perf_counter() - started) * 1000)
        return result

    headers = dataset.headers

    # проверка схемы обязательные и необязательные столбцы
    missing_required = [
        column.name for column in table.columns if column.required and column.name not in headers
    ]
    missing_optional = [
        column.name for column in table.columns if not column.required and column.name not in headers
    ]
    if missing_required:
        checks.append(
            _check(
                "schema_required",
                "ERROR",
                f"Отсутствуют обязательные столбцы: {', '.join(missing_required)}",
                failed_rows=len(missing_required),
            )
        )
    else:
        checks.append(_passed("schema_required", "Все обязательные столбцы присутствуют"))
    if missing_optional:
        checks.append(
            _check(
                "schema_optional",
                "WARNING",
                f"Отсутствуют необязательные столбцы: {', '.join(missing_optional)}",
                failed_rows=len(missing_optional),
            )
        )
    else:
        checks.append(_passed("schema_optional", "Все необязательные столбцы присутствуют"))

    selection = select_slice(dataset, table, business_date)
    result.rows_total = len(dataset.rows)
    result.rows_target = len(selection.rows)
    result.rows_previous = selection.previous_count
    result.effective_business_date = _fmt_date(selection.effective_date)
    result.previous_business_date = (
        selection.previous_date.isoformat() if selection.previous_date else None
    )

    if selection.issue:
        severity = "ERROR" if table.priority == "P0" else "WARNING"
        checks.append(_check("business_date_slice", severity, selection.issue))
    elif selection.effective_date:
        if table.business_date_mode == "exact":
            if selection.effective_date == business_date:
                checks.append(
                    _passed(
                        "business_date_match",
                        f"Срез соответствует дате {business_date.isoformat()}",
                    )
                )
            else:
                severity = "ERROR" if table.priority == "P0" else "WARNING"
                checks.append(
                    _check(
                        "business_date_match",
                        severity,
                        f"Нет среза на дату {business_date.isoformat()}; "
                        f"использован срез {selection.effective_date.isoformat()}",
                    )
                )
        elif selection.effective_date == business_date:
            checks.append(
                _passed(
                    "business_date_match",
                    f"Использован последний срез {business_date.isoformat()}",
                )
            )
        else:
            checks.append(
                _check(
                    "business_date_match",
                    "WARNING",
                    f"На дату {business_date.isoformat()} среза нет; "
                    f"использован последний срез {selection.effective_date.isoformat()}",
                )
            )

        fresh_threshold = business_date - timedelta(days=2)
        if selection.effective_date >= fresh_threshold:
            checks.append(
                _passed(
                    "date_freshness",
                    f"Срез {selection.effective_date.isoformat()} не старше t-2",
                )
            )
        else:
            checks.append(
                _check(
                    "date_freshness",
                    "WARNING",
                    f"Срез {selection.effective_date.isoformat()} старше t-2 "
                    f"({fresh_threshold.isoformat()})",
                )
            )

    # наличие данных за t-2
    if require_t2:
        target_t2 = business_date - timedelta(days=2)
        t2_count = count_rows_on_date(table, target_t2)
        if t2_count > 0:
            checks.append(
                _passed("exists_t2", f"За t-2 ({target_t2.isoformat()}) строк: {t2_count}")
            )
        else:
            severity = "ERROR" if table.priority == "P0" else "WARNING"
            checks.append(
                _check("exists_t2", severity, f"Нет данных за t-2 ({target_t2.isoformat()})")
            )

    if result.rows_target == 0:
        severity = "ERROR" if table.priority == "P0" else "WARNING"
        checks.append(_check("rows_present", severity, "В выбранном срезе нет строк"))
    else:
        checks.append(_passed("rows_present", f"В срезе строк: {result.rows_target}"))

    # сравнение количества строк с предыдущим срезом
    if result.rows_previous > 0:
        delta = (result.rows_target - result.rows_previous) / result.rows_previous * 100
        result.row_count_delta_pct = round(delta, 2)
        if abs(delta) > table.row_count_error_pct:
            severity = "ERROR"
        elif abs(delta) > table.row_count_warning_pct:
            severity = "WARNING"
        else:
            severity = "INFO"
        checks.append(
            _check(
                "row_count_delta",
                severity,
                f"Строк сейчас {result.rows_target}, было {result.rows_previous}; "
                f"отклонение {delta:+.2f}%",
                status="PASS" if severity == "INFO" else "FAIL",
            )
        )
    else:
        checks.append(
            _passed("row_count_delta", "Предыдущий срез для сравнения не найден")
        )

    # ключи: пустые значения и дубликаты
    if selection.rows:
        key_columns = [name for name in table.key_columns if name in headers]
        if len(key_columns) != len(table.key_columns):
            missing_keys = [name for name in table.key_columns if name not in headers]
            checks.append(
                _check(
                    "key_columns",
                    "ERROR",
                    f"Не найдены ключевые столбцы: {', '.join(missing_keys)}",
                )
            )
        else:
            null_key_rows = [
                row for row in selection.rows
                if any(to_text(row.get(name)) == "" for name in key_columns)
            ]
            if null_key_rows:
                checks.append(
                    _check(
                        "key_null",
                        "ERROR",
                        f"Пустые значения в ключе ({', '.join(key_columns)}): "
                        f"{len(null_key_rows)} строк",
                        failed_rows=len(null_key_rows),
                        examples=_examples(null_key_rows),
                    )
                )
            else:
                checks.append(_passed("key_null", "Ключевые столбцы заполнены"))

            groups: dict[tuple[str, ...], int] = {}
            for row in selection.rows:
                key = tuple(to_text(row.get(name)) for name in key_columns)
                if any(item == "" for item in key):
                    continue
                groups[key] = groups.get(key, 0) + 1
            duplicate_rows = sum(count - 1 for count in groups.values() if count > 1)
            if duplicate_rows:
                ratio = duplicate_rows / max(len(selection.rows), 1)
                severity = "ERROR" if ratio > 0.01 else "WARNING"
                examples = [
                    f"{dict(zip(key_columns, key))}: {count} строк"
                    for key, count in groups.items()
                    if count > 1
                ][:5]
                checks.append(
                    _check(
                        "key_duplicates",
                        severity,
                        f"Дубликаты по ключу ({', '.join(key_columns)}): "
                        f"{duplicate_rows} лишних строк ({ratio:.2%})",
                        failed_rows=duplicate_rows,
                        examples=examples,
                    )
                )
            else:
                checks.append(_passed("key_duplicates", "Дубликатов по ключу нет"))

    if selection.rows:
        for column in table.columns:
            columns.append(
                validate_column(
                    column,
                    selection.rows,
                    headers,
                    business_date,
                    selection.effective_date,
                )
            )

    result.checks = checks
    result.columns = columns
    result.checks_total = len(checks) + sum(column.checks_total for column in columns)
    result.checks_failed = (
        sum(1 for check in checks if check.status == "FAIL")
        + sum(column.checks_failed for column in columns)
    )
    result.status = _table_status(checks, columns, table.priority)
    result.duration_ms = int((time.perf_counter() - started) * 1000)
    return result


def worst_table_status(results: Iterable[TableResult]) -> str:
    statuses = [result.status for result in results]
    return _worst_status(statuses)
