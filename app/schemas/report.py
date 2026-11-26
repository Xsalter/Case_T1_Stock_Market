from pydantic import BaseModel


class ReportMeta(BaseModel):
    """Параметры выгрузки отчёта."""

    filename: str
    media_type: str


# колонки csv-отчёта, одна строка = одна проверка
CSV_COLUMNS = (
    "run_id",
    "scenario_code",
    "business_date",
    "table",
    "table_title",
    "process",
    "priority",
    "table_status",
    "file",
    "effective_business_date",
    "rows_total",
    "rows_target",
    "rows_previous",
    "row_count_delta_pct",
    "column",
    "check_code",
    "check_status",
    "severity",
    "failed_rows",
    "message",
    "examples",
)
