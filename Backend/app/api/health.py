from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.services import catalog_service
from app.validations.registry import TABLE_ORDER

router = APIRouter(tags=["Служебные"])


@router.get("/", summary="Сервис запущен")
async def index() -> dict:
    return {
        "service": "risk-validation",
        "status": "ok",
        "version": settings.APP_VERSION,
    }


@router.get("/health", summary="Сервис и база данных")
async def health(db: AsyncSession = Depends(get_db)) -> dict:
    try:
        await db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"

    return {
        "status": "ok" if database == "ok" else "degraded",
        "database": database,
        "data_dir": str(settings.data_dir_path),
        "tables": len(TABLE_ORDER),
        "scenarios": len(catalog_service.SCENARIOS),
    }
