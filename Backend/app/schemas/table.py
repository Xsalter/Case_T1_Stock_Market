from pydantic import BaseModel, Field


class CheckInfo(BaseModel):

    code: str
    severity: str = "ERROR"
    params: dict = Field(default_factory=dict)


class ColumnInfo(BaseModel):

    name: str
    dtype: str
    required: bool = False
    description: str = ""
    checks: list[CheckInfo] = Field(default_factory=list)


class TableInfo(BaseModel):

    name: str
    title: str
    process: str
    priority: str
    file_glob: str
    sheet: str | None = None
    business_date_column: str
    business_date_mode: str
    key_columns: list[str] = Field(default_factory=list)
    row_count_warning_pct: float = 20.0
    row_count_error_pct: float = 50.0
    columns_total: int = 0
    columns_required: int = 0
    columns: list[ColumnInfo] = Field(default_factory=list)
