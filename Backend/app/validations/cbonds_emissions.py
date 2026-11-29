from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="cbonds_emissions",
    title="Справочник облигаций и выпусков",
    process="RR",
    priority="P0",
    file_glob="cbonds_emissions_*.xlsx",
    business_date_column="operdate",
    business_date_mode="latest_le",
    key_columns=("id", "operdate"),
    columns=(
        col("operdate", "date", True, (chk("date_lte_bd"),)),
        # идентификатор или isin — хотя бы одно поле должно быть заполнено
        col("id", "string", False, (chk("required_if_empty", other="isin_code"),)),
        col("isin_code", "isin", False, (chk("required_if_empty", other="id"),)),
        col("currency_name", "currency", True),
        col("nominal_price", "number", True, (chk("min", value=0),)),
        col("maturity_date", "date", False, (chk("date_lte_today", "WARNING"),)),
        col("updating_date", "date", False, (chk("date_lte_bd"),)),
        col("emitent_id", "string", False),
        col("status_name_rus", "string", False),
        col("row_hash", "string", False),
    ),
)
