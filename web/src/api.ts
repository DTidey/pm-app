// Packet 007: calls to the API and sign-out (ARCHITECTURE.md 4.1 and 4.3).
//
// SES-01 item 3: only a request that comes directly from a user action carries
// `X-PM-Interaction: user`. Refetches, polling and prefetches never carry it.

import { confirmSession, doubtMark } from "./sessionGate";

export type Interaction = "user" | "background";

export type Role = "portfolio_viewer" | "contributor" | "service_administrator";

export interface Me {
  id: string;
  name: string;
  email: string | null;
  role: Role;
  csrf_token: string;
}

export const ROLE_LABELS: Record<Role, string> = {
  portfolio_viewer: "Portfolio viewer",
  contributor: "Contributor",
  service_administrator: "Service administrator",
};

export const SIGN_IN_PATH = "/auth/login";
export const SIGNED_OUT_PATH = "/auth/signed-out";

export interface RequestOptions {
  interaction: Interaction;
  // Packet 018: PATCH and DELETE for the administration routes.
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  csrfToken?: string;
  // Packet 013: a JSON request body. Only the write routes send one.
  body?: unknown;
  // Packet 019 (CON-01): the detail revision that a detail edit expects, sent in `If-Match`.
  ifMatch?: number;
  // Packet 024: a filter change aborts the board reads of the old filter. Writes never get one.
  signal?: AbortSignal;
}

export function apiFetch(path: string, options: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = {};
  if (options.interaction === "user") {
    headers["X-PM-Interaction"] = "user";
  }
  if (options.csrfToken !== undefined) {
    headers["X-PM-CSRF-Token"] = options.csrfToken;
  }
  if (options.ifMatch !== undefined) {
    headers["If-Match"] = `"${options.ifMatch}"`;
  }
  const init: RequestInit = {
    method: options.method ?? "GET",
    headers,
    credentials: "same-origin",
    cache: "no-store",
  };
  if (options.signal !== undefined) {
    init.signal = options.signal;
  }
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(options.body);
  }
  return fetch(path, init);
}

// Packet 013: the outcome of one API call, so that each screen handles every answer of the
// packet 012 routes explicitly. `invalid` holds the FastAPI 422 `detail` list.
export interface ValidationItem {
  loc: (string | number)[];
  msg: string;
}

export type ApiResult<T> =
  | { kind: "ok"; data: T }
  | { kind: "signed-out" }
  | { kind: "forbidden" }
  | { kind: "not-found" }
  // Packet 018: `problem` is the `type` of the 409 body, so a screen can name the conflict.
  // Packet 019: `current` is the record of a `revision_conflict` body, as the server sent it.
  | { kind: "conflict"; problem: string | null; current?: unknown }
  | { kind: "invalid"; items: ValidationItem[] }
  | { kind: "invalid-reference" }
  | { kind: "failed" };

async function readBody(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function validationItems(body: unknown): ValidationItem[] | null {
  if (typeof body !== "object" || body === null || !("detail" in body)) {
    return null;
  }
  const detail = (body as { detail: unknown }).detail;
  return Array.isArray(detail) ? (detail as ValidationItem[]) : null;
}

async function failureOf<T>(response: Response): Promise<ApiResult<T>> {
  switch (response.status) {
    case 401:
      return { kind: "signed-out" };
    case 403:
      return { kind: "forbidden" };
    case 404:
      return { kind: "not-found" };
    case 409: {
      const body = (await readBody(response)) as { type?: unknown; current?: unknown } | null;
      const problem = typeof body?.type === "string" ? body.type : null;
      return { kind: "conflict", problem, current: body?.current };
    }
    case 422: {
      const body = await readBody(response);
      const items = validationItems(body);
      if (items !== null) {
        return { kind: "invalid", items };
      }
      const type = (body as { type?: unknown } | null)?.type;
      return type === "invalid_reference" ? { kind: "invalid-reference" } : { kind: "failed" };
    }
    default:
      return { kind: "failed" };
  }
}

// One request, read as JSON on success. A network error is a failure, never an exception.
// Packet 029 round 5 (blocker 1): the one place of the session doubt. A request that starts
// during a doubt (a 4003 eviction, a live close, a session signal) gives its answer only after
// /me confirms the shown user. Another user runs the account-change purge, and the answer is a
// failure. Every screen read and write uses this function. /me itself does not.
export async function requestJson<T>(path: string, options: RequestOptions): Promise<ApiResult<T>> {
  const doubtAt = doubtMark();
  let response: Response;
  try {
    response = await apiFetch(path, options);
  } catch {
    return { kind: "failed" };
  }
  // Round 6 (blocker 2): a 401 is a session end. It goes to the screen at once, so the session-end
  // purge runs, also when a /me check of the doubt fails.
  if (response.status === 401) {
    return { kind: "signed-out" };
  }
  if (doubtAt !== 0 && !(await confirmSession(doubtAt))) {
    return { kind: "failed" };
  }
  if (!response.ok) {
    return failureOf<T>(response);
  }
  // Packet 018: a 204 answer (a membership removal) has no body.
  if (response.status === 204) {
    return { kind: "ok", data: undefined as T };
  }
  const data = await readBody(response);
  return data === null ? { kind: "failed" } : { kind: "ok", data: data as T };
}

export function canWrite(role: Role): boolean {
  return role === "contributor" || role === "service_administrator";
}

// The signed-in user, or null without a valid session. Packet 029 round 2 (PM-108 A): a 403 from
// /me is also a confirmed session end.
export async function fetchMe(interaction: Interaction): Promise<Me | null> {
  const response = await apiFetch("/api/v1/me", { interaction });
  if (response.status === 401 || response.status === 403) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`GET /api/v1/me failed with status ${response.status}`);
  }
  return (await response.json()) as Me;
}

// DEC-29.5: remove every piece of application data that the browser holds. Sign-out goes to
// "/". An account switch keeps the current path, which holds IDs only.
// Packet 034 round 3: the history state clears before the asynchronous Cache Storage step, so
// the synchronous part of the purge is complete when the call returns.
export async function clearBrowserState(path = "/"): Promise<void> {
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", path);
  if ("caches" in window) {
    const names = await window.caches.keys();
    await Promise.all(names.map((name) => window.caches.delete(name)));
  }
}

export interface SignOutSteps {
  clearMemory: () => void;
  navigate: (url: string) => void;
}

export type SignOutResult = "signed-out" | "failed";

// Sign-out is a user action. The order matters: end the session on the server, clear the
// browser state, and only then render the signed-out page (C, DEC-29.5).
//
// 204 and 401 count as signed out: with 401 the server session is already gone. Any other
// status, or a network error, means the session can still be active. Then nothing is cleared,
// the page does not change, and the caller shows an error.
export async function signOut(csrfToken: string, steps: SignOutSteps): Promise<SignOutResult> {
  let response: Response;
  try {
    response = await apiFetch("/auth/logout", { interaction: "user", method: "POST", csrfToken });
  } catch {
    return "failed";
  }
  if (!response.ok && response.status !== 401) {
    return "failed";
  }
  steps.clearMemory();
  await clearBrowserState();
  steps.navigate(SIGNED_OUT_PATH);
  return "signed-out";
}
