from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="cbonds_emission_ratings",
    title="История рейтингов выпусков",
    process="KRS",
    priority="P0",
    file_glob="cbonds_emission_ratings_*.xlsx",
    business_date_column="operdate",
    business_date_mode="latest_le",
    key_columns=("id", "operdate"),
    columns=(
        col("operdate", "date", True, (chk("date_lte_bd"),)),
        col("id", "string", True),
        col("emission_id", "string", True),
        col("date", "date", True, (chk("date_lte_bd"),)),
        col("scale_point_name", "string", True),
        col("emission_isin_code", "isin", False),
        col("updating_date", "date", False, (chk("date_lte_bd"),)),
        col("row_hash", "string", False),
    ),
)
