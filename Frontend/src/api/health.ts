import { request } from "./client";
import type { HealthResponse, RootResponse } from "../types/api";

export const getRoot = () => request<RootResponse>("/");
export const getHealth = () => request<HealthResponse>("/health");