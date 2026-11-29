// ---------- Общие ----------
export type Process = "RR" | "KRS" | "RR+KRS";
export type Priority = "P0" | "P1";

export type TableStatus = "OK" | "WARNING" | "ERROR";
export type RunStatus = "RUNNING" | "SUCCESS" | "WARNING" | "ERROR";
export type CheckStatus = "PASS" | "FAIL";
export type Severity = "ERROR" | "WARNING" | "INFO";

export type ColumnDtype =
  | "date"
  | "number"
  | "text"
  | "flag"
  | "isin"
  | "currency"
  | string;

// ---------- Health ----------
export interface RootResponse {
  service: string;
  status: "ok";
  version: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  database: "ok" | string;
  data_dir: string;
  tables: number;
  scenarios: number;
}

// ---------- Сценарии ----------
export interface ScenarioResponse {
  code: string;
  title: string;
  description: string;
  process: Process;
  requires_t2: boolean;
  allow_custom_tables: boolean;
  tables: string[];
}

// ---------- Таблицы ----------
export interface CheckInfo {
  code: string;
  severity: Severity;
  params: Record<string, unknown>;
}

export interface ColumnInfo {
  name: string;
  dtype: ColumnDtype;
  required: boolean;
  description: string;
  checks: CheckInfo[];
}

export interface TableInfo {
  name: string;
  title: string;
  process: Process;
  priority: Priority;
  file_glob: string;
  sheet: string | null;
  business_date_column: string;
  business_date_mode: "exact" | "latest_le";
  key_columns: string[];
  row_count_warning_pct: number;
  row_count_error_pct: number;
  columns_total: number;
  columns_required: number;
  columns: ColumnInfo[];
}

export interface AvailableDate {
  date: string; // YYYY-MM-DD
  rows: number;
  file: string;
}

// ---------- Запуски ----------
export interface RunCreate {
  scenario_code: string;
  business_date: string; // YYYY-MM-DD
  tables?: string[];     // только для custom
  require_t2?: boolean;
}

export interface CheckResult {
  code: string;
  status: CheckStatus;
  severity: Severity;
  message: string;
  column: string | null;
  failed_rows: number;
  examples: string[];    // до 5 примеров
}

export interface ColumnResult {
  name: string;
  dtype: ColumnDtype;
  required: boolean;
  status: TableStatus;
  checks: CheckResult[];
}

export interface TableResult {
  table: string;
  display_name: string;
  process: Process;
  priority: Priority;
  status: TableStatus;
  file: string | null;
  requested_business_date: string;
  effective_business_date: string | null;
  previous_business_date: string | null;
  rows_total: number;
  rows_target: number;
  rows_previous: number;
  row_count_delta_pct: number | null;
  checks_total: number;
  checks_failed: number;
  columns: ColumnResult[];
  checks: CheckResult[];
  duration_ms: number;
  error: string | null;
}

export interface RunSummary {
  tables_total: number;
  tables_ok: number;
  tables_warning: number;
  tables_error: number;
  checks_total: number;
  checks_failed: number;
  errors: number;
  warnings: number;
  duration_ms: number;
}

export interface RunResponse {
  run_id: string;
  scenario_code: string;
  scenario_title: string;
  business_date: string;
  status: RunStatus;
  created_at: string;       // ISO datetime
  finished_at: string | null;
  tables: string[];
  summary: RunSummary;
  results: TableResult[];
}

export interface RunListItem {
  run_id: string;
  scenario_code: string;
  scenario_title: string;
  business_date: string;
  status: RunStatus;
  created_at: string;
  finished_at: string | null;
  summary: RunSummary;
}

// ---------- Фильтры истории ----------
export interface RunListFilters {
  limit?: number;
  status?: RunStatus;
  scenario_code?: string;
  business_date?: string;
}

// ---------- Ошибки ----------
export interface ApiError {
  detail: string;
}