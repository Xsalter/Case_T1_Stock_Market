from __future__ import annotations

import glob
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from app.config import settings
from app.utils.parsing import is_blank, parse_date
from app.validations.base import TableDefinition

Row = dict[str, Any]
#поиск файлов экселя

@dataclass
class Dataset:

    path: Path
    sheet: str
    headers: list[str]
    rows: list[Row] = field(default_factory=list)

    def has_column(self, name: str) -> bool:
        return name in self.headers


@dataclass
class Selection:

    rows: list[Row]
    effective_date: date | None
    previous_date: date | None
    previous_count: int
    dates: dict[date, int]
    issue: str | None = None


def candidate_files(
    table: TableDefinition,
    data_dir: Path | str | None = None,
) -> list[Path]:
    base = Path(data_dir) if data_dir is not None else settings.data_dir_path
    files = [Path(item) for item in glob.glob(str(base / table.file_glob))]
    files = [item for item in files if item.is_file() and not item.name.startswith("~$")]
    for prefix in table.file_exclude_prefixes:
        files = [item for item in files if not item.name.startswith(prefix)]
    return sorted(set(files), key=lambda item: (item.stat().st_mtime, item.name))


def resolve_file(
    table: TableDefinition,
    data_dir: Path | str | None = None,
    explicit_path: str | None = None,
) -> Path | None:
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_absolute():
            path = Path(data_dir) / path if data_dir else settings.data_dir_path / path
        return path if path.is_file() else None
    files = candidate_files(table, data_dir)
    return files[-1] if files else None


def read_dataset(table: TableDefinition, path: Path) -> Dataset:
    workbook = openpyxl.load_workbook(
        filename=str(path),
        read_only=True,
        data_only=True,
        keep_links=False,
    )
    try:
        if table.sheet:
            if table.sheet not in workbook.sheetnames:
                raise ValueError(
                    f"В файле {path.name} нет листа {table.sheet!r}; "
                    f"доступны: {', '.join(workbook.sheetnames)}"
                )
            worksheet = workbook[table.sheet]
        else:
            worksheet = workbook.active
            if worksheet is None:
                raise ValueError(f"В файле {path.name} нет активного листа")

        iterator = worksheet.iter_rows(values_only=True)
        try:
            header_values = next(iterator)
        except StopIteration as exc:
            raise ValueError(f"Файл {path.name} пуст") from exc

        # одинаковые заголовки делаем уникальными
        headers: list[str] = []
        seen: dict[str, int] = {}
        for index, value in enumerate(header_values):
            name = str(value).strip() if value is not None else f"__col_{index}"
            if name in seen:
                seen[name] += 1
                name = f"{name}#{seen[name]}"
            else:
                seen[name] = 1
            headers.append(name)

        rows: list[Row] = []
        for excel_row, values in enumerate(iterator, start=2):
            if all(is_blank(value) for value in values):
                continue
            row: Row = {"__row__": excel_row}
            for index, value in enumerate(values):
                if index < len(headers):
                    row[headers[index]] = value
            rows.append(row)

        return Dataset(path=path, sheet=worksheet.title, headers=headers, rows=rows)
    finally:
        workbook.close()


def business_date_counts(dataset: Dataset, column: str) -> dict[date, int]:
    counts: dict[date, int] = {}
    for row in dataset.rows:
        parsed = parse_date(row.get(column))
        if parsed is None:
            continue
        counts[parsed] = counts.get(parsed, 0) + 1
    return counts


def select_slice(
    dataset: Dataset,
    table: TableDefinition,
    business_date: date,
) -> Selection:
    column = table.business_date_column
    if not dataset.has_column(column):
        return Selection([], None, None, 0, {}, f"В файле нет столбца бизнес-даты {column!r}")

    counts = business_date_counts(dataset, column)
    if not counts:
        return Selection([], None, None, 0, {}, f"В столбце {column!r} нет распознаваемых дат")

    available = sorted(counts)
    candidates = [item for item in available if item <= business_date]
    if not candidates:
        return Selection(
            [],
            None,
            None,
            0,
            counts,
            f"Нет среза на дату {business_date.isoformat()} или ранее. "
            f"Доступные даты: {', '.join(d.isoformat() for d in available[-10:])}",
        )

    effective = candidates[-1]
    previous_candidates = [item for item in available if item < effective]
    previous_date = previous_candidates[-1] if previous_candidates else None
    previous_count = counts.get(previous_date, 0) if previous_date else 0

    selected_rows = [
        row for row in dataset.rows if parse_date(row.get(column)) == effective
    ]
    return Selection(selected_rows, effective, previous_date, previous_count, counts)


def count_rows_on_date(
    table: TableDefinition,
    target_date: date,
    data_dir: Path | str | None = None,
) -> int:
    for path in reversed(candidate_files(table, data_dir)):
        try:
            dataset = read_dataset(table, path)
        except (OSError, ValueError, InvalidFileException):
            continue
        counts = business_date_counts(dataset, table.business_date_column)
        if counts.get(target_date, 0) > 0:
            return counts[target_date]
    return 0


def available_dates(
    table: TableDefinition,
    data_dir: Path | str | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    files = candidate_files(table, data_dir)
    if not files:
        return []
    dataset = read_dataset(table, files[-1])
    counts = business_date_counts(dataset, table.business_date_column)
    ordered = sorted(counts.items(), reverse=True)[:limit]
    return [
        {"date": item_date.isoformat(), "rows": count, "file": files[-1].name}
        for item_date, count in ordered
    ]
