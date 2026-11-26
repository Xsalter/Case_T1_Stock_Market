from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_TITLE: str = "Risk Data Validation API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # тут не забыть поменять когда на постгре переедем
    DATABASE_URL: str = "sqlite+aiosqlite:///./validation.db"
    DATA_DIR: Path = Path("../Descripted data")

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    ROW_COUNT_WARNING_PCT: float = 20.0
    ROW_COUNT_ERROR_PCT: float = 50.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        # список адресов
        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]

    @property
    def data_dir_path(self) -> Path:
        return self.DATA_DIR.expanduser().resolve()


settings = Settings()
