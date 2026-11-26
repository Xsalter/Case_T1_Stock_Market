# Шаг 5. Реализация MVP

Ниже — что уже написано и как это запускать. Документ описывает текущее
состояние кода, а не план.

---

## 1. Что готово

| Блок | Файлы | Состояние |
|---|---|---|
| Запуск приложения | `app/main.py` | FastAPI, lifespan, CORS, роутеры |
| Настройки | `app/config.py`, `.env.example` | `pydantic-settings`, значения из `.env` |
| База данных | `app/database.py`, `app/models/run.py` | async SQLAlchemy, таблица `validation_runs` |
| Схемы ответов | `app/schemas/*` | `CheckResult`, `TableResult`, `RunResponse` и др. |
| Правила | `app/validations/` | 15 модулей + `base.py` + `registry.py` |
| Чтение Excel | `app/services/excel_loader.py` | поиск файла, лист, срез, доступные даты |
| Разбор значений | `app/utils/parsing.py` | даты, числа, флаги, ISIN, валюты |
| Движок проверок | `app/services/checks.py`, `validation_service.py` | схема, ключи, строки, t-2, статусы |
| Каталог | `app/services/catalog_service.py` | 8 сценариев, `resolve_tables` |
| Запуски | `app/services/run_service.py` | создание, параллельная проверка, история |
| Отчёты | `app/services/report_service.py` | текст и CSV |
| API | `app/api/health.py`, `scenarios.py`, `tables.py`, `runs.py`, `reports.py` | все маршруты из документации |
| Утилита БД | `check_db.py` | таблицы и последние запуски |

Тесты пока не написаны — это следующий шаг.

---

## 2. Запуск

```powershell
cd risk_validation_backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Проверка:

- http://127.0.0.1:8000/docs — Swagger
- http://127.0.0.1:8000/health — сервис и база
- `validation.db` создаётся автоматически

Посмотреть базу:

```powershell
.\.venv\Scripts\python.exe check_db.py
```

---

## 3. Что показать на созвоне

1. `GET /health` — сервис жив, база подключена, видит 15 таблиц и 8 сценариев.
2. `GET /api/scenarios` — список сценариев.
3. `GET /api/tables/cbonds_emissions` — таблица, столбцы и проверки.
4. `GET /api/tables/cbonds_emissions/dates` — какие даты есть в файле.
5. `POST /api/runs` — запуск проверки:

```json
{
  "scenario_code": "custom",
  "business_date": "2026-03-18",
  "tables": ["cbonds_emissions"]
}
```

6. `GET /api/runs/{run_id}` — детализация: статус, сводка, проверки,
   примеры плохих строк.
7. `GET /api/runs/{run_id}/report` — текстовый отчёт.
8. `GET /api/runs/{run_id}/report.csv` — тот же отчёт для Excel.

Для `custom` дату лучше брать из `/dates`, иначе P0-таблица получит
`business_date_match = ERROR`.

Проверено на демо-данных:

| Запрос | Результат |
|---|---|
| `custom` + `calypso_marketdataexportreport_vtb_allcurvesquotes`, `2022-05-31` | `SUCCESS`, 44 проверки, 629 строк |
| `custom` + `calypso_vtb_securities_positions`, `2024-07-01` | `ERROR`: отрицательные `pricer_price_bid_vd` и `pricer_price_ask_vd` |
| `rr_check`, `2024-07-01` | `ERROR`, 7 таблиц, 207 проверок, 18 провалено |
| `t2_check`, `2024-07-01` | `ERROR`, 13 таблиц, проверка `exists_t2` |

---

## 4. Как устроена проверка

```
POST /api/runs
   │
   ▼
api/runs.py
   ├── проверка даты (не в будущем)
   ▼
run_service.start_run
   ├── catalog_service.resolve_tables   → список таблиц сценария
   ├── INSERT Run(status=RUNNING)
   ├── asyncio.to_thread(validate_table) по каждой таблице
   │        ├── excel_loader: файл, лист, срез
   │        ├── schema_required / schema_optional
   │        ├── ключи: key_null, key_duplicates
   │        ├── строки: rows_present, row_count_delta
   │        └── checks.validate_column по каждому столбцу
   ├── summary + итоговый статус
   └── UPDATE Run(status, results, finished_at)
```

Особенности:

- проверки таблиц идут параллельно, падение одной не ломает запуск;
- `openpyxl` работает синхронно, поэтому вызовы уходят в `asyncio.to_thread`;
- результаты хранятся json-документом в `validation_runs.results`;
- P1-таблица с `ERROR` получает `WARNING` и не блокирует запуск;
- статус запуска: есть `ERROR` → `ERROR`, иначе есть `WARNING` → `WARNING`,
  иначе `SUCCESS`.

---

## 5. Временное решение по базе

Сейчас используется SQLite:

- настройка `DATABASE_URL=sqlite+aiosqlite:///./validation.db`;
- пул отключён (`NullPool`), чтобы не было блокировок файла;
- файл базы в git не попадает.

Переезд на PostgreSQL и Docker (следующий этап):

1. добавить `asyncpg` в `requirements.txt`;
2. поменять `DATABASE_URL` на `postgresql+asyncpg://...`;
3. добавить `Dockerfile` и `docker-compose.yml` (app + postgres);
4. при необходимости подключить Alembic.

Модель `Run`, сервисы и API при этом не меняются.

---

## 6. Ограничения MVP

| Ограничение | Причина |
|---|---|
| Нет авторизации | внутренний сервис, ролей нет |
| Нет планировщика | запуск только через API |
| Одна дата на запуск | пакетная проверка за период — позже |
| Нет межтабличных проверок | ссылочная целостность — отдельный слой |
| Нет XLSX-отчёта | CSV достаточно |
| Правила меняются только кодом | реестр правил в БД — позже |
| Нет фоновых задач | проверка идёт в рамках HTTP-запроса |

---

## 7. Дальше

1. Тесты: `tests/test_parsing.py`, `test_validation.py`, `test_catalog.py`,
   `test_runs_api.py`.
2. Docker: `Dockerfile`, `docker-compose.yml`, переход на PostgreSQL.
3. При необходимости — Alembic и миграции.
4. При необходимости — авторизация по API-key.
