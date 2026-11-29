

## 1. Что представляет собой эталон

Одно FastAPI-приложение (не микросервисы), слоистая архитектура:

```
HTTP-запрос
   │
   ▼
app/api/<domain>.py        роутер: валидация входа, HTTP-коды
   │  Depends(get_db), Depends(get_current_user)
   ▼
app/services/<domain>_service.py   бизнес-логика, async-функции, SQL-запросы
   │
   ▼
app/models/<entity>.py     SQLAlchemy ORM
   │
   ▼
app/database.py            async engine + AsyncSession + Base
```

Сквозные слои:

- `app/config.py` — `Settings(BaseSettings)`, значения из `.env`.
- `app/schemas/` — Pydantic-модели (`Create`, `Update`, `Response`), реэкспорт
  через `__init__.py`.
- `app/dependencies/auth.py` — получение текущего пользователя из JWT
  (cookie или `Authorization: Bearer`).
- `app/utils/security.py` — хеширование пароля, выпуск и проверка JWT.
- `app/main.py` — создание `FastAPI`, `lifespan`, CORS, подключение роутеров.
- `tests/`, `check_db.py`, `requirements.txt`, `.env.example`.

## 2. Стек эталона

| Слой | Технология |
|---|---|
| Язык | Python 3.13 |
| Web | FastAPI 0.104, Uvicorn |
| ORM | SQLAlchemy 2.0 (async) |
| БД | SQLite через `aiosqlite` |
| Валидация | Pydantic 2, `pydantic-settings` |
| Авторизация | `python-jose` (JWT), `passlib`/`bcrypt` |
| Утилиты | `python-dotenv`, `email-validator` |

## 3. Соглашения, которые берём

1. **Один пакет `app/`** и разбиение по слоям, а не по «фичам».
2. **Роутер на домен**: `APIRouter(prefix="/...", tags=["..."])`,
   подключается в `main.py`.
3. **Бизнес-логика только в `services/`**. Роутер не пишет SQL, сервис не
   знает про `Request`/`HTTPException` (кроме доменных `None`/`False`).
4. **Pydantic-схемы на каждый домен**, отдельно `Create` / `Update` /
   `Response`, `Config.from_attributes = True` для ответов.
5. **`get_db()` как зависимость**: `AsyncSession` живёт один запрос.
6. **`lifespan`** вместо `on_event`, создание таблиц при старте.
7. **Настройки через `pydantic-settings` + `.env`**, без `os.getenv` по коду.
8. **Пиннинг версий** в `requirements.txt`, `.env.example` в репозитории.
9. **Русские комментарии и `tags`** в Swagger.
10. **`check_db.py`** — быстрый просмотр таблиц SQLite.

## 4. Что меняем под задачу валидации

| Эталон | Наш проект | Причина |
|---|---|---|
| Микросервисы отсутствуют | Тоже одно приложение | Проверка таблиц — один процесс, сетевые вызовы не нужны |
| `aiosqlite` + SQLAlchemy | Оставляем | История запусков и ORM-модель `Run` |
| JWT + пользователи | В MVP **не тащим** `users`; слой `dependencies/` оставляем | Нет ролей и личных данных; при необходимости добавим API-key |
| CRUD-сущности (транзакции, бюджеты) | `runs` — создание, чтение, удаление | Результат проверки — документ, а не набор CRUD-таблиц |
| Модели БД = домен | Модель БД только `Run`; правила — код в `validations/` | Правила должны версионироваться вместе с кодом, а не лежать в БД |
| `services/` = SQL | `catalog`, `excel_loader`, `validation`, `run`, `report` | Явное разделение: чтение Excel, правила, оркестрация, отчёт |
| Фронтенд-ориентированные эндпоинты | API проверки + Swagger | Backend-only |

## 5. Целевая структура

```
risk_validation_backend/
├── app/
│   ├── main.py                 # FastAPI, lifespan, CORS, роутеры
│   ├── config.py               # Settings: DATA_DIR, DATABASE_URL, лимиты
│   ├── database.py             # async engine, AsyncSessionLocal, Base, get_db
│   ├── api/
│   │   ├── health.py           # GET /
│   │   ├── scenarios.py        # GET /api/scenarios
│   │   ├── tables.py           # GET /api/tables, /dates
│   │   ├── runs.py             # POST/GET/DELETE /api/runs
│   │   └── reports.py          # GET /api/runs/{id}/report(.csv)
│   ├── models/
│   │   └── run.py              # SQLAlchemy: validation_runs
│   ├── schemas/
│   │   ├── common.py           # CheckResult, ColumnResult
│   │   ├── scenario.py
│   │   ├── table.py
│   │   ├── run.py
│   │   └── report.py
│   ├── services/
│   │   ├── catalog_service.py  # таблицы + сценарии
│   │   ├── excel_loader.py     # файлы, чтение, срез, парсинг
│   │   ├── validation_service.py  # движок проверок
│   │   ├── run_service.py      # создание запуска, параллельность
│   │   └── report_service.py   # текст и CSV
│   ├── validations/            # ПРАВИЛА: 1 файл = 1 таблица
│   │   ├── base.py             # TableDefinition / ColumnRule / Check
│   │   ├── registry.py
│   │   └── <15 модулей таблиц>
│   ├── dependencies/           # задел под auth/pagination
│   └── utils/
│       └── parsing.py          # даты, числа, флаги, ISIN, валюты
├── tests/
├── docs/
├── check_db.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

Правила лежат внутри `app/validations/`, потому что это часть домена
приложения, а не внешняя библиотека.

## 6. Что в эталоне стоит улучшить

1. `DATABASE_URL` дублируется в `config.py` и `database.py` — у нас будет
   один источник: `settings.DATABASE_URL`.
2. `echo=True` и отладочные `print` — у нас `echo` из настроек, по умолчанию
   `False`.
3. Секреты и `SECRET_KEY` — в `.env`, в репозитории только `.env.example`.
4. Валидация входа размазана между роутером и сервисом — у нас проверки
   входных параметров в Pydantic, бизнес-правила в сервисах.
5. `float` для денег допустим в эталоне, у нас сумм нет; для процентов
   отклонения используем `float`, это осознанно.
6. CORS со списком локальных origin — у нас настраивается через `.env`,
   по умолчанию только локальные адреса.
