from sqlalchemy import JSON, Column, Date, DateTime, String
from sqlalchemy.sql import func

from app.database import Base


class Run(Base):#история запусков проверки

    __tablename__ = "validation_runs"

    id = Column(String(36), primary_key=True)
    scenario_code = Column(String(64), nullable=False, index=True)
    scenario_title = Column(String(255), nullable=False)
    business_date = Column(Date, nullable=False, index=True)
    status = Column(String(16), nullable=False, index=True)
    tables = Column(JSON, nullable=False, default=list)
    summary = Column(JSON, nullable=False, default=dict)
    results = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)
