from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="cbonds_stocks",
    title="Справочник акций",
    process="RR",
    priority="P1",
    file_glob="cbonds_stocks_*.xlsx",
    business_date_column="operdate",
    business_date_mode="latest_le",
    key_columns=("id", "operdate"),
    columns=(
        col("operdate", "date", True, (chk("date_lte_bd"),)),
        col("id", "string", False, (chk("required_if_empty", other="isin"),)),
        col("isin", "isin", False, (chk("required_if_empty", other="id"),)),
        col("currency", "string", True),
        col("emitent_id", "string", False),
        col("stock_name_rus", "string", False),
        col("nominal_price", "number", False, (chk("min", value=0),)),
        col("updating_date", "date", False, (chk("date_lte_bd"),)),
        col("state_reg_number", "string", False),
        col("row_hash", "string", False),
    ),
)
