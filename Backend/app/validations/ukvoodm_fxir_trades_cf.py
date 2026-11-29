from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="ukvoodm_fxir_trades_cf",
    title="Денежные потоки по сделкам FX/IR",
    process="KRS",
    priority="P0",
    file_glob="ukvoodm_fxir_trades_cf.xlsx",
    business_date_column="reportdate",
    business_date_mode="exact",
    key_columns=("id", "reportdate"),
    columns=(
        col("id", "string", True),
        col("dealnumber", "string", True),
        col("cashflowaccount", "string", False),
        col("swapleg", "flag", False),
        col("cashflowtype", "string", False),
        col("startdate", "date", False),
        col("enddate", "date", False),
        col("paymentdate", "date", True, (chk("date_gte_column", "WARNING", other="reportdate"),)),
        col("cashflowamount", "number", True, (chk("gt", "WARNING", value=0),)),
        col("paymentcurrency", "currency", True),
        col("reportdate", "date", True, (chk("date_equals_bd"),)),
        col("odsdeleted_flg", "flag", True, (chk("equals", value=0),)),
        col("odsis_active_flg", "flag", False),
        col("odsprocessed_dt", "datetime", False, (chk("date_lte_today"),)),
        col("hdp_processed_dttm", "datetime", False, (chk("date_lte_today"),)),
    ),
)
