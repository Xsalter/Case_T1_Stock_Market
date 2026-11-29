# Шаг 1. Назначение, взаимодействие, структура и API-контракты

Проект: `risk_validation_backend`.
Эталон архитектуры: `docs/00_reference_analysis.md` (прошлогодний Backend).
Стек: Python 3.13, FastAPI, SQLAlchemy 2 (async), SQLite/aiosqlite
(временно; план — PostgreSQL + Docker), Pydantic 2,
pydantic-settings, openpyxl.

---

## 1. Что делает программа

Backend-сервис проверки входных Excel-выгрузок перед расчётами рыночного
риска (**RR**) и контрагентского кредитного риска (**KRS / BI_LOAD**).

Главный вопрос, на который отвечает сервис: **можно ли допустить выбранный
набор таблиц на дату `t` к следующему шагу обработки**.

### 1.1. Входит в обязанности

| № | Функция |
|---|---|
| 1 | Каталог 15 логических таблиц: имя, процесс, приоритет, правила |
| 2 | Сценарии проверки: фиксированные наборы + произвольный выбор |
| 3 | Выбор бизнес-среза на дату `t` (один срез, без суммирования версий) |
| 4 | Проверка файла, листа и обязательных столбцов |
| 5 | Проверка ключей: пустые значения и дубликаты |
| 6 | Проверка типов: дата, число, флаг, ISIN, валюта |
| 7 | Построчные бизнес-правила: `min/max/gt/lt`, сравнение столбцов, regex |
| 8 | Проверка наличия данных за `t-2` |
| 9 | Сравнение количества строк с предыдущим срезом |
| 10 | Сводный статус запуска и детализация по каждой проверке |
| 11 | История запусков в SQLite |
| 12 | Текстовый и CSV-отчёт |

### 1.2. Не входит

- Расчёты риска, KRS, NPV, дельт, лимитов и нормативов.
- Изменение исходных Excel-файлов.
- Загрузка данных в хранилища.
- Фронтенд (только REST API и Swagger UI).
- Роли и разграничение доступа в MVP.
- Планировщик (запуск — внешним вызовом API).

### 1.3. Границы MVP

- 15 таблиц: 7 RR + 8 KRS.
- Источник — Excel в `DATA_DIR` (по умолчанию `../Descripted data`).
- Один запуск = один сценарий + одна дата `t`.
- Сервис хранит только результаты проверок, не исходные данные.

---

## 2. Как пользователь взаимодействует

Пользователь — аналитик/оператор. Работает через Swagger, скрипт или
Postman. Аутентификации в MVP нет.

### 2.1. Путь пользователя

```
1. GET  /docs                          Swagger UI
2. GET  /api/scenarios                 доступные сценарии
3. GET  /api/tables                    таблицы и правила
4. GET  /api/tables/{name}/dates       доступные бизнес-даты
5. POST /api/runs                      запуск проверки
6. GET  /api/runs/{run_id}             детализация
7. GET  /api/runs/{run_id}/report      текстовый отчёт
8. GET  /api/runs/{run_id}/report.csv  CSV для Excel
9. GET  /api/runs                      история с фильтрами
```

### 2.2. Сценарии

| Код | Смысл | Таблиц | `t-2` |
|---|---|---:|---|
| `full_check` | Все RR + KRS | 15 | нет |
| `rr_check` | Только рыночный риск | 7 | нет |
| `krs_check` | Только кредитный риск | 8 | нет |
| `p0_only` | Только обязательные | 13 | нет |
| `rr_p0` | P0 для RR | 6 | нет |
| `krs_p0` | P0 для KRS | 7 | нет |
| `t2_check` | P0 + наличие `t-2` | 13 | да |
| `custom` | Список задаёт пользователь | любое | нет |

Для предопределённого сценария `tables` передавать нельзя — иначе клиент
может ошибиться в том, какой набор реально проверен.

### 2.3. Кастомный выбор таблиц

```json
{
  "scenario_code": "custom",
  "business_date": "2026-04-16",
  "tables": ["calypso_vtb_securities_positions", "cbonds_emissions"]
}
```

- имена берутся из `GET /api/tables`;
- неизвестное имя → `400`;
- дубликаты удаляются, порядок сохраняется;
- пустой список → `400`.

### 2.4. Статусы

Таблица: `OK` | `WARNING` | `ERROR`.
Запуск: `RUNNING` | `SUCCESS` | `WARNING` | `ERROR`.

- `ERROR` у P0-таблицы блокирует допуск;
- `ERROR` у P1-таблицы понижается до `WARNING`;
- каждая ошибка содержит `code`, `severity`, `message`, `failed_rows`,
  до 5 примеров строк.

### 2.5. Ошибки HTTP

| Код | Когда |
|---:|---|
| `400` | Неизвестный сценарий/таблица, лишний `tables`, пустой custom |
| `404` | Запуск или таблица не найдены |
| `422` | Невалидное тело, будущая `business_date` |
| `500` | Внутренняя ошибка |
| `503` | БД недоступна |

Формат единый: `{"detail": "..."}`.

---

## 3. Архитектура

Одно приложение, слои как в эталоне:

```
api (роутеры) → services (логика) → models / validations / excel
                        │
                        ▼
                  database.py (AsyncSession)
```

| Слой | Файлы | Ответственность |
|---|---|---|
| HTTP | `app/api/*.py` | Маршруты, коды, зависимости |
| Логика | `app/services/*.py` | Сценарии, проверки, отчёты |
| Правила | `app/validations/*.py` | Декларации таблиц и проверок |
| Данные | `app/models/run.py` | ORM-модель запуска |
| Доступ к БД | `app/database.py` | Engine, сессия, `get_db` |
| Контракты | `app/schemas/*.py` | Pydantic-модели |
| Настройки | `app/config.py` | `Settings` из `.env` |

### 3.1. Поток запуска

```
POST /api/runs
   │  RunCreate
   ▼
run_service.start_run()
   ├── catalog_service.resolve(scenario, tables) → список таблиц
   ├── создаёт запись Run(status=RUNNING)
   ├── для каждой таблицы: validation_service.validate_table()
   ├── собирает summary и итоговый статус
   └── сохраняет Run(status=..., results=...)
   │
   ▼
RunResponse
```

Проверка таблиц выполняется параллельно через `asyncio.gather`; падение
одной таблицы не прерывает запуск — она получает `ERROR` с кодом
`validation_failed`.

### 3.2. Принципы

1. HTTP-слой не содержит SQL и правил.
2. Правила — декларации в `app/validations/`, движок один.
3. Сценарии — данные в `catalog_service`, а не `if` по коду.
4. Исходные файлы только читаются.
5. Настройки — только через `Settings`.

---

## 4. Структура проекта

```
risk_validation_backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── health.py
│   │   ├── scenarios.py
│   │   ├── tables.py
│   │   ├── runs.py
│   │   └── reports.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── run.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── scenario.py
│   │   ├── table.py
│   │   ├── run.py
│   │   └── report.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── catalog_service.py
│   │   ├── excel_loader.py
│   │   ├── validation_service.py
│   │   ├── run_service.py
│   │   └── report_service.py
│   ├── validations/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── registry.py
│   │   └── <15 модулей таблиц>
│   ├── dependencies/
│   │   └── __init__.py
│   └── utils/
│       ├── __init__.py
│       └── parsing.py
├── tests/
├── docs/
├── check_db.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

### 4.1. Модель БД

Одна таблица `validation_runs`:

| Поле | Тип | Смысл |
|---|---|---|
| `id` | UUID (str) | `run_id` |
| `scenario_code` | str | Код сценария |
| `scenario_title` | str | Название для отчёта |
| `business_date` | date | Дата `t` |
| `status` | str | `RUNNING/SUCCESS/WARNING/ERROR` |
| `tables` | JSON | Список имён таблиц |
| `summary` | JSON | Сводка |
| `results` | JSON | Полная детализация |
| `created_at` | datetime | Начало |
| `finished_at` | datetime | Окончание |

JSON-поля — документ результата; отдельные таблицы под проверки не нужны,
потому что результат всегда читается целиком.

---

## 5. Основные API-контракты

Базовый URL: `http://127.0.0.1:8000`.
JSON, UTF-8, даты `YYYY-MM-DD`. Авторизация не требуется.

### 5.1. `GET /api/scenarios`

Список сценариев.

**200:**
```json
[
  {
    "code": "full_check",
    "title": "Полная проверка RR + KRS",
    "description": "Проверяются все 15 логических таблиц",
    "process": "RR+KRS",
    "requires_t2": false,
    "allow_custom_tables": false,
    "tables": ["calypso_vtb_securities_positions", "…"]
  }
]
```

### 5.2. `GET /api/tables/{name}`

Описание таблицы и правил.

**200:**
```json
{
  "name": "cbonds_emissions",
  "title": "Справочник облигаций и выпусков",
  "process": "RR",
  "priority": "P0",
  "file_glob": "cbonds_emissions_*.xlsx",
  "sheet": null,
  "business_date_column": "operdate",
  "business_date_mode": "latest_le",
  "key_columns": ["id", "operdate"],
  "row_count_warning_pct": 20.0,
  "row_count_error_pct": 50.0,
  "columns_total": 10,
  "columns_required": 3,
  "columns": [
    {
      "name": "operdate",
      "dtype": "date",
      "required": true,
      "description": "Дата среза CBONDS",
      "checks": [{"code": "date_lte_bd", "severity": "ERROR", "params": {}}]
    }
  ]
}
```

**404** — неизвестная таблица.

### 5.3. `POST /api/runs`

Запуск проверки.

**Тело:**
| Поле | Тип | Обяз. | Описание |
|---|---|---|---|
| `scenario_code` | string | да | Код сценария |
| `business_date` | date | да | Дата `t`, не в будущем |
| `tables` | string[] | только custom | Логические имена |
| `require_t2` | bool | нет | Переопределить `t-2` |

```json
{"scenario_code": "rr_check", "business_date": "2024-07-01"}
```

**201:**
```json
{
  "run_id": "6f1c2f0e-9d43-4b1a-9f0e-2b7c1f5a8d11",
  "scenario_code": "rr_check",
  "scenario_title": "Проверка только RR",
  "business_date": "2024-07-01",
  "status": "ERROR",
  "created_at": "2026-11-19T10:00:00Z",
  "finished_at": "2026-11-19T10:00:05Z",
  "tables": ["…"],
  "summary": {
    "tables_total": 7,
    "tables_ok": 0,
    "tables_warning": 2,
    "tables_error": 5,
    "checks_total": 207,
    "checks_failed": 18,
    "errors": 8,
    "warnings": 10,
    "duration_ms": 4761
  },
  "results": [
    {
      "table": "calypso_vtb_securities_positions",
      "display_name": "Позиции по ценным бумагам",
      "process": "RR",
      "priority": "P0",
      "status": "ERROR",
      "file": "…xlsx",
      "requested_business_date": "2024-07-01",
      "effective_business_date": "2024-07-01",
      "rows_total": 1948,
      "rows_target": 1948,
      "rows_previous": 0,
      "checks_total": 40,
      "checks_failed": 3,
      "checks": [],
      "columns": []
    }
  ]
}
```

**Ошибки:** `400`, `422`, `503`.

### 5.4. `GET /api/runs/{run_id}`

**200** — тот же объект, что в 5.3.
**404** — запуск не найден.

### 5.5. `GET /api/runs/{run_id}/report.csv`

**200** — `text/csv; charset=utf-8`, BOM, `;`, CRLF, вложение
`run_<id>.csv`. Одна строка = одна проверка:

```
run_id;scenario_code;business_date;table;table_title;process;priority;
table_status;file;effective_business_date;rows_total;rows_target;
rows_previous;row_count_delta_pct;column;check_code;check_status;
severity;failed_rows;message;examples
```

**404** — запуск не найден.
Текстовый вариант: `GET /api/runs/{run_id}/report`.

### 5.6. Дополнительно

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/` | Проверка, что приложение запущено |
| `GET` | `/health` | Состояние приложения и БД |
| `GET` | `/api/tables` | Все таблицы |
| `GET` | `/api/tables/{name}/dates` | Последние бизнес-даты |
| `GET` | `/api/runs` | История (limit, status, scenario, date) |
| `DELETE` | `/api/runs/{run_id}` | Удалить запуск |

---

## 6. Конвенции кода (из эталона)

- Пакет `app/`, импорты абсолютные: `from app.services import ...`.
- `async def` для всех эндпоинтов и сервисов, работающих с БД.
- `APIRouter(prefix=..., tags=["Русское название"])`.
- Схемы: `<Entity>Create`, `<Entity>Update`, `<Entity>Response`.
- Ответы — `response_model`, коды — `status.HTTP_*`.
- Ошибки — `HTTPException(status_code=..., detail="...")`.
- Настройки — `settings = Settings()`.
- Версии зависимостей пиннятся в `requirements.txt`.
- Комментарии и docstring — по-русски, кратко.

---

## 7. Критерии готовности шага 1

- [x] Разобран эталон и выбраны соглашения.
- [x] Описаны назначение и границы.
- [x] Описан путь пользователя и сценарии.
- [x] Зафиксирована структура и модель БД.
- [x] Зафиксированы 5 основных контрактов.

## 8. Следующие шаги

1. Шаг 2 — каркас: `config.py`, `database.py`, `main.py`, `.env.example`.
2. Шаг 3 — модели и схемы (`models/run.py`, `schemas/*`).
3. Шаг 4 — декларации правил (`validations/base.py`, `registry.py`).
4. Шаг 5 — 15 модулей таблиц.
5. Шаг 6 — `excel_loader.py`: файлы, чтение, срез, парсинг.
6. Шаг 7 — `validation_service.py`: движок.
7. Шаг 8 — `catalog_service.py` и сценарии.
8. Шаг 9 — `run_service.py`, API запусков.
9. Шаг 10 — `report_service.py`, API отчётов.
10. Шаг 11 — тесты, `check_db.py`, README.
