// Packet 007: calls to the API and sign-out (ARCHITECTURE.md 4.1 and 4.3).
//
// SES-01 item 3: only a request that comes directly from a user action carries
// `X-PM-Interaction: user`. Refetches, polling and prefetches never carry it.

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
  // Packet 051 round 2: the session that the request belongs to. Without it, the session of the
  // enclosing `inSession()` call, or else the current session of the tab.
  session?: SessionHandle | null;
}

// Packet 051 (DEC-48): the server binds every API request to the session. The token is the one
// of the last /me answer that this tab applied. App.tsx sets it, and clears it when an account
// change starts or the session ends. `GET /api/v1/me` hands out the token and needs none.
const ME_PATH = "/api/v1/me";

// Round 2: one handle for each applied token. A /me answer with the same token keeps the handle.
// A request belongs to one handle, and a `401 session_changed` answer marks only that handle, so
// an answer of an older session never changes what the current session decides.
export interface SessionHandle {
  readonly token: string;
  changed: boolean;
}

let current: SessionHandle | null = null;
// Set only for the synchronous part of an `inSession()` call. No answer sets it.
let bound: SessionHandle | null | undefined;

export function setSessionToken(token: string | null): void {
  if (token === null) {
    current = null;
  } else if (current?.token !== token) {
    current = { token, changed: false };
  }
}

// The session that a new request or operation belongs to.
export function currentSession(): SessionHandle | null {
  return bound !== undefined ? bound : current;
}

// True when the current session got a `401 session_changed` answer to one of its own requests.
export function currentSessionChanged(): boolean {
  return current?.changed ?? false;
}

// Round 2: every request that `call` starts synchronously belongs to `session`. A multi-request
// operation keeps the session of its start: when the tab applied another token since then, no
// further request goes out with the new token, and the operation gets a failure.
export function inSession<T>(session: SessionHandle | null, call: () => T): T {
  const outer = bound;
  bound = session;
  try {
    return call();
  } finally {
    bound = outer;
  }
}

function needsToken(path: string): boolean {
  return path.startsWith("/api/v1/") && path.split("?")[0] !== ME_PATH;
}

export class NoSessionTokenError extends Error {
  constructor(path: string) {
    super(`no current session token for ${path}`);
  }
}

function sessionOf(options: RequestOptions): SessionHandle | null {
  return options.session !== undefined ? options.session : currentSession();
}

export function apiFetch(path: string, options: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = {};
  if (options.interaction === "user") {
    headers["X-PM-Interaction"] = "user";
  }
  // An explicit token of a write wins. A protected request without one goes out only for the
  // current session, with its token.
  const session = needsToken(path) && options.csrfToken === undefined ? sessionOf(options) : null;
  if (needsToken(path) && options.csrfToken === undefined && (session === null || session !== current)) {
    return Promise.reject(new NoSessionTokenError(path));
  }
  const token = options.csrfToken ?? session?.token ?? null;
  if (token !== null) {
    headers["X-PM-CSRF-Token"] = token;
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

async function failureOf<T>(response: Response, session: SessionHandle | null): Promise<ApiResult<T>> {
  switch (response.status) {
    case 401: {
      // Packet 051: both 401 types take the signed-out path of the screen. After
      // `session_changed`, the App reads /me again instead of showing the sign-in link at once.
      // Round 2: the answer marks the session that sent the request, never another one.
      const body = (await readBody(response)) as { type?: unknown } | null;
      if (body?.type === "session_changed" && session !== null) {
        session.changed = true;
      }
      return { kind: "signed-out" };
    }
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

// One request, read as JSON on success. A network error is a failure, never an exception. So is a
// request that was not sent because its session is not the current session (packet 051).
export async function requestJson<T>(path: string, options: RequestOptions): Promise<ApiResult<T>> {
  // Round 2: the session is fixed when the call starts, before the first await.
  const session = sessionOf(options);
  let response: Response;
  try {
    response = await apiFetch(path, { ...options, session });
  } catch {
    return { kind: "failed" };
  }
  if (!response.ok) {
    return failureOf<T>(response, session);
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

// The signed-in user, or null without a valid session.
export async function fetchMe(interaction: Interaction): Promise<Me | null> {
  const response = await apiFetch(ME_PATH, { interaction });
  if (response.status === 401) {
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
