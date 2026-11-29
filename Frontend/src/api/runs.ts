import { request, requestBlob, requestText } from "./client";
import type {
  RunCreate,
  RunListItem,
  RunListFilters,
  RunResponse,
} from "../types/api";

export const createRun = (payload: RunCreate) =>
  request<RunResponse>("/api/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const listRuns = (filters: RunListFilters = {}) => {
  const params = new URLSearchParams();
  if (filters.limit != null) params.set("limit", String(filters.limit));
  if (filters.status) params.set("status", filters.status);
  if (filters.scenario_code) params.set("scenario_code", filters.scenario_code);
  if (filters.business_date) params.set("business_date", filters.business_date);
  const qs = params.toString();
  return request<RunListItem[]>(`/api/runs${qs ? `?${qs}` : ""}`);
};

export const getRun = (runId: string) =>
  request<RunResponse>(`/api/runs/${encodeURIComponent(runId)}`);

export const deleteRun = (runId: string) =>
  request<void>(`/api/runs/${encodeURIComponent(runId)}`, {
    method: "DELETE",
  });

export const getRunReportText = (runId: string) =>
  requestText(`/api/runs/${encodeURIComponent(runId)}/report`);

export const getRunReportCsvBlob = (runId: string) =>
  requestBlob(`/api/runs/${encodeURIComponent(runId)}/report.csv`);