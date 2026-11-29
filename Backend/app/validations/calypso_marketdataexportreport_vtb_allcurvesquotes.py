from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="calypso_marketdataexportreport_vtb_allcurvesquotes",
    title="Рыночные котировки и кривые",
    process="RR",
    priority="P0",
    file_glob="calypso_marketdataexportreport_vtb_allcurvesquotes2_*.xlsx",
    business_date_column="value_date",
    business_date_mode="exact",
    key_columns=("name", "date", "quotetype"),
    columns=(
        col("name", "string", True),
        col("quotetype", "string", True),
        col("date", "date", True, (chk("date_lte_today"),)),
        col("value_date", "date", True, (chk("date_equals_bd"),)),
        col("oper_date", "date", True, (chk("date_lte_today"),)),
        col("bid", "number", True, (chk("min", value=0), chk("le_column", other="ask"))),
        col("ask", "number", True, (chk("min", value=0),)),
        col("mid", "number", True, (
            chk("min", value=0),
            chk("ge_column", other="bid"),
            chk("le_column", other="ask"),
        )),
        col("close", "number", False, (chk("min", value=0),)),
        col("low", "number", False, (chk("min", value=0),)),
        col("high", "number", False, (chk("min", value=0),)),
        col("last", "number", False, (chk("min", value=0),)),
        col("isin", "isin", False),
        col("source", "string", False),
    ),
)
