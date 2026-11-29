// src/api/client.ts
import type { ApiError } from "../types/api";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export class HttpError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "HttpError";
    this.status = status;
    this.detail = detail;
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as Partial<ApiError>;
    return body.detail ?? `HTTP ${res.status}`;
  } catch {
    return `HTTP ${res.status}`;
  }
}

export async function request<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
      ...init,
    });
  } catch (e) {
    // сеть недоступна, CORS, сервер лежит
    throw new HttpError(0, "Сервис недоступен. Проверьте, что backend запущен.");
  }

  if (!res.ok) {
    const detail = await parseError(res);
    throw new HttpError(res.status, detail);
  }

  // 204 No Content
  if (res.status === 204) {
    return undefined as T;
  }

  // CSV / текст обрабатываем отдельно в api/runs.ts
  return (await res.json()) as T;
}

export async function requestText(path: string): Promise<string> {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) {
    throw new HttpError(res.status, await parseError(res));
  }
  return res.text();
}

export async function requestBlob(path: string): Promise<Blob> {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) {
    throw new HttpError(res.status, await parseError(res));
  }
  return res.blob();
}

export { BASE_URL };