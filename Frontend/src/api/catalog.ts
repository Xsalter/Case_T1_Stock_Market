import { request } from "./client";
import type {
  AvailableDate,
  ScenarioResponse,
  TableInfo,
} from "../types/api";

export const listScenarios = () =>
  request<ScenarioResponse[]>("/api/scenarios");

export const getScenario = (code: string) =>
  request<ScenarioResponse>(`/api/scenarios/${encodeURIComponent(code)}`);

export const listTables = () => request<TableInfo[]>("/api/tables");

export const getTable = (name: string) =>
  request<TableInfo>(`/api/tables/${encodeURIComponent(name)}`);

export const getTableDates = (name: string, limit = 30) =>
  request<AvailableDate[]>(
    `/api/tables/${encodeURIComponent(name)}/dates?limit=${limit}`
  );