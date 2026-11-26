from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="cbonds_emitent_ratings",
    title="История рейтингов эмитентов",
    process="KRS",
    priority="P0",
    file_glob="cbonds_emitent_ratings_*.xlsx",
    business_date_column="operdate",
    business_date_mode="latest_le",
    key_columns=("id", "operdate"),
    columns=(
        col("operdate", "date", True, (chk("date_lte_bd"),)),
        col("id", "string", True),
        col("emitent_id", "string", True),
        col("date", "date", True, (chk("date_lte_bd"),)),
        col("scale_point_name", "string", True),
        col("agency_id", "string", False),
        col("forecast_name_rus", "string", False),
        col("updating_date", "date", False, (chk("date_lte_bd"),)),
        col("row_hash", "string", False),
    ),
)
