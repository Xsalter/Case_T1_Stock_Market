from app.services import catalog_service
from fastapi import APIRouter, HTTPException, Query

from app.schemas.table import TableInfo
from app.services import excel_loader
from app.validations.registry import TABLES

router = APIRouter(prefix="/api/tables", tags=["Таблицы"])


@router.get("", response_model=list[TableInfo], summary="Все таблицы")
async def tables() -> list[dict]:
    return catalog_service.list_tables()


@router.get("/{name}/dates", summary="Доступные бизнес-даты")
async def table_dates(name: str, limit: int = Query(30, ge=1, le=200)) -> list[dict]:
    table = TABLES.get(name)
    if table is None:
        raise HTTPException(status_code=404, detail=f"Неизвестная таблица: {name}")
    return excel_loader.available_dates(table, limit=limit)


@router.get("/{name}", response_model=TableInfo, summary="Одна таблица и правила")
async def table(name: str) -> dict:
    info = catalog_service.get_table_info(name)
    if info is None:
        raise HTTPException(status_code=404, detail=f"Неизвестная таблица: {name}")
    return info
