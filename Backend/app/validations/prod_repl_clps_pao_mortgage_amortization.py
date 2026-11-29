from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="prod_repl_clps.pao_mortgage_amortization",
    title="Амортизация ипотечных инструментов",
    process="RR",
    priority="P0",
    # в имени файла опечатка mortage, так приходит выгрузка
    file_glob="calypso_pao_mortage_amortization_*.xlsx",
    business_date_column="value_date",
    business_date_mode="exact",
    key_columns=("calypso_id", "amortization_date", "position_date"),
    columns=(
        col("value_date", "date", True, (chk("date_equals_bd"),)),
        col("calypso_id", "string", True),
        col("position_date", "date", True, (chk("date_lte_bd"),)),
        col("amortization_date", "date", True, (chk("date_gte_column", other="position_date"),)),
        col("amortization_contractual", "number", True, (chk("min", "WARNING", value=0),)),
        col("amortization_modelled", "number", True, (chk("min", "WARNING", value=0),)),
        col("oper_date", "date", False, (chk("date_lte_bd"),)),
        col("processed_ts", "datetime", False, (chk("date_lte_today"),)),
        col("batch_ref", "string", False),
        col("rep_part_num", "string", False),
    ),
)
