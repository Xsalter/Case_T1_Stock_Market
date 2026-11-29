from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="prod_repl_clps.mrm_qrm_pao_check_livetrades",
    title="Живые сделки и NPV",
    process="RR",
    priority="P0",
    file_glob="calypso_mrm_qrm_pao_check_livetrades_*.xlsx",
    business_date_column="value_date",
    business_date_mode="exact",
    key_columns=("trade_id", "value_date", "oper_date"),
    columns=(
        col("trade_id", "string", True),
        col("value_date", "date", True, (chk("date_equals_bd"),)),
        col("oper_date", "date", True, (chk("date_lte_bd"),)),
        col("product_id", "string", True),
        col("product_type", "string", True),
        col("npv", "number", True),
        col("npv_base", "number", True),
        col("trade_date", "date", False, (chk("date_lte_bd"),)),
        col("maturity_date", "date", False, (chk("date_gte_bd", "WARNING"),)),
        col("quantity", "number", False),
        col("counterparty_short_name", "string", False),
    ),
)
