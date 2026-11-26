from __future__ import annotations

from typing import Any

from app.validations import (
    ads_tis_deriv_secur_positions_deriv_sp,
    ads_tis_securities_portfolio_securities_prf,
    calypso_marketdataexportreport_vtb_allcurvesquotes,
    calypso_vtb_securities_positions,
    cbonds_emission_ratings,
    cbonds_emissions,
    cbonds_emitent_ratings,
    cbonds_stocks,
    cbonds_stocks_trading_grounds,
    cbonds_tradings,
    prod_repl_clps_mrm_qrm_pao_check_livetrades,
    prod_repl_clps_pao_mortgage_amortization,
    ukvoodm_fxir_trades_cf,
    ukvoodm_fxir_trades_std,
    v_0409634_v1,
)
from app.validations.base import TableDefinition

# порядок важен: так таблицы показываются в api и отчётах
_MODULES = (
    # RR
    calypso_vtb_securities_positions,
    calypso_marketdataexportreport_vtb_allcurvesquotes,
    cbonds_emissions,
    cbonds_stocks,
    prod_repl_clps_mrm_qrm_pao_check_livetrades,
    prod_repl_clps_pao_mortgage_amortization,
    v_0409634_v1,
    # KRS
    ads_tis_securities_portfolio_securities_prf,
    ads_tis_deriv_secur_positions_deriv_sp,
    cbonds_emitent_ratings,
    cbonds_emission_ratings,
    cbonds_tradings,
    cbonds_stocks_trading_grounds,
    ukvoodm_fxir_trades_std,
    ukvoodm_fxir_trades_cf,
)

TABLE_ORDER: tuple[str, ...] = tuple(module.TABLE.name for module in _MODULES)
TABLES: dict[str, TableDefinition] = {module.TABLE.name: module.TABLE for module in _MODULES}


def get_table(name: str) -> TableDefinition:
    try:
        return TABLES[name]
    except KeyError as exc:
        raise KeyError(f"Неизвестная таблица: {name}") from exc


def all_tables() -> list[TableDefinition]:
    return [TABLES[name] for name in TABLE_ORDER]


def table_info(table: TableDefinition) -> dict[str, Any]:
    # api отдаёт описание таблицы этим словарём
    return {
        "name": table.name,
        "title": table.title,
        "process": table.process,
        "priority": table.priority,
        "file_glob": table.file_glob,
        "sheet": table.sheet,
        "business_date_column": table.business_date_column,
        "business_date_mode": table.business_date_mode,
        "key_columns": list(table.key_columns),
        "row_count_warning_pct": table.row_count_warning_pct,
        "row_count_error_pct": table.row_count_error_pct,
        "columns_total": len(table.columns),
        "columns_required": sum(1 for column in table.columns if column.required),
        "columns": [
            {
                "name": column.name,
                "dtype": column.dtype,
                "required": column.required,
                "description": column.description,
                "checks": [
                    {
                        "code": check.code,
                        "severity": check.severity,
                        "params": check.params,
                    }
                    for check in column.checks
                ],
            }
            for column in table.columns
        ],
    }
