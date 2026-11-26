from pydantic import BaseModel, Field


class ScenarioResponse(BaseModel):

    code: str
    title: str
    description: str
    process: str
    requires_t2: bool = False
    allow_custom_tables: bool = False
    tables: list[str] = Field(default_factory=list)
