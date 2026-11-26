from __future__ import annotations

from typing import Any

from app.validations.registry import TABLES, TABLE_ORDER, all_tables, table_info

#cценарии и таблицы
def _by_process(process: str) -> list[str]:
    return [table.name for table in all_tables() if table.process == process]


def _by_priority(priority: str, process: str | None = None) -> list[str]:
    return [
        table.name
        for table in all_tables()
        if table.priority == priority and (process is None or table.process == process)
    ]


RR_TABLES = _by_process("RR")
KRS_TABLES = _by_process("KRS")
P0_TABLES = _by_priority("P0")
P0_RR_TABLES = _by_priority("P0", "RR")
P0_KRS_TABLES = _by_priority("P0", "KRS")

# сценарии описаны данными
SCENARIOS: list[dict[str, Any]] = [
    {
        "code": "full_check",
        "title": "Полная проверка RR + KRS",
        "description": "Проверяются все 15 таблиц: 7 таблиц рыночного риска и 8 таблиц кредитного риска.",
        "process": "RR+KRS",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": list(TABLE_ORDER),
    },
    {
        "code": "rr_check",
        "title": "Проверка только RR",
        "description": "Проверяются 7 таблиц процесса рыночного риска.",
        "process": "RR",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": RR_TABLES,
    },
    {
        "code": "krs_check",
        "title": "Проверка только KRS",
        "description": "Проверяются 8 таблиц кредитного риска.",
        "process": "KRS",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": KRS_TABLES,
    },
    {
        "code": "p0_only",
        "title": "Только обязательные таблицы P0",
        "description": "Проверяются все обязательные таблицы, справочники P1 пропускаются.",
        "process": "RR+KRS",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": P0_TABLES,
    },
    {
        "code": "rr_p0",
        "title": "Обязательные таблицы RR",
        "description": "Только P0-таблицы рыночного риска.",
        "process": "RR",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": P0_RR_TABLES,
    },
    {
        "code": "krs_p0",
        "title": "Обязательные таблицы KRS",
        "description": "Только P0-таблицы кредитного риска.",
        "process": "KRS",
        "requires_t2": False,
        "allow_custom_tables": False,
        "tables": P0_KRS_TABLES,
    },
    {
        "code": "t2_check",
        "title": "Проверка данных за t-2",
        "description": "Для обязательных таблиц дополнительно проверяется наличие данных за t-2.",
        "process": "RR+KRS",
        "requires_t2": True,
        "allow_custom_tables": False,
        "tables": P0_TABLES,
    },
    {
        "code": "custom",
        "title": "Проверка выбранных таблиц",
        "description": "Пользователь сам передаёт список таблиц. Дубликаты удаляются, порядок сохраняется.",
        "process": "CUSTOM",
        "requires_t2": False,
        "allow_custom_tables": True,
        "tables": [],
    },
]

SCENARIO_BY_CODE = {scenario["code"]: scenario for scenario in SCENARIOS}


def list_scenarios() -> list[dict[str, Any]]:
    return SCENARIOS


def get_scenario(code: str) -> dict[str, Any]:
    if code not in SCENARIO_BY_CODE:
        raise ValueError(f"Неизвестный сценарий: {code}")
    return SCENARIO_BY_CODE[code]


def resolve_tables(code: str, requested_tables: list[str] | None = None) -> dict[str, Any]:
    """Определить список таблиц для сценария."""
    scenario = get_scenario(code)

    if scenario["allow_custom_tables"]:
        if not requested_tables:
            raise ValueError("Для сценария custom нужно передать список tables")
        unknown = [name for name in requested_tables if name not in TABLES]
        if unknown:
            raise ValueError(
                "Неизвестные таблицы: " + ", ".join(unknown)
                + ". Доступные: " + ", ".join(TABLE_ORDER)
            )
        tables: list[str] = []
        for name in requested_tables:
            if name not in tables:
                tables.append(name)
    else:
        if requested_tables:
            raise ValueError("Список tables допустим только для сценария custom")
        tables = list(scenario["tables"])

    return {
        "scenario_code": scenario["code"],
        "scenario_title": scenario["title"],
        "process": scenario["process"],
        "requires_t2": scenario["requires_t2"],
        "tables": tables,
    }


def list_tables() -> list[dict[str, Any]]:
    return [table_info(table) for table in all_tables()]


def get_table_info(name: str) -> dict[str, Any] | None:
    table = TABLES.get(name)
    return table_info(table) if table else None
