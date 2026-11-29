from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import CheckResult, ColumnResult


class RunCreate(BaseModel):

    scenario_code: str = Field(..., examples=["rr_check"])
    business_date: date = Field(..., examples=["2024-07-01"])
    tables: list[str] | None = Field(
        default=None,
        description="Список таблиц, используется только для сценария custom",
    )
    require_t2: bool | None = Field(
        default=None,
        description="Проверить наличие данных за t-2",
    )


class TableResult(BaseModel):

    table: str
    display_name: str
    process: str
    priority: str
    status: str
    file: str | None = None
    requested_business_date: str | None = None
    effective_business_date: str | None = None
    previous_business_date: str | None = None
    rows_total: int = 0
    rows_target: int = 0
    rows_previous: int = 0
    row_count_delta_pct: float | None = None
    checks_total: int = 0
    checks_failed: int = 0
    columns: list[ColumnResult] = Field(default_factory=list)
    checks: list[CheckResult] = Field(default_factory=list)
    duration_ms: int = 0
    error: str | None = None


class RunSummary(BaseModel):

    scenario_code: str | None = None
    business_date: str | None = None
    tables_total: int = 0
    tables_ok: int = 0
    tables_warning: int = 0
    tables_error: int = 0
    p0_errors: int = 0
    p1_errors: int = 0
    checks_total: int = 0
    checks_failed: int = 0
    errors: int = 0
    warnings: int = 0
    rows_total: int = 0
    duration_ms: int = 0


class RunResponse(BaseModel):

    run_id: str
    scenario_code: str
    scenario_title: str
    business_date: date
    status: str
    created_at: datetime
    finished_at: datetime | None = None
    tables: list[str] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)
    results: list[TableResult] = Field(default_factory=list)


class RunListItem(BaseModel):

    run_id: str
    scenario_code: str
    scenario_title: str
    business_date: date
    status: str
    created_at: datetime
    finished_at: datetime | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
