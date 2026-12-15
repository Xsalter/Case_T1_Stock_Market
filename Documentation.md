# Risk Data Validation — техническая документация

Сервис проверки входных Excel-выгрузок перед расчётом рыночного риска (RR) и кредитного риска (KRS).

Приложение **только проверяет данные**. Расчёты риска оно не выполняет.

Документ описывает проект целиком: бэкенд (FastAPI), фронтенд (React) и данные. Бэкенд-документация из папки `Backend/docs/` остаётся в силе, здесь она дополнена и сведена в одно место.

---

## Содержание

1. [Обзор](#1-обзор)
2. [Структура репозитория](#2-структура-репозитория)
3. [Архитектура](#3-архитектура)
4. [Бэкенд](#4-бэкенд)
5. [Фронтенд](#5-фронтенд)
6. [Сквозной сценарий проверки](#6-сквозной-сценарий-проверки)
7. [Входные данные](#7-входные-данные)
8. [Запуск проекта целиком](#8-запуск-проекта-целиком)
9. [Дальнейшее развитие](#9-дальнейшее-развитие)

---

## 1. Обзор

Система решает одну задачу: перед запуском расчёта риска убедиться, что входные выгрузки корректны, полны и свежи.

Пользователь выбирает сценарий проверки и бизнес-дату. Бэкенд находит нужные Excel-файлы, читает срез данных на эту дату и выполняет набор проверок: наличие столбцов, ключи, дубликаты, типы значений, диапазоны, даты, сравнение количества строк с предыдущим срезом. Результат сохраняется в базе и доступен через веб-интерфейс, REST API и отчёты (текстовый и CSV).

Ключевые возможности:

- 15 таблиц входных данных, из них 7 относятся к RR и 8 к KRS;
- 2 приоритета таблиц: P0 (блокирующие) и P1 (справочники, не блокируют процесс);
- 8 готовых сценариев проверки и сценарий с выбором произвольного набора таблиц;
- проверка за t-2 (наличие данных за два дня до бизнес-даты);
- история запусков с фильтрами, детализация по таблицам, выгрузка отчётов;
- каталог таблиц с описанием столбцов и правил.

---

## 2. Структура репозитория

```
Case_T1_Stock_Market-main/
├── README.md                  краткое описание проекта
├── Backend/                   сервис проверки (FastAPI)
│   ├── requirements.txt
│   ├── .env.example
│   ├── check_db.py            утилита: таблицы БД и последние запуски
│   ├── docs/                  документация бэкенда (00–05)
│   └── app/
│       ├── main.py            точка входа, CORS, lifespan
│       ├── config.py          настройки из .env
│       ├── database.py        async SQLAlchemy engine и сессии
│       ├── api/               роутеры: health, scenarios, tables, runs, reports
│       ├── models/            модель Run (таблица validation_runs)
│       ├── schemas/           pydantic-схемы ответов и запросов
│       ├── services/          каталог, загрузка Excel, движок проверок, запуски, отчёты
│       ├── validations/       правила: один модуль на таблицу + base, registry
│       ├── utils/parsing.py   разбор дат, чисел, флагов, ISIN, валют
│       └── dependencies/      задел под авторизацию (пока пусто)
├── Frontend/                  веб-интерфейс (React + TypeScript + Vite)
│   ├── package.json
│   ├── .env.example           VITE_API_URL
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx            маршрутизация
│       ├── main.tsx           провайдеры: React Query, Mantine, Router
│       ├── api/               HTTP-клиент и функции запросов
│       ├── hooks/             хуки React Query и форма запуска
│       ├── components/        Layout, карточки результатов, бейджи
│       ├── pages/             страницы приложения
│       ├── types/api.ts       TypeScript-типы ответов API
│       └── utils/             форматирование дат, длительности, цвета статусов
└── Descripted data/           входные Excel-выгрузки (по умолчанию ../Descripted data)
```

---

## 3. Архитектура

```mermaid
flowchart LR
    U[Пользователь] --> FE[Frontend<br/>React + Mantine]
    FE -- HTTP JSON --> API[FastAPI<br/>роутеры /api/*]
    API --> SVC[Сервисы<br/>run_service, catalog_service,<br/>report_service]
    SVC --> VAL[validation_service<br/>движок проверок]
    VAL --> XL[excel_loader<br/>openpyxl]
    VAL --> RULES[Правила<br/>app/validations/*]
    XL --> DATA[(Descripted data<br/>*.xlsx)]
    SVC --> DB[(SQLite<br/>validation.db)]
```

Слои бэкенда:

| Слой | Назначение | Модули |
|---|---|---|
| API | HTTP-маршруты, коды ответов, валидация входа | `app/api/` |
| Схемы | Формат запросов и ответов | `app/schemas/` |
| Сервисы | Оркестрация: каталог, запуски, отчёты | `app/services/catalog_service.py`, `run_service.py`, `report_service.py` |
| Движок | Проверка одной таблицы и одного столбца | `app/services/validation_service.py`, `checks.py`, `excel_loader.py` |
| Правила | Описание таблиц и проверок декларативно | `app/validations/` |
| Хранилище | Сохранение запусков | `app/models/run.py`, `app/database.py` |

Фронтенд обращается только к REST API. Прямого доступа к файлам или базе у него нет.

---

## 4. Бэкенд

### 4.1 Стек

- Python 3.13
- FastAPI 0.115, Uvicorn 0.34
- SQLAlchemy 2.0 (async), aiosqlite (сейчас SQLite)
- Pydantic 2.12, pydantic-settings 2.1
- openpyxl 3.1 (чтение Excel)
- httpx (в зависимостях, для проверок через HTTP)

Полный список версий — в `Backend/requirements.txt`.

### 4.2 Установка и запуск

Команды для Windows (PowerShell):

```powershell
cd Backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Адреса после запуска:

| Что | Адрес |
|---|---|
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Проверка живости | http://127.0.0.1:8000/health |

При старте приложение само создаёт файл `validation.db` и таблицу `validation_runs` (через `Base.metadata.create_all`).

Просмотр базы:

```powershell
.\.venv\Scripts\python.exe check_db.py
```

**Важно:** путь `DATA_DIR` по умолчанию относительный (`../Descripted data`) и разрешается относительно текущей директории запуска. Uvicorn нужно запускать из папки `Backend`.

### 4.3 Конфигурация (`.env`)

Настройки читаются через `pydantic-settings` из файла `Backend/.env`. Шаблон — `.env.example`.

| Переменная | Значение по умолчанию | Назначение |
|---|---|---|
| `APP_TITLE` | `Risk Data Validation API` | заголовок в Swagger |
| `APP_VERSION` | `1.0.0` | версия, отдаётся в `/` и `/health` |
| `DEBUG` | `false` | при `true` SQLAlchemy выводит SQL-запросы (`echo`) |
| `DATA_DIR` | `../Descripted data` | папка с Excel-выгрузками |
| `DATABASE_URL` | `sqlite+aiosqlite:///./validation.db` | адрес базы данных |
| `CORS_ORIGINS` | `http://localhost:3000,http://localhost:5173` | разрешённые источники через запятую |
| `ROW_COUNT_WARNING_PCT` | `20` | **сейчас не используется** |
| `ROW_COUNT_ERROR_PCT` | `50` | **сейчас не используется** |

Пороги отклонения количества строк на практике задаются в правилах каждой таблицы (по умолчанию те же 20% и 50%).

### 4.4 База данных

Единственная таблица — `validation_runs`. Одна строка соответствует одному запуску проверки.

| Столбец | Тип | Описание |
|---|---|---|
| `id` | String(36), PK | UUID запуска |
| `scenario_code` | String(64), индекс | код сценария |
| `scenario_title` | String(255) | название сценария |
| `business_date` | Date, индекс | бизнес-дата проверки |
| `status` | String(16), индекс | `RUNNING`, `SUCCESS`, `WARNING`, `ERROR` |
| `tables` | JSON | список имён проверенных таблиц |
| `summary` | JSON | сводка: счётчики таблиц, проверок, ошибок, предупреждений, длительность |
| `results` | JSON | подробные результаты по каждой таблице |
| `created_at` | DateTime (UTC) | момент создания |
| `finished_at` | DateTime (UTC), nullable | момент завершения |

Результаты хранятся JSON-документами, отдельных таблиц для проверок и столбцов нет.

Переход на PostgreSQL описан в разделе 9. Модель и сервисы при этом не меняются.

### 4.5 Структура приложения

**`app/main.py`** — создаёт `FastAPI`, подключает CORS и роутеры. В `lifespan` создаёт таблицы базы при старте и закрывает движок при остановке.

**`app/config.py`** — класс `Settings` и объект `settings`. Свойства `cors_origins` и `data_dir_path` приводят строковые значения к списку и абсолютному пути.

**`app/database.py`** — async-движок SQLAlchemy с `NullPool` (чтобы не было блокировок файла SQLite), фабрика сессий `AsyncSessionLocal` и зависимость `get_db`, которая отдаёт сессию на один HTTP-запрос.

**`app/services/catalog_service.py`** — описание 8 сценариев (список `SCENARIOS`) и функция `resolve_tables`, которая по коду сценария и списку таблиц возвращает итоговый набор таблиц.

**`app/services/run_service.py`** — создание запуска: сохраняет запись `RUNNING`, параллельно проверяет таблицы через `asyncio.to_thread`, считает сводку и итоговый статус, сохраняет результаты. Также отвечает за чтение, список и удаление запусков.

**`app/services/validation_service.py`** — функция `validate_table` проверяет одну таблицу целиком. Это главный модуль движка.

**`app/services/checks.py`** — проверки столбцов (`validate_column`, `evaluate_check`) и вспомогательные функции формирования результатов.

**`app/services/excel_loader.py`** — поиск файлов по маске, чтение листа в память, выбор среза по бизнес-дате, подсчёт строк за произвольную дату, список доступных дат.

**`app/services/report_service.py`** — текстовый отчёт (`build_text_report`) и CSV-отчёт (`build_csv_report`).

**`app/utils/parsing.py`** — функции `parse_date`, `parse_number`, `parse_datetime`, `parse_flag`, `parse_isin`, `parse_currency`, `coerce` и вспомогательные `is_blank`, `to_text`.

**`app/validations/`** — правила. Каждый модуль описывает одну таблицу объектом `TABLE = TableDefinition(...)`. Модули `base.py` содержат классы `TableDefinition`, `ColumnRule`, `Check` и функции `col` и `chk`. `registry.py` собирает все таблицы в порядке, важном для API и отчётов.

**`app/dependencies/`** — пустой задел под авторизацию.

### 4.6 API

Все маршруты, кроме служебных, находятся под префиксом `/api`. Документация генерируется автоматически и доступна в Swagger.

| Метод | Путь | Назначение | Код успеха |
|---|---|---|---|
| GET | `/` | сервис запущен, версия | 200 |
| GET | `/health` | состояние сервиса и базы, количество таблиц и сценариев | 200 |
| GET | `/api/scenarios` | список сценариев | 200 |
| GET | `/api/scenarios/{code}` | один сценарий | 200, 404 |
| GET | `/api/tables` | все таблицы с описанием и правилами | 200 |
| GET | `/api/tables/{name}` | одна таблица, её столбцы и проверки | 200, 404 |
| GET | `/api/tables/{name}/dates?limit=30` | даты, найденные в последнем файле таблицы | 200, 404 |
| POST | `/api/runs` | запустить проверку (выполняется синхронно) | 201, 400, 422 |
| GET | `/api/runs?limit=&status=&scenario_code=&business_date=` | история запусков | 200 |
| GET | `/api/runs/{run_id}` | один запуск с результатами | 200, 404 |
| DELETE | `/api/runs/{run_id}` | удалить запуск | 204, 404 |
| GET | `/api/runs/{run_id}/report` | текстовый отчёт | 200, 404 |
| GET | `/api/runs/{run_id}/report.csv` | CSV-отчёт для Excel (с BOM) | 200, 404 |

Коды ошибок:

- `400` — неверный сценарий, неизвестные таблицы, `tables` передан не для `custom` или не передан для `custom`;
- `422` — `business_date` в будущем, либо нарушена схема запроса;
- `404` — ресурс не найден;
- ошибки чтения файлов не приводят к HTTP-ошибке: они попадают в результат запуска.

**Примеры запросов**

Запуск стандартного сценария:

```json
{
  "scenario_code": "rr_check",
  "business_date": "2024-07-01"
}
```

Запуск выбранных таблиц:

```json
{
  "scenario_code": "custom",
  "business_date": "2024-07-01",
  "tables": ["calypso_vtb_securities_positions", "cbonds_emissions"]
}
```

Фрагмент ответа `POST /api/runs`:

```json
{
  "run_id": "3f2c…",
  "scenario_code": "rr_check",
  "scenario_title": "Проверка только RR",
  "business_date": "2024-07-01",
  "status": "ERROR",
  "tables": ["calypso_vtb_securities_positions", "…"],
  "summary": {
    "tables_total": 7,
    "tables_ok": 4,
    "tables_warning": 1,
    "tables_error": 2,
    "p0_errors": 2,
    "p1_errors": 0,
    "checks_total": 207,
    "checks_failed": 18,
    "errors": 9,
    "warnings": 9,
    "rows_total": 12345,
    "duration_ms": 1830
  },
  "results": []
}
```

Значения в примере условные. Поле `results` содержит по одному объекту на таблицу (см. раздел 4.9).

**Важно про `POST /api/runs`:** проверка выполняется внутри самого запроса. Запрос возвращает ответ только после завершения всех проверок. Статус `RUNNING` в базе виден лишь на время выполнения. Фоновых задач и очереди нет.

### 4.7 Сценарии проверки

| Код | Название | Процесс | Таблиц | Требует t-2 | Описание |
|---|---|---|---|---|---|
| `full_check` | Полная проверка RR + KRS | RR+KRS | 15 | нет | все таблицы |
| `rr_check` | Проверка только RR | RR | 7 | нет | таблицы рыночного риска |
| `krs_check` | Проверка только KRS | KRS | 8 | нет | таблицы кредитного риска |
| `p0_only` | Только обязательные таблицы P0 | RR+KRS | 13 | нет | P1-справочники пропускаются |
| `rr_p0` | Обязательные таблицы RR | RR | 6 | нет | P0 рыночного риска |
| `krs_p0` | Обязательные таблицы KRS | KRS | 7 | нет | P0 кредитного риска |
| `t2_check` | Проверка данных за t-2 | RR+KRS | 13 | да | P0-таблицы с проверкой наличия данных за t-2 |
| `custom` | Проверка выбранных таблиц | CUSTOM | любое | нет | список передаётся в запросе; дубликаты удаляются, порядок сохраняется |

Поле `require_t2` в запросе перекрывает значение сценария: его можно включить для любого сценария.

### 4.8 Таблицы и правила

Все 15 таблиц описаны в модулях `app/validations/`. В таблице ниже «Бизнес-дата» — столбец, по которому выбирается срез, и режим выбора среза.

| # | Имя таблицы (`name`) | Название | Процесс | Приоритет | Маска файла | Лист | Бизнес-дата | Ключ | Столбцов |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `calypso_vtb_securities_positions` | Позиции по ценным бумагам и производным инструментам | RR | P0 | `calypso_vtb_securities_positions_*.xlsx` | — | `value_date` (exact) | `position_id`, `value_date` | 16 |
| 2 | `calypso_marketdataexportreport_vtb_allcurvesquotes` | Рыночные котировки и кривые | RR | P0 | `calypso_marketdataexportreport_vtb_allcurvesquotes2_*.xlsx` | — | `value_date` (exact) | `name`, `date`, `quotetype` | 14 |
| 3 | `cbonds_emissions` | Справочник облигаций и выпусков | RR | P0 | `cbonds_emissions_*.xlsx` | — | `operdate` (latest_le) | `id`, `operdate` | 10 |
| 4 | `cbonds_stocks` | Справочник акций | RR | P1 | `cbonds_stocks_*.xlsx` | — | `operdate` (latest_le) | `id`, `operdate` | 10 |
| 5 | `prod_repl_clps.mrm_qrm_pao_check_livetrades` | Живые сделки и NPV | RR | P0 | `calypso_mrm_qrm_pao_check_livetrades_*.xlsx` | — | `value_date` (exact) | `trade_id`, `value_date`, `oper_date` | 11 |
| 6 | `prod_repl_clps.pao_mortgage_amortization` | Амортизация ипотечных инструментов | RR | P0 | `calypso_pao_mortage_amortization_*.xlsx` | — | `value_date` (exact) | `calypso_id`, `amortization_date`, `position_date` | 10 |
| 7 | `v_0409634_v1` | Витрина результата рыночного риска по валютам | RR | P0 | `f0409634_*.xlsx` | `dsv` | `pos_date` (exact) | `pos_date`, `cur_name`, `cur_code` | 17 |
| 8 | `ads_tis_securities_portfolio_securities_prf` | Портфель ценных бумаг | KRS | P0 | `ads_tis_securities_portfolio_securities_prf*.xlsx` | — | `report_date` (exact) | `isin`, `account`, `report_date` | 15 |
| 9 | `ads_tis_deriv_secur_positions_deriv_sp` | Позиции по производным финансовым инструментам | KRS | P0 | `ads_tis_deriv_secur_positions_deriv_sp*.xlsx` | — | `rep_date` (exact) | `deal_id_kondor`, `ticket`, `rec_num` | 19 |
| 10 | `cbonds_emitent_ratings` | История рейтингов эмитентов | KRS | P0 | `cbonds_emitent_ratings_*.xlsx` | — | `operdate` (latest_le) | `id`, `operdate` | 9 |
| 11 | `cbonds_emission_ratings` | История рейтингов выпусков | KRS | P0 | `cbonds_emission_ratings_*.xlsx` | — | `operdate` (latest_le) | `id`, `operdate` | 8 |
| 12 | `cbonds_tradings` | Рыночные данные по облигациям (торговые наблюдения) | KRS | P0 | `cbonds_tradings_*.xlsx` (кроме `cbonds_tradings_stocks*`) | — | `operdate` (latest_le) | `id` | 29 |
| 13 | `cbonds_stocks_trading_grounds` | Справочник торговых площадок CBONDS | KRS | P1 | `cbonds_trading_grounds_*.xlsx` | — | `operdate` (latest_le) | `id`, `operdate` | 17 |
| 14 | `ukvoodm_fxir_trades_std` | Сделки FX/IR и параметры кредитного риска | KRS | P0 | `ukvoodm_fxir_trades_std.xlsx` | — | `reportdate` (exact) | `id`, `reportdate` | 28 |
| 15 | `ukvoodm_fxir_trades_cf` | Денежные потоки по сделкам FX/IR | KRS | P0 | `ukvoodm_fxir_trades_cf.xlsx` | — | `reportdate` (exact) | `id`, `reportdate` | 15 |

Порядок таблиц в API и отчётах соответствует нумерации выше.

**Режимы выбора среза (`business_date_mode`):**

- `exact` — ожидается срез ровно на бизнес-дату. Если его нет, берётся ближайший более ранний срез, и проверка `business_date_match` получает статус ошибки для P0 или предупреждения для P1.
- `latest_le` — берётся последний срез, не позже бизнес-даты. Несовпадение с датой даёт предупреждение.

Для файла выбирается тот, у которого самая свежая дата изменения (`mtime`). При равенстве учитывается имя.

### 4.9 Движок проверок

Проверка одной таблицы (`validate_table`) выполняется в таком порядке:

1. **Файл.** Поиск по маске. Если файла нет, проверка `file_present` падает с ошибкой и остановка.
2. **Чтение.** Лист читается целиком. Если файл не открывается, проверка `file_readable` падает с ошибкой.
3. **Схема.** `schema_required` (ERROR) проверяет наличие обязательных столбцов. `schema_optional` (WARNING) проверяет остальные.
4. **Срез.** Выбор строк на бизнес-дату по правилам режима (раздел 4.8). Проверки `business_date_slice`, `business_date_match` и `date_freshness`. Свежим считается срез не старше t-2 (`бизнес-дата − 2 дня`).
5. **t-2.** Если требуется, проверка `exists_t2` ищет строки за дату `бизнес-дата − 2 дня` в файлах таблицы, начиная с новых.
6. **Строки.** `rows_present` проверяет, что срез не пуст. `row_count_delta` сравнивает количество строк с предыдущим срезом.
7. **Ключи.** `key_null` ищет пустые значения в ключе, `key_duplicates` ищет дубликаты. Доля дубликатов больше 1% даёт ERROR, иначе WARNING.
8. **Столбцы.** Для каждого столбца правила проверяются функцией `validate_column`.

**Проверки на уровне столбца:**

| Код | Что проверяет | Серьёзность |
|---|---|---|
| `column_missing` | столбца нет в файле | ERROR для обязательного, иначе WARNING |
| `required` | обязательный столбец не пуст | ERROR |
| `type_format` | значения соответствуют типу (`dtype`) | ERROR для обязательного, иначе WARNING |
| `required_if_empty` | заполнено хотя бы одно из двух полей | из правила |
| `unique` | значения столбца уникальны | из правила |
| `date_equals_bd`, `date_lte_bd`, `date_gte_bd` | дата равна, не больше или не меньше бизнес-даты | из правила |
| `date_lte_today` | дата не в будущем относительно текущей даты | из правила |
| `date_gte_column`, `date_lte_column` | дата не меньше (не больше) другого столбца | из правила |
| `min`, `max`, `gt`, `lt`, `equals` | число в заданных пределах или равно значению | из правила |
| `ge_column`, `le_column` | число не меньше (не больше) другого столбца | из правила |
| `regex` | строка соответствует шаблону | из правила |
| `in_set` | значение входит в список допустимых | из правила |
| `not_zero` | число не равно нулю | из правила |

Коды `in_set`, `not_zero`, `lt`, `date_lte_column` поддерживаются движком, но в текущих правилах не используются.

**Типы (`dtype`):** `string`, `number`, `integer`, `date`, `datetime`, `flag`, `isin`, `currency`.

**Статусы:**

- Серьёзность проверки: `ERROR`, `WARNING`, `INFO`. Проверка с результатом `PASS` всегда имеет серьёзность `INFO`.
- Статус таблицы: `OK`, `WARNING`, `ERROR`. Берётся худший статус из всех проверок таблицы.
- Для таблиц с приоритетом P1 статус `ERROR` понижается до `WARNING`. Такие таблицы не блокируют процесс.
- Статус запуска: есть хотя бы одна `ERROR` таблица — `ERROR`. Иначе есть `WARNING` — `WARNING`. Иначе `SUCCESS`.

**Структура результата по таблице (`TableResult`):**

```
table, display_name, process, priority, status, file,
requested_business_date, effective_business_date, previous_business_date,
rows_total, rows_target, rows_previous, row_count_delta_pct,
checks_total, checks_failed,
checks[]      проверки уровня таблицы
columns[]     результаты по столбцам, у каждого свой список checks[]
duration_ms, error
```

Каждая проверка (`CheckResult`) содержит `code`, `status` (PASS/FAIL), `severity`, `message`, `column`, `failed_rows` и `examples` — до пяти примеров строк с номером строки Excel.

Если проверка таблицы упала с исключением, `run_service` формирует результат с единственной проверкой `validation_failed`. Остальные таблицы продолжают проверяться.

### 4.10 Разбор значений (`utils/parsing.py`)

- **Пустые значения:** `None`, пустая строка, `none`, `null`, `nan`, `nat`, `n/a`, `na`, `-`, `—` (без учёта регистра).
- **Числа:** поддерживается запятая как десятичный разделитель, если точки нет; пробелы и неразрывные пробелы удаляются.
- **Даты:** принимаются объекты `date` и `datetime`, числа вида `20240701`, серийные номера Excel (от 1899-12-30), строки `YYYY-MM-DD`, `YYYYMMDD`, `DD.MM.YYYY`, `DD/MM/YYYY`, `MM/DD/YYYY`, `YYYY-MM-DD HH:MM:SS`.
- **Флаги:** `1, true, yes, y, да` — истина; `0, false, no, n, нет` — ложь.
- **ISIN:** две заглавные латинские буквы, девять буквенно-цифровых символов и контрольная цифра.
- **Валюты:** трёхбуквенный код (например, `USD`) или числовой код до четырёх цифр.

### 4.11 Отчёты

**Текстовый отчёт** (`GET .../report`, `text/plain`) состоит из заголовка, блока сводки и блоков по каждой таблице с перечнем проверок. Статусы выводятся по-русски: `УСПЕХ`, `С ПРЕДУПРЕЖДЕНИЯМИ`, `ОШИБКА`.

**CSV-отчёт** (`GET .../report.csv`) — одна строка на одну проверку. Файл записывается с BOM, чтобы Excel правильно читал кириллицу. Колонки:

`run_id, scenario_code, business_date, table, table_title, process, priority, table_status, file, effective_business_date, rows_total, rows_target, rows_previous, row_count_delta_pct, column, check_code, check_status, severity, failed_rows, message, examples`

---

## 5. Фронтенд

### 5.1 Стек

- React 19, TypeScript 6
- Vite 8 (сборка и dev-сервер)
- Mantine 9: `@mantine/core`, `@mantine/dates`, `@mantine/notifications`, `@mantine/nprogress`
- TanStack React Query 5 (запросы и кэш)
- React Router 7 (маршрутизация)
- Tabler Icons (`@tabler/icons-react`), dayjs
- ESLint 10 с плагинами для React

### 5.2 Запуск

```bash
cd Frontend
npm install
npm run dev        # dev-сервер Vite, по умолчанию http://localhost:5173
npm run build      # проверка типов (tsc -b) и сборка в dist/
npm run preview    # просмотр собранной версии
npm run lint       # ESLint
```

Адрес бэкенда задаётся переменной `VITE_API_URL` в файле `Frontend/.env` (по умолчанию `http://127.0.0.1:8000`). Адрес фронтенда должен входить в `CORS_ORIGINS` бэкенда. Порт `5173` уже есть в значении по умолчанию.

### 5.3 Структура

| Файл или папка | Назначение |
|---|---|
| `src/main.tsx` | подключает стили Mantine, `QueryClientProvider` (retry: 1, без refetch при фокусе окна), `MantineProvider` (светлая тема), `Notifications`, `BrowserRouter`, `ErrorBoundary` |
| `src/App.tsx` | маршруты приложения внутри `Layout` |
| `src/api/client.ts` | функция `request` с обработкой ошибок, `requestText`, `requestBlob`, класс `HttpError` |
| `src/api/runs.ts` | `createRun`, `listRuns`, `getRun`, `deleteRun`, `getRunReportText`, `getRunReportCsvBlob` |
| `src/api/catalog.ts` | `listScenarios`, `getScenario`, `listTables`, `getTable`, `getTableDates` |
| `src/api/health.ts` | `getRoot`, `getHealth` |
| `src/hooks/useCatalog.ts` | хуки `useScenarios` и `useTables` |
| `src/hooks/useNewRunForm.ts` | состояние формы запуска, валидация, мутация создания запуска, переход на страницу результата |
| `src/types/api.ts` | TypeScript-типы ответов API |
| `src/components/Layout.tsx` | шапка с логотипом, индикатор состояния сервиса и меню |
| `src/components/HealthBadge.tsx` | индикатор доступности бэкенда |
| `src/components/TableResultCard.tsx`, `CheckResultCard.tsx` | карточки результата таблицы и проверки |
| `src/components/StatusBadge.tsx`, `PriorityBadge.tsx` | цветные бейджи статусов и приоритетов |
| `src/utils/status.ts` | цвета для статусов запусков, таблиц и серьёзности проверок |
| `src/utils/format.ts` | форматирование дат и длительности |

### 5.4 Маршруты

| Путь | Страница | Назначение |
|---|---|---|
| `/` | — | редирект на `/new` |
| `/new` | `NewRunPage` | запуск новой проверки |
| `/runs` | `HistoryPage` | история запусков |
| `/runs/:runId` | `RunDetailsPage` | результат одного запуска |
| `/tables` | `TablesPage` | каталог таблиц |
| `*` | `NotFoundPage` | страница 404 |

Все страницы находятся внутри `Layout`, который содержит шапку и навигацию по трём разделам: «Новая проверка», «История», «Каталог таблиц».

### 5.5 Страницы

**Новая проверка (`/new`).** Форма с выбором сценария (список из `/api/scenarios`), бизнес-даты (не позже сегодня), переключателем «Требовать наличие данных за t-2» и, только для сценария `custom`, мультиселектом таблиц. Описание выбранного сценария выводится под полем выбора. Перед отправкой проверяются дата и (для `custom`) выбор хотя бы одной таблицы. После успешного запуска происходит переход на `/runs/{run_id}`.

**История (`/runs`).** Таблица запусков с датой создания, сценарием, бизнес-датой, статусом и длительностью. Есть фильтры и пагинация. Из таблицы можно открыть запуск или удалить его (с подтверждением).

**Результат (`/runs/:runId`).** Заголовок с названием сценария и статусом, блок сводки, детализация по каждой таблице в виде карточек (`TableResultCard`) с раскрывающимися проверками. Кнопки открывают текстовый отчёт в новой вкладке и скачивают CSV.

**Каталог таблиц (`/tables`).** Карточки всех таблиц с процессом, приоритетом, маской файла, колонкой бизнес-даты, режимом и ключами. Внутри каждой карточки — таблица столбцов с типом, обязательностью, описанием и списком проверок.

**Страница 404 (`*`).** Сообщение о несуществующем адресе и ссылка на главную.

Данные на страницах загружаются через React Query. Опроса статуса (polling) нет: запуск синхронный, поэтому страница результата получает готовые данные сразу.

---

## 6. Сквозной сценарий проверки

1. Пользователь на `/new` выбирает `rr_check` и бизнес-дату `2024-07-01`, нажимает «Запустить проверку».
2. Фронтенд отправляет `POST /api/runs` с `scenario_code` и `business_date`.
3. Роутер проверяет, что дата не в будущем.
4. `run_service.start_run` разрешает сценарий в список таблиц и сохраняет запись со статусом `RUNNING`.
5. Для каждой таблицы в отдельном потоке запускается `validate_table`:
   - ищется файл по маске и выбирается самый свежий;
   - лист читается в память;
   - выполняются проверки схемы, среза, строк, ключей и столбцов.
6. Результаты собираются, считается сводка, определяется статус запуска. Запись обновляется и сохраняется.
7. Ответ `201` возвращает результат, фронтенд переходит на `/runs/{run_id}`.
8. Пользователь может открыть текстовый отчёт или скачать CSV. Оба отчёта строятся из данных, сохранённых в базе.

---

## 7. Входные данные

Папка `Descripted data/` содержит Excel-выгрузки. Путь к ней задаётся `DATA_DIR`.

Имена файлов содержат дату формирования в виде `YYYYMMDDHHMM` (например, `calypso_vtb_securities_positions_202610271244.xlsx`). Программа выбирает файлы по маске, а не по дате в имени, поэтому маска должна совпадать с реальным именем файла.

**Файлы, которые участвуют в проверках:** каждый из 15 файлов-источников соответствует маске одной таблицы из раздела 4.8.

**Файлы без правил.** В текущей папке есть выгрузки, которые не попадают ни под одну маску и потому не проверяются:

- `olb_*.xlsx` (`olb_remains`, `olb_rtsposition`, `olb_rtscontract`, `olb_rtsparameters`, `olb_rtsclients`)
- `calypso_repo_trades_*.xlsx`, `calypso_trade_*.xlsx`, `calypso_live_trades.xlsx`
- `calypso_riskmeasure_*.xlsx`, `calypso_riskmeasureelement_*.xlsx`, `calypso_rmdataitems_*.xlsx`
- `rudata_ratingshistory_*.xlsx`
- `ukvoodm_pmcmdty_tr.xlsx`
- `cbonds_tradings_stocks_*.xlsx` (исключён из `cbonds_tradings` префиксом и не используется другими правилами)

Если эти файлы должны проверяться, нужно добавить для них модули в `app/validations/` и зарегистрировать их в `registry.py`.

---

## 8. Запуск проекта целиком

1. Положить `Descripted data/` рядом с папкой `Backend/` (так работает путь по умолчанию).
2. Запустить бэкенд из папки `Backend/` (раздел 4.2).
3. Проверить `http://127.0.0.1:8000/health`: должны быть `"status": "ok"` и `"database": "ok"`.
4. Запустить фронтенд из папки `Frontend/` командой `npm run dev` (раздел 5.2).
5. Открыть `http://localhost:5173`.

---

## 9. Дальнейшее развитие

По состоянию на текущую версию в документации бэкенда перечислены следующие шаги. Они не реализованы:

- **Переход на PostgreSQL.** Нужно добавить драйвер `asyncpg`, поменять `DATABASE_URL` на `postgresql+asyncpg://...`, подключить Alembic. Модель `Run` и сервисы при этом не меняются.
- **Docker.** `Dockerfile` и `docker-compose.yml` (приложение и PostgreSQL).
- **Авторизация.** Задел — пакет `app/dependencies/`.
- **Планировщик.** Сейчас запуск возможен только через API.
- **Пакетная проверка за период.** Сейчас одна бизнес-дата на один запуск.
- **Межтабличные проверки.** Ссылочная целостность между таблицами.
- **Правила в базе.** Сейчас правила меняются только в коде.
- **XLSX-отчёт.** Сейчас доступны текстовый и CSV-отчёт.
- **Тесты.** Первый шаг — тесты движка на небольших тестовых файлах.

---

*Документ описывает состояние репозитория на момент подготовки. При изменении кода его нужно обновлять.*
