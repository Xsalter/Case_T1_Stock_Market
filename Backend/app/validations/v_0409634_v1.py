from app.validations.base import TableDefinition, chk, col

TABLE = TableDefinition(
    name="v_0409634_v1",
    title="Витрина результата рыночного риска по валютам",
    process="RR",
    priority="P0",
    file_glob="f0409634_*.xlsx",
    sheet="dsv",
    business_date_column="pos_date",
    business_date_mode="exact",
    key_columns=("pos_date", "cur_name", "cur_code"),
    columns=(
        col("pos_date", "date", True, (chk("date_equals_bd"),)),
        col("cur_name", "string", True),
        # код валюты бывает коротким, поэтому разрешаем 2-4 символа и GROSS
        col("cur_code", "string", True, (
            chk("regex", pattern="^(?:[A-Z0-9]{2,4}|GROSS)$"),
        )),
        col("capital", "number", True, (chk("gt", value=0),)),
        col("cb_rate", "number", False, (chk("gt", value=0),)),
        col("balance_position_cur", "number", False),
        col("deriv_position_cur", "number", False),
        col("reserve_position_cur", "number", False),
        col("bal_total_limit", "number", False, (chk("min", value=0),)),
        col("ovp_total_limit", "number", False, (chk("min", value=0),)),
        col("urg_pfi_curr", "number", False, (chk("min", "WARNING", value=0),)),
        col("urg_other_curr", "number", False, (chk("min", "WARNING", value=0),)),
        col("urg_h_risk_curr", "number", False, (chk("min", "WARNING", value=0),)),
        col("urg_insgn_curr", "number", False, (chk("min", "WARNING", value=0),)),
        col("adb_id", "string", False, (chk("unique", "WARNING"),)),
        col("adb_update_timestamp", "datetime", False, (chk("date_lte_today"),)),
        col("insertdate", "date", False, (chk("date_lte_today"),)),
    ),
)
