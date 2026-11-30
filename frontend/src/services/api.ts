/** Same-origin `/api/v1` so Next.js can attach the session cookie (see `next.config.mjs` rewrite). */
const API_BASE = "";

const ACCESS_KEY = "qf_access_token";
const REFRESH_KEY = "qf_refresh_token";

export class ApiError extends Error {
  code: string;
  status: number;
  details?: any;

  constructor(message: string, code: string = "API_ERROR", status: number = 500, details?: any) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

function storage(): Storage | null {
  if (typeof window === "undefined") return null;
  return window.localStorage;
}

export function getAccessToken(): string | null {
  return storage()?.getItem(ACCESS_KEY) ?? null;
}

export function getRefreshToken(): string | null {
  return storage()?.getItem(REFRESH_KEY) ?? null;
}

export function setTokens(access: string, refresh: string): void {
  const s = storage();
  if (!s) return;
  s.setItem(ACCESS_KEY, access);
  s.setItem(REFRESH_KEY, refresh);
}

export function clearTokens(): void {
  const s = storage();
  if (!s) return;
  s.removeItem(ACCESS_KEY);
  s.removeItem(REFRESH_KEY);
}

async function parseError(response: Response, payload: any): Promise<ApiError> {
  const errorMsg = payload?.error?.message || payload?.detail?.message || payload?.detail || "An unexpected error occurred.";
  const errorCode = payload?.error?.code || payload?.detail?.code || `HTTP_${response.status}`;
  const message = typeof errorMsg === "string" ? errorMsg : "An unexpected error occurred.";
  return new ApiError(message, errorCode, response.status, payload?.error?.details);
}

async function refreshAccessToken(): Promise<boolean> {
  const refresh = getRefreshToken();
  if (!refresh) return false;
  const response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ refresh_token: refresh }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    clearTokens();
    return false;
  }
  const data = payload.data !== undefined ? payload.data : payload;
  if (!data?.access_token || !data?.refresh_token) {
    clearTokens();
    return false;
  }
  setTokens(data.access_token, data.refresh_token);
  return true;
}

async function request<T>(endpoint: string, options: RequestInit = {}, retried = false): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const access = getAccessToken();
  if (access && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${access}`);
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: "include",
  });

  if (response.status === 204) {
    return {} as T;
  }

  const payload = await response.json().catch(() => ({}));

  if (
    !response.ok &&
    response.status === 401 &&
    !retried &&
    (payload?.error?.code === "TOKEN_EXPIRED" || payload?.detail?.code === "TOKEN_EXPIRED")
  ) {
    const ok = await refreshAccessToken();
    if (ok) {
      return request<T>(endpoint, options, true);
    }
  }

  if (!response.ok) {
    throw await parseError(response, payload);
  }

  return payload.data !== undefined ? payload.data : payload;
}

export const api = {
  get: <T>(endpoint: string) => request<T>(endpoint, { method: "GET" }),
  post: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    }),
  patch: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    }),
  delete: <T>(endpoint: string) => request<T>(endpoint, { method: "DELETE" }),
};
