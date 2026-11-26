# Шаг 2. Целевая структура проекта

Единое FastAPI-приложение по образцу `docs/00_reference_analysis.md`.
Стек: Python 3.13, FastAPI, SQLAlchemy 2 (async), SQLite/aiosqlite
(временно, для локальной разработки; план — PostgreSQL + Docker),
Pydantic 2, pydantic-settings, openpyxl.

---

## 1. Дерево проекта

```
risk_validation_backend/
│
├── app/                                  # весь код приложения
│   ├── __init__.py                       # пустой, пакет app
│   ├── main.py                           # FastAPI, lifespan, CORS, роутеры
│   ├── config.py                         # Settings(BaseSettings), .env
│   ├── database.py                       # engine, AsyncSessionLocal, Base, get_db
│   │
│   ├── api/                              # HTTP-слой
│   │   ├── __init__.py
│   │   ├── health.py                     # GET /, GET /health
│   │   ├── scenarios.py                  # GET /api/scenarios[/{code}]
│   │   ├── tables.py                     # GET /api/tables[/{name}], /dates
│   │   ├── runs.py                       # POST/GET/DELETE /api/runs
│   │   └── reports.py                    # GET /api/runs/{id}/report[.csv]
│   │
│   ├── models/                           # SQLAlchemy-модели
│   │   ├── __init__.py                   # реэкспорт Run
│   │   └── run.py                        # таблица validation_runs
│   │
│   ├── schemas/                          # Pydantic-контракты
│   │   ├── __init__.py                   # реэкспорт всех схем
│   │   ├── common.py                     # CheckResult, ColumnResult
│   │   ├── scenario.py                   # ScenarioResponse
│   │   ├── table.py                      # ColumnInfo, TableInfo
│   │   ├── run.py                        # RunCreate, TableResult, RunResponse
│   │   └── report.py                     # ReportMeta, CSV-колонки
│   │
│   ├── services/                         # бизнес-логика
│   │   ├── __init__.py
│   │   ├── catalog_service.py            # таблицы + сценарии + resolve
│   │   ├── excel_loader.py               # файлы, чтение, срез, даты
│   │   ├── checks.py                     # вычисление одного кода проверки
│   │   ├── validation_service.py         # проверка таблицы целиком
│   │   ├── run_service.py                # запуск, сводка, сохранение
│   │   └── report_service.py             # текст и CSV
│   │
│   ├── validations/                      # ПРАВИЛА: 1 файл = 1 таблица
│   │   ├── __init__.py
│   │   ├── base.py                       # Check, ColumnRule, TableDefinition, col, chk
│   │   ├── registry.py                   # TABLES, TABLE_ORDER, table_info
│   │   ├── calypso_vtb_securities_positions.py
│   │   ├── calypso_marketdataexportreport_vtb_allcurvesquotes.py
│   │   ├── cbonds_emissions.py
│   │   ├── cbonds_stocks.py
│   │   ├── prod_repl_clps_mrm_qrm_pao_check_livetrades.py
│   │   ├── prod_repl_clps_pao_mortgage_amortization.py
│   │   ├── v_0409634_v1.py
│   │   ├── ads_tis_securities_portfolio_securities_prf.py
│   │   ├── ads_tis_deriv_secur_positions_deriv_sp.py
│   │   ├── cbonds_emitent_ratings.py
│   │   ├── cbonds_emission_ratings.py
│   │   ├── cbonds_tradings.py
│   │   ├── cbonds_stocks_trading_grounds.py
│   │   ├── ukvoodm_fxir_trades_std.py
│   │   └── ukvoodm_fxir_trades_cf.py
│   │
│   ├── dependencies/                     # задел под auth/pagination
│   │   └── __init__.py
│   │
│   └── utils/
│       ├── __init__.py
│       └── parsing.py                    # даты, числа, флаги, ISIN, валюты
│
├── tests/
│   ├── __init__.py
│   ├── test_parsing.py                   # парсеры значений
│   ├── test_excel_loader.py              # файлы, чтение, выбор среза
│   ├── test_validation.py                # движок на синтетических данных
│   ├── test_catalog.py                   # сценарии и состав таблиц
│   ├── test_runs_api.py                  # POST/GET/DELETE через TestClient
│   └── fixtures/
│       ├── sample_valid.xlsx             # корректная таблица
│       └── sample_invalid.xlsx           # ошибки: ключи, типы, даты
│
├── docs/
│   ├── 00_reference_analysis.md
│   ├── 01_scope_api.md
│   └── 02_target_structure.md            # этот документ
│
├── .env.example                          # пример настроек
├── .gitignore
├── requirements.txt
├── check_db.py                           # просмотр таблиц SQLite
├── README.md
└── validation.db                         # создаётся при первом старте
```

---

## 2. Файлы: назначение и содержимое

### 2.1. Корень

| Файл | Содержимое |
|---|---|
| `requirements.txt` | Пиннинг: fastapi, uvicorn[standard], sqlalchemy, aiosqlite, greenlet, pydantic, pydantic-settings, openpyxl; тесты: httpx |
| `.env.example` | `DATA_DIR`, `DATABASE_URL`, `DEBUG`, `CORS_ORIGINS` |
| `.gitignore` | `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `*.db`, `*.log` |
| `check_db.py` | `sqlite3` + список таблиц и последних запусков |
| `README.md` | запуск, API, сценарии, правила, ограничения |
| `validation.db` | SQLite, создаётся автоматически, в git не попадает |

### 2.2. Ядро

**`app/main.py`**

- создаёт `FastAPI(title=..., description=..., version=...)`;
- `lifespan`: `Base.metadata.create_all`, лог старта/остановки;
- `CORSMiddleware` со списком из настроек;
- подключает роутеры: health, scenarios, tables, runs, reports;
- ничего не знает о правилах и Excel.

**`app/config.py`**

```python
class Settings(BaseSettings):
    APP_TITLE: str = "Risk Data Validation API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    DATA_DIR: Path = Path("../Descripted data")
    DATABASE_URL: str = "sqlite+aiosqlite:///./validation.db"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    ROW_COUNT_WARNING_PCT: float = 20.0
    ROW_COUNT_ERROR_PCT: float = 50.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
```

**`app/database.py`**

- `engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG, poolclass=NullPool, connect_args={"timeout": 30})`;
- `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`;
- `Base = declarative_base()`;
- `async def get_db()` — сессия на один запрос.

### 2.3. `app/api/`

| Файл | Маршруты | Зависимости |
|---|---|---|
| `health.py` | `GET /`, `GET /health` | — |
| `scenarios.py` | `GET /api/scenarios`, `GET /api/scenarios/{code}` | catalog_service |
| `tables.py` | `GET /api/tables`, `GET /api/tables/{name}`, `GET /api/tables/{name}/dates` | catalog_service, excel_loader |
| `runs.py` | `POST /api/runs`, `GET /api/runs`, `GET /api/runs/{id}`, `DELETE /api/runs/{id}` | run_service, get_db |
| `reports.py` | `GET /api/runs/{id}/report`, `GET /api/runs/{id}/report.csv` | report_service, run_service |

Правила слоя:

- только `Depends(get_db)` и вызовы сервисов;
- `response_model` у каждого ответа;
- `status_code=201` для создания запуска;
- `404` — через `HTTPException`;
- `400` — доменные ошибки (`ValueError` от сервисов).

### 2.4. `app/models/`

**`run.py`** — одна таблица:

```python
class Run(Base):
    __tablename__ = "validation_runs"

    id: str            # UUID, PK
    scenario_code: str
    scenario_title: str
    business_date: date
    status: str        # RUNNING | SUCCESS | WARNING | ERROR
    tables: JSON       # list[str]
    summary: JSON      # dict
    results: JSON      # list[dict]
    created_at: datetime
    finished_at: datetime | None
```

`models/__init__.py` реэкспортирует `Run`.

### 2.5. `app/schemas/`

| Файл | Модели |
|---|---|
| `common.py` | `CheckResult` (`code`, `status`, `severity`, `message`, `column`, `failed_rows`, `examples`), `ColumnResult` |
| `scenario.py` | `ScenarioResponse` (`code`, `title`, `description`, `process`, `requires_t2`, `allow_custom_tables`, `tables`) |
| `table.py` | `CheckInfo`, `ColumnInfo`, `TableInfo` |
| `run.py` | `RunCreate` (вход), `TableResult`, `RunSummary`, `RunResponse`, `RunListItem` |
| `report.py` | `ReportMeta` — имя файла, media type, колонки CSV |

`schemas/__init__.py` реэкспортирует всё, как в эталоне.

### 2.6. `app/services/`

| Файл | Публичные функции | Ответственность |
|---|---|---|
| `catalog_service.py` | `list_scenarios`, `get_scenario`, `resolve_tables`, `list_tables`, `get_table`, `table_info` | каталог и сценарии; не читает Excel |
| `excel_loader.py` | `candidate_files`, `resolve_file`, `read_dataset`, `select_slice`, `count_rows_on_date`, `available_dates` | файлы, лист, срез, даты |
| `checks.py` | `evaluate_check(check, rule, rows, business_date, effective_date)` | один код проверки по строкам |
| `validation_service.py` | `validate_table(table, business_date, require_t2)` | схема, срез, ключи, столбцы, статус |
| `run_service.py` | `start_run`, `get_run`, `list_runs`, `delete_run` | оркестрация, сводка, запись в БД |
| `report_service.py` | `build_text_report`, `build_csv_report` | текст и CSV из `Run` |

`run_service` — единственный сервис, который пишет в БД.

### 2.7. `app/validations/`

**`base.py`** — декларации:

```python
@dataclass(frozen=True)
class Check:
    code: str
    severity: str = "ERROR"
    params: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class ColumnRule:
    name: str
    dtype: str
    required: bool = False
    checks: tuple[Check, ...] = ()
    description: str | None = None

@dataclass(frozen=True)
class TableDefinition:
    name: str
    title: str
    process: str
    priority: str
    file_glob: str
    business_date_column: str
    business_date_mode: str = "exact"
    key_columns: tuple[str, ...] = ()
    columns: tuple[ColumnRule, ...] = ()
    sheet: str | None = None
    file_exclude_prefixes: tuple[str, ...] = ()
    row_count_warning_pct: float = 20.0
    row_count_error_pct: float = 50.0
```

**`registry.py`** — импортирует 15 модулей, собирает `TABLES`,
`TABLE_ORDER`, `get_table`, `all_tables`, `table_info`.

**15 модулей**:

| № | Модуль | Процесс | P | Маска файла | Дата | Режим |
|---:|---|---|---|---|---|---|
| 1 | `calypso_vtb_securities_positions` | RR | P0 | `calypso_vtb_securities_positions_*.xlsx` | `value_date` | exact |
| 2 | `calypso_marketdataexportreport_vtb_allcurvesquotes` | RR | P0 | `...allcurvesquotes2_*.xlsx` | `value_date` | exact |
| 3 | `cbonds_emissions` | RR | P0 | `cbonds_emissions_*.xlsx` | `operdate` | latest_le |
| 4 | `cbonds_stocks` | RR | P1 | `cbonds_stocks_*.xlsx` | `operdate` | latest_le |
| 5 | `prod_repl_clps.mrm_qrm_pao_check_livetrades` | RR | P0 | `calypso_mrm_qrm_pao_check_livetrades_*.xlsx` | `value_date` | exact |
| 6 | `prod_repl_clps.pao_mortgage_amortization` | RR | P0 | `calypso_pao_mortage_amortization_*.xlsx` | `value_date` | exact |
| 7 | `v_0409634_v1` | RR | P0 | `f0409634_*.xlsx` (лист `dsv`) | `pos_date` | exact |
| 8 | `ads_tis_securities_portfolio_securities_prf` | KRS | P0 | `ads_tis_securities_portfolio_securities_prf*.xlsx` | `report_date` | exact |
| 9 | `ads_tis_deriv_secur_positions_deriv_sp` | KRS | P0 | `ads_tis_deriv_secur_positions_deriv_sp*.xlsx` | `rep_date` | exact |
| 10 | `cbonds_emitent_ratings` | KRS | P0 | `cbonds_emitent_ratings_*.xlsx` | `operdate` | latest_le |
| 11 | `cbonds_emission_ratings` | KRS | P0 | `cbonds_emission_ratings_*.xlsx` | `operdate` | latest_le |
| 12 | `cbonds_tradings` | KRS | P0 | `cbonds_tradings_*.xlsx` (кроме `_stocks`) | `operdate` | latest_le |
| 13 | `cbonds_stocks_trading_grounds` | KRS | P1 | `cbonds_trading_grounds_*.xlsx` | `operdate` | latest_le |
| 14 | `ukvoodm_fxir_trades_std` | KRS | P0 | `ukvoodm_fxir_trades_std.xlsx` | `reportdate` | exact |
| 15 | `ukvoodm_fxir_trades_cf` | KRS | P0 | `ukvoodm_fxir_trades_cf.xlsx` | `reportdate` | exact |

### 2.8. `app/utils/parsing.py`

`is_blank`, `to_text`, `parse_date`, `parse_number`, `parse_datetime`,
`parse_flag`, `parse_isin`, `parse_currency`, `coerce`.
Только стандартная библиотека (`datetime`, `decimal`, `re`).

### 2.9. `app/dependencies/`

Пока пустой пакет с docstring: «задел под аутентификацию и пагинацию».
Позволяет добавить `auth.py` без изменения структуры.

---

## 3. Правила зависимостей между слоями

```
api  ──────────► services ──────────► models
 │                  │  │
 │                  │  └────────────► validations
 │                  │                  │
 │                  └───────────────► utils
 │
 └──────────────► schemas ◄────────── services
```

Запрещено:

- `validations/` не импортирует `services/`, `models/`, `api/`;
- `models/` не импортирует `services/`;
- `services/` не импортирует `api/` и не принимает `Request`;
- `api/` не пишет SQL и не содержит бизнес-правил;
- между сервисами допустимы только вызовы вниз:
  `run_service → catalog_service, validation_service`;
  `validation_service → checks, excel_loader`;
  `report_service → schemas`.

---

## 4. Запуск и жизненный цикл

```
1. uvicorn app.main:app
2. import app.main
3. app.config → settings из .env
4. app.database → engine, Base
5. lifespan → create_all(validation.db)
6. include_router(...)
7. Swagger: /docs
```

Команды:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Проверка БД:

```powershell
.\.venv\Scripts\python.exe check_db.py
```

Тесты:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## 5. Переменные окружения

| Переменная | По умолчанию | Смысл |
|---|---|---|
| `APP_TITLE` | `Risk Data Validation API` | Заголовок Swagger |
| `DEBUG` | `false` | SQL-логи и подробные ошибки |
| `DATA_DIR` | `../Descripted data` | Каталог Excel |
| `DATABASE_URL` | `sqlite+aiosqlite:///./validation.db` | БД |
| `CORS_ORIGINS` | локальные адреса | Разрешённые origin |
| `ROW_COUNT_WARNING_PCT` | `20` | Порог WARNING по строкам |
| `ROW_COUNT_ERROR_PCT` | `50` | Порог ERROR по строкам |

---

## 5.1. Временное решение по базе данных

На этапе разработки и показа используется SQLite:

- файл `validation.db` создаётся автоматически при старте;
- настройка одна — `DATABASE_URL=sqlite+aiosqlite:///./validation.db`;
- `check_db.py` показывает таблицы и последние запуски;
- ограничения SQLite (один писатель, файл рядом с приложением) для MVP
  не мешают, потому что проверка идёт в рамках одного запроса.

План переезда на PostgreSQL и Docker:

1. добавить драйвер `asyncpg` в `requirements.txt`;
2. заменить `DATABASE_URL` на `postgresql+asyncpg://user:pass@host:5432/db`;
3. добавить `Dockerfile` и `docker-compose.yml` (app + postgres);
4. при необходимости включить Alembic для миграций.

Код моделей и сервисов при этом не меняется: используется SQLAlchemy,
диалект задаётся только строкой подключения.

---

## 6. Что сознательно не создаётся

| Не создаём | Причина |
|---|---|
| `app/api/auth.py`, `models/user.py`, JWT | нет пользователей и ролей в MVP |
| Alembic-миграции | одна таблица, `create_all` достаточен |
| `httpx`-клиенты между сервисами | приложение одно |
| Очереди, Celery, Redis | проверка синхронна в рамках запроса |
| Фронтенд | backend-only, Swagger |
| `data/` с копией Excel | данные остаются во внешнем `DATA_DIR` |

---

## 7. Порядок реализации

| Шаг | Что появляется | Проверка |
|---:|---|---|
| 2 | `config.py`, `database.py`, `main.py`, `.env.example`, `requirements.txt` | `GET /` и `/docs` работают |
| 3 | `models/run.py`, `schemas/*` | импорт без ошибок, таблица создаётся |
| 4 | `validations/base.py`, `registry.py` | 15 таблиц в реестре |
| 5 | 15 модулей правил | `table_info()` отдаёт столбцы |
| 6 | `utils/parsing.py`, `excel_loader.py` | парсеры и срез проходят тесты |
| 7 | `checks.py`, `validation_service.py` | синтетическая таблица даёт ожидаемый статус |
| 8 | `catalog_service.py`, `api/scenarios.py`, `api/tables.py` | справочники в Swagger |
| 9 | `run_service.py`, `api/runs.py` | `POST /api/runs` создаёт запись |
| 10 | `report_service.py`, `api/reports.py`, `check_db.py` | текст и CSV скачиваются |
| 11 | тесты, README | полный прогон зелёный |
