from __future__ import annotations

import re
from datetime import date
from typing import Any, Iterable

from app.schemas.common import CheckResult, ColumnResult
from app.utils.parsing import coerce, is_blank, parse_date, parse_number, to_text
from app.validations.base import Check, ColumnRule

#отдельные проверки по строкам и столбцам
def _check(
    code: str,
    severity: str,
    message: str,
    *,
    status: str = "FAIL",
    column: str | None = None,
    failed_rows: int = 0,
    examples: list[str] | None = None,
) -> CheckResult:
    return CheckResult(
        code=code,
        status=status,
        severity=severity,
        message=message,
        column=column,
        failed_rows=failed_rows,
        examples=examples or [],
    )


def _passed(code: str, message: str, *, column: str | None = None) -> CheckResult:
    return _check(code, "INFO", message, status="PASS", column=column)


def _worst_status(statuses: Iterable[str]) -> str:
    order = {"OK": 0, "WARNING": 1, "ERROR": 2}
    worst = "OK"
    for status in statuses:
        if order.get(status, 0) > order[worst]:
            worst = status
    return worst


def _examples(rows: list[dict[str, Any]]) -> list[str]:
    # показываем примеры проблемных строк
    return [
        f"строка {row.get('__row__', '?')}: <пусто>"
        for row in rows[:5]
    ]


def evaluate_check(
    check: Check,
    rule: ColumnRule,
    rows: list[dict[str, Any]],
    business_date: date,
    effective_date: date | None,
) -> tuple[int, list[str]]:#одинакоые проверки ко всем столбцам
    code = check.code
    params = check.params
    failed: list[dict[str, Any]] = []
    examples: list[str] = []

    #одно из двух полей должно быть заполнено
    if code == "required_if_empty":
        other = params.get("other")
        for row in rows:
            if is_blank(row.get(rule.name)) and is_blank(row.get(other)):
                failed.append(row)
                if len(examples) < 5:
                    examples.append(
                        f"строка {row.get('__row__', '?')}: поля "
                        f"{rule.name!r} и {other!r} пусты"
                    )
        return len(failed), examples

    if code == "unique":
        seen: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            value = row.get(rule.name)
            if is_blank(value):
                continue
            seen.setdefault(to_text(value), []).append(row)
        duplicates = 0
        for key, group in seen.items():
            if len(group) > 1:
                duplicates += len(group) - 1
                if len(examples) < 5:
                    examples.append(
                        f"{rule.name}={key!r}: {len(group)} строк "
                        f"(например, строка {group[0].get('__row__', '?')})"
                    )
        return duplicates, examples

    for row in rows:
        raw = row.get(rule.name)
        if is_blank(raw):
            continue

        ok = True
        actual_text = to_text(raw)
        detail = ""

        if code in {"date_equals_bd", "date_lte_bd", "date_gte_bd"}:
            parsed = parse_date(raw)
            if parsed is None:
                ok = False
                detail = "не удалось разобрать дату"
            else:
                target = effective_date or business_date
                if code == "date_equals_bd":
                    ok = parsed == target
                    detail = f"{parsed.isoformat()} != {target.isoformat()}"
                elif code == "date_lte_bd":
                    ok = parsed <= business_date
                    detail = f"{parsed.isoformat()} > {business_date.isoformat()}"
                else:
                    ok = parsed >= business_date
                    detail = f"{parsed.isoformat()} < {business_date.isoformat()}"

        elif code == "date_lte_today":
            parsed = parse_date(raw)
            if parsed is None:
                ok = False
                detail = "не удалось разобрать дату"
            else:
                today = date.today()
                ok = parsed <= today
                detail = f"{parsed.isoformat()} > {today.isoformat()}"

        elif code in {"date_gte_column", "date_lte_column"}:
            other_name = params.get("other")
            other_raw = row.get(other_name)
            if is_blank(other_raw):
                continue
            parsed = parse_date(raw)
            other = parse_date(other_raw)
            if parsed is None or other is None:
                ok = False
                detail = f"не удалось разобрать дату или {other_name!r}"
            elif code == "date_gte_column":
                ok = parsed >= other
                detail = f"{parsed.isoformat()} < {other.isoformat()} ({other_name})"
            else:
                ok = parsed <= other
                detail = f"{parsed.isoformat()} > {other.isoformat()} ({other_name})"

        elif code in {"min", "max", "gt", "lt", "equals"}:
            parsed = parse_number(raw)
            if parsed is None:
                ok = False
                detail = "не удалось разобрать число"
            else:
                expected = float(params["value"])
                if code == "min":
                    ok = parsed >= expected
                    detail = f"{parsed} < {expected}"
                elif code == "max":
                    ok = parsed <= expected
                    detail = f"{parsed} > {expected}"
                elif code == "gt":
                    ok = parsed > expected
                    detail = f"{parsed} <= {expected}"
                elif code == "lt":
                    ok = parsed < expected
                    detail = f"{parsed} >= {expected}"
                else:
                    ok = parsed == expected
                    detail = f"{parsed} != {expected}"

        elif code in {"ge_column", "le_column"}:
            other_name = params.get("other")
            other_raw = row.get(other_name)
            if is_blank(other_raw):
                continue
            parsed = parse_number(raw)
            other = parse_number(other_raw)
            if parsed is None or other is None:
                ok = False
                detail = f"не удалось разобрать число или {other_name!r}"
            elif code == "ge_column":
                ok = parsed >= other
                detail = f"{parsed} < {other} ({other_name})"
            else:
                ok = parsed <= other
                detail = f"{parsed} > {other} ({other_name})"

        elif code == "regex":
            pattern = params.get("pattern", "")
            ok = re.fullmatch(pattern, actual_text) is not None
            detail = f"не соответствует шаблону {pattern!r}"

        elif code == "in_set":
            values = {str(item) for item in params.get("values", [])}
            ok = actual_text in values
            detail = f"значение отсутствует в {sorted(values)}"

        elif code == "not_zero":
            parsed = parse_number(raw)
            ok = parsed is not None and parsed != 0
            detail = "значение равно 0 или не является числом"

        else:
            ok = False
            detail = f"неизвестный код проверки {code!r}"

        if not ok:
            failed.append(row)
            if len(examples) < 5:
                examples.append(
                    f"строка {row.get('__row__', '?')}: {actual_text[:100]} — {detail}"
                )

    return len(failed), examples


def validate_column(
    rule: ColumnRule,
    rows: list[dict[str, Any]],
    headers: list[str],
    business_date: date,
    effective_date: date | None,
) -> ColumnResult:
    checks: list[CheckResult] = []

    if rule.name not in headers:
        severity = "ERROR" if rule.required else "WARNING"
        checks.append(
            _check(
                "column_missing",
                severity,
                f"Столбец {rule.name!r} отсутствует в файле",
                column=rule.name,
            )
        )
        return ColumnResult(
            column=rule.name,
            status=severity,
            checks_total=1,
            checks_failed=1,
            checks=checks,
        )

    total = len(rows)
    blank_rows = [row for row in rows if is_blank(row.get(rule.name))]

    # обязательный столбец не должен быть пустым
    if rule.required:
        if blank_rows:
            checks.append(
                _check(
                    "required",
                    "ERROR",
                    f"Обязательный столбец {rule.name!r} пуст в {len(blank_rows)} из {total} строк",
                    column=rule.name,
                    failed_rows=len(blank_rows),
                    examples=_examples(blank_rows),
                )
            )
        else:
            checks.append(_passed("required", f"Столбец {rule.name!r} заполнен"))

    # проверка типа и формата
    invalid_values: list[str] = []
    invalid_count = 0
    for row in rows:
        raw = row.get(rule.name)
        if is_blank(raw):
            continue
        ok, _ = coerce(raw, rule.dtype)
        if not ok:
            invalid_count += 1
            if len(invalid_values) < 5:
                invalid_values.append(
                    f"строка {row.get('__row__', '?')}: {to_text(raw)[:100]}"
                )
    if invalid_count:
        severity = "ERROR" if rule.required else "WARNING"
        checks.append(
            _check(
                "type_format",
                severity,
                f"Значения столбца {rule.name!r} не соответствуют типу {rule.dtype!r}: "
                f"{invalid_count} строк",
                column=rule.name,
                failed_rows=invalid_count,
                examples=invalid_values,
            )
        )
    else:
        checks.append(_passed("type_format", f"Тип столбца {rule.name!r} в порядке"))

    # декларативные проверки из validations
    for check in rule.checks:
        failed_count, examples = evaluate_check(
            check, rule, rows, business_date, effective_date
        )
        if failed_count:
            checks.append(
                _check(
                    check.code,
                    check.severity,
                    f"Проверка {check.code} для столбца {rule.name!r} не пройдена: "
                    f"{failed_count} строк",
                    column=rule.name,
                    failed_rows=failed_count,
                    examples=examples,
                )
            )
        else:
            checks.append(_passed(check.code, f"Проверка {check.code} пройдена"))

    failed_checks = [check for check in checks if check.status == "FAIL"]
    status = _worst_status(check.severity for check in failed_checks)
    return ColumnResult(
        column=rule.name,
        status=status,
        checks_total=len(checks),
        checks_passed=len(checks) - len(failed_checks),
        checks_failed=len(failed_checks),
        checks=checks,
    )
