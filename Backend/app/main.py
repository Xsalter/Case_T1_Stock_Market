from contextlib import asynccontextmanager

from app.api import health, reports, runs, scenarios
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401 — регистрирует модели в Base
from app.api import tables
from app.config import settings
from app.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    description=(
        "Backend-сервис проверки входных таблиц RR и KRS.\n\n"
        "Проверяет файл, лист, обязательные столбцы, ключи, типы, "
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(scenarios.router)
app.include_router(tables.router)
app.include_router(runs.router)
app.include_router(reports.router)
