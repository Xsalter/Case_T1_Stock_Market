from pydantic import BaseModel, Field


class CheckResult(BaseModel):
    """Результат одной проверки."""

    code: str
    status: str = "FAIL"  # PASS или FAIL
    severity: str = "ERROR"  # INFO, WARNING или ERROR
    message: str
    column: str | None = None
    failed_rows: int = 0
    examples: list[str] = Field(default_factory=list)


class ColumnResult(BaseModel):
    """Результат проверки одного столбца."""

    column: str
    status: str
    checks_total: int = 0
    checks_passed: int = 0
    checks_failed: int = 0
    checks: list[CheckResult] = Field(default_factory=list)
