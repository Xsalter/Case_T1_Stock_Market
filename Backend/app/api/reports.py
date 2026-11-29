from app.services import report_service
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services import run_service

router = APIRouter(prefix="/api/runs", tags=["Отчёты"])


@router.get(
    "/{run_id}/report",
    response_class=PlainTextResponse,
    summary="Текстовый отчёт",
)
async def text_report(run_id: str, db: AsyncSession = Depends(get_db)) -> PlainTextResponse:
    run = await run_service.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Запуск не найден: {run_id}")
    return PlainTextResponse(
        report_service.build_text_report(run),
        media_type="text/plain; charset=utf-8",
    )


@router.get("/{run_id}/report.csv", summary="CSV-отчёт")
async def csv_report(run_id: str, db: AsyncSession = Depends(get_db)) -> Response:
    run = await run_service.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Запуск не найден: {run_id}")
    content = "\ufeff" + report_service.build_csv_report(run)
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="run_{run_id}.csv"'},
    )
