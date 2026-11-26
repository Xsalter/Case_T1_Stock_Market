from __future__ import annotations

import csv
import io
from typing import Any

from app.schemas.report import CSV_COLUMNS
from app.schemas.run import RunResponse, TableResult

STATUS_RU = {
    "RUNNING": "ВЫПОЛНЯЕТСЯ",
    "SUCCESS": "УСПЕХ",
    "WARNING": "С ПРЕДУПРЕЖДЕНИЯМИ",
    "ERROR": "ОШИБКА",
}


def _status(value: str) -> str:
    return STATUS_RU.get(value, value)


def build_text_report(run: RunResponse) -> str:
    lines: list[str] = []
    lines.append("ОТЧЁТ О ПРОВЕРКЕ ВХОДНЫХ ДАННЫХ RR / KRS")
    lines.append(f"Запуск: {run.run_id}")
    lines.append(f"Сценарий: {run.scenario_title} ({run.scenario_code})")
    lines.append(f"Бизнес-дата: {run.business_date.isoformat()}")
    lines.append(f"Статус: {_status(run.status)}")
    lines.append(f"Таблиц в запуске: {len(run.tables)}")
    lines.append("")
    lines.append("СВОДКА")
    for key, title in (
        ("tables_total", "Всего таблиц"),
        ("tables_ok", "Таблиц OK"),
        ("tables_warning", "Таблиц с предупреждениями"),
        ("tables_error", "Таблиц с ошибками"),
        ("checks_total", "Всего проверок"),
        ("checks_failed", "Провалено проверок"),
        ("errors", "Ошибок ERROR"),
        ("warnings", "Предупреждений WARNING"),
        ("duration_ms", "Длительность, мс"),
    ):
        if key in run.summary:
            lines.append(f"  {title}: {run.summary[key]}")
    lines.append("")

    for index, result in enumerate(run.results, start=1):
        lines.append("-" * 78)
        lines.append(f"{index}. {result.display_name} [{result.table}]")
        lines.append(
            f"   Процесс: {result.process} | Приоритет: {result.priority} | "
            f"Статус: {_status(result.status)}"
        )
        lines.append(f"   Файл: {result.file or '—'}")
        lines.append(
            f"   Дата запроса: {result.requested_business_date or '—'} | "
            f"Дата среза: {result.effective_business_date or '—'} | "
            f"Предыдущий срез: {result.previous_business_date or '—'}"
        )
        lines.append(
            f"   Строк в файле: {result.rows_total} | "
            f"строк в срезе: {result.rows_target} | "
            f"строк в предыдущем срезе: {result.rows_previous}"
        )
        if result.error:
            lines.append(f"   Критическая ошибка: {result.error}")

        table_failures = [check for check in result.checks if check.status == "FAIL"]
        if table_failures:
            lines.append("   Проверки таблицы:")
            for check in table_failures:
                lines.append(f"     [{check.severity}] {check.code}: {check.message}")
                for example in check.examples:
                    lines.append(f"       - {example}")

        column_failures = [
            (column, check)
            for column in result.columns
            for check in column.checks
            if check.status == "FAIL"
        ]
        if column_failures:
            lines.append("   Проверки столбцов:")
            for column, check in column_failures:
                lines.append(
                    f"     [{check.severity}] {column.column}.{check.code}: {check.message}"
                )
                for example in check.examples:
                    lines.append(f"       - {example}")

        if not table_failures and not column_failures:
            lines.append("   Замечаний нет.")
        lines.append("")

    lines.append(
        f"Итог: {_status(run.status)}. "
        f"Таблиц: {run.summary.get('tables_total', len(run.results))}, "
        f"ошибок: {run.summary.get('errors', 0)}, "
        f"предупреждений: {run.summary.get('warnings', 0)}."
    )
    return "\n".join(lines) + "\n"


def _csv_row(run: RunResponse, result: TableResult, **values: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "run_id": run.run_id,
        "scenario_code": run.scenario_code,
        "business_date": run.business_date.isoformat(),
        "table": result.table,
        "table_title": result.display_name,
        "process": result.process,
        "priority": result.priority,
        "table_status": result.status,
        "file": result.file or "",
        "effective_business_date": result.effective_business_date or "",
        "rows_total": result.rows_total,
        "rows_target": result.rows_target,
        "rows_previous": result.rows_previous,
        "row_count_delta_pct": (
            result.row_count_delta_pct if result.row_count_delta_pct is not None else ""
        ),
        "column": "",
        "check_code": "",
        "check_status": "",
        "severity": "",
        "failed_rows": "",
        "message": "",
        "examples": "",
    }
    row.update(values)
    return row


def build_csv_report(run: RunResponse) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer, fieldnames=list(CSV_COLUMNS), delimiter=";", lineterminator="\r\n"
    )
    writer.writeheader()

    for result in run.results:
        if not result.checks:
            writer.writerow(_csv_row(run, result, message="Проверки таблицы не выполнялись"))
        for check in result.checks:
            writer.writerow(
                _csv_row(
                    run,
                    result,
                    column=check.column or "",
                    check_code=check.code,
                    check_status=check.status,
                    severity=check.severity,
                    failed_rows=check.failed_rows,
                    message=check.message,
                    examples=" | ".join(check.examples),
                )
            )
        for column in result.columns:
            for check in column.checks:
                writer.writerow(
                    _csv_row(
                        run,
                        result,
                        column=check.column or column.column,
                        check_code=check.code,
                        check_status=check.status,
                        severity=check.severity,
                        failed_rows=check.failed_rows,
                        message=check.message,
                        examples=" | ".join(check.examples),
                    )
                )
    return buffer.getvalue()
