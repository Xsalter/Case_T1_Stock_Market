from __future__ import annotations

import asyncio
import time
import uuid
from datetime import date, datetime, timezone

from app.services import catalog_service
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run import Run
from app.schemas.common import CheckResult
from app.schemas.run import RunCreate, RunListItem, RunResponse, TableResult
from app.services import validation_service
from app.validations.registry import TABLES, get_table


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _to_response(run: Run) -> RunResponse:
    return RunResponse(
        run_id=run.id,
        scenario_code=run.scenario_code,
        scenario_title=run.scenario_title,
        business_date=run.business_date,
        status=run.status,
        created_at=run.created_at,
        finished_at=run.finished_at,
        tables=run.tables or [],
        summary=run.summary or {},
        results=[TableResult.model_validate(item) for item in (run.results or [])],
    )


def _error_result(table_name: str, business_date: date, message: str) -> TableResult:
    # одна упавшая таблица не должна ломать весь запуск
    table = TABLES.get(table_name)
    return TableResult(
        table=table_name,
        display_name=table.title if table else table_name,
        process=table.process if table else "?",
        priority=table.priority if table else "?",
        status="ERROR",
        requested_business_date=business_date.isoformat(),
        checks=[
            CheckResult(
                code="validation_failed",
                status="FAIL",
                severity="ERROR",
                message=message,
            )
        ],
        checks_total=1,
        checks_failed=1,
        error=message,
    )


def _build_summary(
    results: list[TableResult],
    started: float,
    scenario_code: str,
    business_date: date,
) -> dict:
    failed_checks = [
        check
        for result in results
        for check in (
            list(result.checks)
            + [check for column in result.columns for check in column.checks]
        )
        if check.status == "FAIL"
    ]
    return {
        "scenario_code": scenario_code,
        "business_date": business_date.isoformat(),
        "tables_total": len(results),
        "tables_ok": sum(1 for result in results if result.status == "OK"),
        "tables_warning": sum(1 for result in results if result.status == "WARNING"),
        "tables_error": sum(1 for result in results if result.status == "ERROR"),
        "p0_errors": sum(
            1 for result in results if result.priority == "P0" and result.status == "ERROR"
        ),
        "p1_errors": sum(
            1 for result in results if result.priority != "P0" and result.status == "ERROR"
        ),
        "checks_total": sum(result.checks_total for result in results),
        "checks_failed": sum(result.checks_failed for result in results),
        "errors": sum(1 for check in failed_checks if check.severity == "ERROR"),
        "warnings": sum(1 for check in failed_checks if check.severity == "WARNING"),
        "rows_total": sum(result.rows_target for result in results),
        "duration_ms": int((time.perf_counter() - started) * 1000),
    }


def _overall_status(results: list[TableResult]) -> str:
    if any(result.status == "ERROR" for result in results):
        return "ERROR"
    if any(result.status == "WARNING" for result in results):
        return "WARNING"
    return "SUCCESS"


async def start_run(db: AsyncSession, payload: RunCreate) -> RunResponse:
    resolved = catalog_service.resolve_tables(payload.scenario_code, payload.tables)

    require_t2 = (
        payload.require_t2
        if payload.require_t2 is not None
        else bool(resolved["requires_t2"])
    )

    started = time.perf_counter()
    run = Run(
        id=str(uuid.uuid4()),
        scenario_code=resolved["scenario_code"],
        scenario_title=resolved["scenario_title"],
        business_date=payload.business_date,
        status="RUNNING",
        tables=resolved["tables"],
        summary={},
        results=[],
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # проверки выносим их в отдельные потоки
    tasks = [
        asyncio.to_thread(
            validation_service.validate_table,
            get_table(name),
            payload.business_date,
            require_t2,
        )
        for name in resolved["tables"]
    ]
    raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[TableResult] = []
    for name, item in zip(resolved["tables"], raw_results):
        if isinstance(item, BaseException):
            results.append(_error_result(name, payload.business_date, str(item)))
        else:
            results.append(item)

    summary = _build_summary(results, started, resolved["scenario_code"], payload.business_date)
    run.status = _overall_status(results)
    run.results = [result.model_dump(mode="json") for result in results]
    run.summary = summary
    run.finished_at = _now()
    await db.commit()
    await db.refresh(run)
    return _to_response(run)


async def get_run(db: AsyncSession, run_id: str) -> RunResponse | None:
    run = await db.get(Run, run_id)
    return _to_response(run) if run else None


async def list_runs(
    db: AsyncSession,
    limit: int = 50,
    status: str | None = None,
    scenario_code: str | None = None,
    business_date: date | None = None,
) -> list[RunListItem]:
    query = select(Run).order_by(Run.created_at.desc()).limit(max(1, min(limit, 500)))
    if status:
        query = query.where(Run.status == status)
    if scenario_code:
        query = query.where(Run.scenario_code == scenario_code)
    if business_date:
        query = query.where(Run.business_date == business_date)
    rows = (await db.execute(query)).scalars().all()
    return [
        RunListItem(
            run_id=run.id,
            scenario_code=run.scenario_code,
            scenario_title=run.scenario_title,
            business_date=run.business_date,
            status=run.status,
            created_at=run.created_at,
            finished_at=run.finished_at,
            summary=run.summary or {},
        )
        for run in rows
    ]


async def delete_run(db: AsyncSession, run_id: str) -> bool:
    run = await db.get(Run, run_id)
    if run is None:
        return False
    await db.delete(run)
    await db.commit()
    return True
