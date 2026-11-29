from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.run import RunCreate, RunListItem, RunResponse
from app.services import run_service

router = APIRouter(prefix="/api/runs", tags=["Запуски"])


@router.post("", response_model=RunResponse, status_code=201, summary="Запустить проверку")
async def start_run(payload: RunCreate, db: AsyncSession = Depends(get_db)) -> RunResponse:
    if payload.business_date > date.today():
        raise HTTPException(
            status_code=422,
            detail="business_date не может быть больше сегодняшней даты",
        )
    try:
        return await run_service.start_run(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[RunListItem], summary="История запусков")
async def runs(
    limit: int = Query(50, ge=1, le=500),
    status: str | None = Query(None, description="RUNNING, SUCCESS, WARNING или ERROR"),
    scenario_code: str | None = Query(None),
    business_date: date | None = Query(None),
    db: AsyncSession = Depends(get_db),
) -> list[RunListItem]:
    return await run_service.list_runs(
        db,
        limit=limit,
        status=status,
        scenario_code=scenario_code,
        business_date=business_date,
    )


@router.get("/{run_id}", response_model=RunResponse, summary="Один запуск")
async def run(run_id: str, db: AsyncSession = Depends(get_db)) -> RunResponse:
    result = await run_service.get_run(db, run_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Запуск не найден: {run_id}")
    return result


@router.delete("/{run_id}", status_code=204, summary="Удалить запуск")
async def delete_run(run_id: str, db: AsyncSession = Depends(get_db)) -> None:
    deleted = await run_service.delete_run(db, run_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Запуск не найден: {run_id}")
