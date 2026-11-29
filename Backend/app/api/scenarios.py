from fastapi import APIRouter, HTTPException

from app.schemas.scenario import ScenarioResponse
from app.services import catalog_service

router = APIRouter(prefix="/api/scenarios", tags=["Сценарии"])


@router.get("", response_model=list[ScenarioResponse], summary="Список сценариев")
async def scenarios() -> list[dict]:
    return catalog_service.list_scenarios()


@router.get("/{code}", response_model=ScenarioResponse, summary="Один сценарий")
async def scenario(code: str) -> dict:
    try:
        return catalog_service.get_scenario(code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
