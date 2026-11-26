from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="ads_tis_securities_portfolio_securities_prf",
    title="Портфель ценных бумаг",
    process="KRS",
    priority="P0",
    file_glob="ads_tis_securities_portfolio_securities_prf*.xlsx",
    business_date_column="report_date",
    business_date_mode="exact",
    key_columns=("isin", "account", "report_date"),
    columns=(
        col("report_date", "date", True, (chk("date_equals_bd"),)),
        col("isin", "isin", True),
        col("account", "string", True),
        col("volume", "number", True, (chk("min", value=0),)),
        col("amount", "number", True, (chk("min", value=0),)),
        col("currency", "currency", False),
        col("nominal_value", "number", False, (chk("min", value=0),)),
        col("maturity_date", "date", False, (chk("date_gte_bd"),)),
        col("odsdeleted_flg", "flag", True, (chk("equals", value=0),)),
        col("odsis_active_flg", "flag", True, (chk("equals", value=1),)),
        col("create_date", "date", False, (chk("date_lte_today"),)),
        col("odsprocessed_dt", "datetime", False, (chk("date_lte_today"),)),
        col("hdp_processed_dttm", "datetime", False, (chk("date_lte_today"),)),
        col("result", "number", False),
        col("issuer", "string", False),
    ),
)
