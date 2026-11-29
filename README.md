# Risk Data Validation Backend

Сервис проверки входных Excel-выгрузок перед расчётом рыночного риска (RR)
и кредитного риска (KRS). Приложение только проверяет данные, расчёты риска
не выполняет.

## Документация

- `docs/00_reference_analysis.md` — разбор эталонного Backend
- `docs/01_scope_api.md` — назначение, сценарии, архитектура, API
- `docs/02_target_structure.md` — целевая структура проекта
- `docs/03_api_contracts.txt` — API-контракты простым текстом
- `docs/04_use_cases.md` — пользовательские и ошибочные сценарии
- `docs/05_implementation.md` — что реализовано и как показывать

## Стек

- Python 3.13, FastAPI, Uvicorn
- SQLAlchemy 2 (async), SQLite + aiosqlite
- Pydantic 2, pydantic-settings
- openpyxl

## Запуск 

```powershell
cd Backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
```
cd Frontend
npm install (если не был установлен до этого)
npm run dev
```
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Проверка живости: http://127.0.0.1:8000/health

## Настройки

Все настройки читаются из `.env` (пример — `.env.example`):

| Переменная | Смысл |
|---|---|
| `DATA_DIR` | папка с Excel-выгрузками |
| `DATABASE_URL` | адрес базы данных |
| `DEBUG` | sql-логи и подробные ошибки |
| `CORS_ORIGINS` | разрешённые адреса |
| `ROW_COUNT_WARNING_PCT` | порог предупреждения по строкам |
| `ROW_COUNT_ERROR_PCT` | порог ошибки по строкам |

## API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/` | сервис запущен |
| GET | `/health` | сервис и база |
| GET | `/api/scenarios` | все сценарии |
| GET | `/api/scenarios/{code}` | один сценарий |
| GET | `/api/tables` | все таблицы |
| GET | `/api/tables/{name}` | таблица и правила |
| GET | `/api/tables/{name}/dates` | доступные даты |
| POST | `/api/runs` | запустить проверку |
| GET | `/api/runs` | история запусков |
| GET | `/api/runs/{run_id}` | один запуск |
| DELETE | `/api/runs/{run_id}` | удалить запуск |
| GET | `/api/runs/{run_id}/report` | текстовый отчёт |
| GET | `/api/runs/{run_id}/report.csv` | отчёт для Excel |

Пример запуска:

```json
{
  "scenario_code": "rr_check",
  "business_date": "2024-07-01"
}
```

Пример своего списка таблиц:

```json
{
  "scenario_code": "custom",
  "business_date": "2024-07-01",
  "tables": ["calypso_vtb_securities_positions", "cbonds_emissions"]
}
```

## Сценарии

`full_check`, `rr_check`, `krs_check`, `p0_only`, `rr_p0`, `krs_p0`,
`t2_check`, `custom`.

## Правила

Правила лежат в `app/validations/`: один модуль на таблицу. В модуле
описаны маска файла, столбец с датой, ключи и проверки столбцов.
Движок проверок — `app/services/validation_service.py` и
`app/services/checks.py`.

## Временное решение по базе

Сейчас используется SQLite (`validation.db`) — так проще запускать локально
и показывать на созвоне. При переезде на PostgreSQL:

1. поднять PostgreSQL и добавить драйвер (`asyncpg`);
2. поменять `DATABASE_URL` на `postgresql+asyncpg://...`;
3. обернуть приложение в Docker и добавить `docker-compose.yml`.

Модель `Run` и весь код сервисов при этом не меняются.

## Структура

```
app/
├── main.py            запуск приложения
├── config.py          настройки из .env
├── database.py        подключение к базе
├── api/               роутеры
├── models/            таблица validation_runs
├── schemas/           pydantic-схемы
├── services/          логика: каталог, excel, проверки, запуски, отчёты
├── validations/       правила по таблицам
├── dependencies/      задел под авторизацию
└── utils/             разбор значений
```
