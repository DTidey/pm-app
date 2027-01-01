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
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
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
// Round 3: a 401 answer records its reason on the handle of its own request. The App ends only the
// current session, and only when the current handle holds a 401, so an answer of an older session
// never ends a newer one.
export type SessionEnd = "session_changed" | "unauthenticated";

// Packet 073 round 4: a screen that keeps a signed-out answer passes the reason of that answer.
export type OnSignedOut = (reason: SessionEnd) => void;

// Round 4 (packet 073): `ended` is a flag only. The 401 reason travels on the answer that the
// caller gets, never on the handle, so an answer that a screen discards cannot change it.
export interface SessionHandle {
  readonly token: string;
  ended: boolean;
}

let current: SessionHandle | null = null;
// Set only for the synchronous part of an `inSession()` call. No answer sets it.
let bound: SessionHandle | null | undefined;

export function setSessionToken(token: string | null): void {
  if (token === null) {
    current = null;
  } else if (current?.token !== token) {
    current = { token, ended: false };
  }
}

// The session that a new request or operation belongs to.
export function currentSession(): SessionHandle | null {
  return bound !== undefined ? bound : current;
}

// True when a request of the current session got a 401.
export function currentSessionEnded(): boolean {
  return current?.ended ?? false;
}

// Packet 073: the App learns of a 401 of the current session before the screen gets the answer.
// Round 2 (packet 051, DEC-48): the purge start and the recovery choice are separate.
// - `started`: the first 401 of the current session. The App stops the old-session work and starts
//   its purge, with no render. It chooses nothing yet.
// - `settled`: no answer of that ended session is in flight any more, and no screen kept one. The
//   App then chooses with the reason of the 401 of the newest request, by start order.
// An answer that a screen keeps chooses at once: the screen passes the `reason` of that answer to
// `onSignedOut(reason)` (round 4).
export interface SessionEndListener {
  started: () => void;
  settled: (reason: SessionEnd) => void;
}

const NO_LISTENER: SessionEndListener = { started: () => undefined, settled: () => undefined };

// Round 4: the start number of each request, and for each session the 401 reason of its newest
// request by start order. Only the fallback of `settled` reads it.
let requestCount = 0;
const newestEnd = new WeakMap<SessionHandle, { order: number; reason: SessionEnd }>();

function recordEnd(session: SessionHandle, order: number, reason: SessionEnd): void {
  const known = newestEnd.get(session);
  if (known === undefined || known.order < order) {
    newestEnd.set(session, { order, reason });
  }
}
let sessionEndListener: SessionEndListener = NO_LISTENER;

// Round 2: the requests of each session that have not given their answer to the screen yet.
const inFlight = new WeakMap<SessionHandle, number>();

function track(session: SessionHandle | null, change: 1 | -1): number {
  if (session === null) {
    return 0;
  }
  const count = (inFlight.get(session) ?? 0) + change;
  inFlight.set(session, count);
  return count;
}

// Returns the function that restores the listener before this one.
export function registerSessionEnd(next: SessionEndListener): () => void {
  const previous = sessionEndListener;
  sessionEndListener = next;
  return () => {
    if (sessionEndListener === next) {
      sessionEndListener = previous;
    }
  };
}

// Round 3: true while `session` is the current session of the tab. A write keeps the session of
// its start, and its follow-up reads run only while that session is current.
export function isCurrentSession(session: SessionHandle | null): boolean {
  return session !== null && session === current;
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
  // An explicit token of a write wins. Round 3: only a write. A protected GET always goes out only
  // for the current session, with its token.
  const method = options.method ?? "GET";
  const explicit = method === "GET" ? undefined : options.csrfToken;
  const protectedRead = needsToken(path) && explicit === undefined;
  const session = protectedRead ? sessionOf(options) : null;
  if (protectedRead && (session === null || session !== current)) {
    return Promise.reject(new NoSessionTokenError(path));
  }
  const token = explicit ?? session?.token ?? null;
  if (token !== null) {
    headers["X-PM-CSRF-Token"] = token;
  }
  if (options.ifMatch !== undefined) {
    headers["If-Match"] = `"${options.ifMatch}"`;
  }
  const init: RequestInit = {
    method,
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
  // Packet 073 round 4: `reason` is the 401 type of this answer. A screen that keeps the answer
  // passes it to `onSignedOut(reason)`.
  | { kind: "signed-out"; reason: SessionEnd }
  | { kind: "forbidden" }
  | { kind: "not-found" }
  // Packet 018: `problem` is the `type` of the 409 body, so a screen can name the conflict.
  // Packet 019: `current` is the record of a `revision_conflict` body, as the server sent it.
  | { kind: "conflict"; problem: string | null; current?: unknown }
  | { kind: "invalid"; items: ValidationItem[] }
  | { kind: "invalid-reference" }
  // Packet 096 (BK-02): the `bulk_rejected` (422) and `bulk_stale` (409) bodies of packet 087.
  // Each item names a position in `task_ids` and a reason class, never a task.
  | { kind: "bulk-refused"; problem: BulkProblem; items: BulkProblemItem[] }
  // Packet 099: a 422 problem body of the field definition routes (packet 084). `problem` is its
  // `type`, so the field form shows the refusal next to its control.
  // Packet 100: `key` is the field key that a value refusal of packet 086 names, so the task page
  // shows the refusal next to the editor of that field.
  | { kind: "field-refused"; problem: FieldProblem; key?: string }
  // Packet 152: the `project_dates_not_valid` (422) body of packet 150. The stored and the new
  // dates together put the target date before the start date.
  | { kind: "dates-not-valid" }
  // Packet 154: the `rag_unchanged` (422) body. Not rated on a project that is Not rated.
  | { kind: "rag-unchanged" }
  // Packet 157: the `task_already_archived` and `task_not_archived` (422) bodies. The archive
  // or restore changes nothing. Packet 166: the `project_already_archived` and
  // `project_not_archived` bodies of the project archive and restore too.
  | { kind: "archive-unchanged" }
  // Packet 165: the `owner_unchanged` (422) body. The transfer names the current owner.
  | { kind: "owner-unchanged" }
  // Packet 162: the `correction_with_managed_edit` (422) body of packet 159. A risk/issue PATCH
  // named text fields and managed fields together.
  | { kind: "mixed-edit" }
  // Packet 157: `retry` is true for the retryable 503 `write_conflict_retry`. Nothing changed, and
  // the same request can succeed later.
  | { kind: "failed"; retry?: true };

// Packets 157 and 166: the 422 bodies of an archive or restore that changes nothing.
const ARCHIVE_UNCHANGED: ReadonlySet<string> = new Set([
  "task_already_archived",
  "task_not_archived",
  "project_already_archived",
  "project_not_archived",
]);

export type FieldProblem =
  | "field_settings_not_valid"
  | "option_removal_not_allowed"
  | "record_type_not_available"
  | "field_key_not_available"
  | "field_value_not_valid";

const FIELD_PROBLEMS: ReadonlySet<string> = new Set<FieldProblem>([
  "field_settings_not_valid",
  "option_removal_not_allowed",
  "record_type_not_available",
  "field_key_not_available",
  "field_value_not_valid",
]);

export type BulkProblem = "bulk_rejected" | "bulk_stale";
export type BulkReason = "not_found" | "denied" | "invalid" | "stale";

export interface BulkProblemItem {
  position: number;
  reason: BulkReason;
}

const BULK_REASONS: ReadonlySet<string> = new Set(["not_found", "denied", "invalid", "stale"]);

// Packet 096: the items of a bulk refusal, or null for any other body.
function bulkRefusal(body: unknown): { problem: BulkProblem; items: BulkProblemItem[] } | null {
  const raw = body as { type?: unknown; items?: unknown } | null;
  if ((raw?.type !== "bulk_rejected" && raw?.type !== "bulk_stale") || !Array.isArray(raw.items)) {
    return null;
  }
  const items = (raw.items as { position?: unknown; reason?: unknown }[]).filter(
    (item): item is BulkProblemItem =>
      typeof item?.position === "number" && typeof item.reason === "string" && BULK_REASONS.has(item.reason),
  );
  return { problem: raw.type, items };
}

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

async function failureOf<T>(
  response: Response,
  session: SessionHandle | null,
  order: number,
): Promise<ApiResult<T>> {
  if (response.status === 401) {
    return unauthorised(response, session, order);
  }
  return otherFailureOf<T>(response);
}

async function unauthorised<T>(
  response: Response,
  session: SessionHandle | null,
  order: number,
): Promise<ApiResult<T>> {
  // Packet 051: both 401 types take the signed-out path of the screen. After
  // `session_changed`, the App reads /me again instead of showing the sign-in link at once.
  // Round 2: the answer marks the session that sent the request, never another one.
  // Round 3: a 401 of a session that is no longer current says nothing about the current one,
  // so the screen gets a retryable failure.
  // Packet 073 (AC-29 rule 7, DEC-29.5): the session of the tab ended. The App stops the old
  // work and starts its purge now, so requestJson() holds this answer until the purge ends.
  // Round 5: on the 401 status, before the body read. A body that stalls holds nothing back.
  const first = session !== null && !session.ended;
  if (session !== null) {
    session.ended = true;
  }
  if (first && isCurrentSession(session)) {
    sessionEndListener.started();
  }
  const body = (await readBody(response)) as { type?: unknown } | null;
  const reason: SessionEnd = body?.type === "session_changed" ? "session_changed" : "unauthenticated";
  // Packet 073 round 4 (packet 051 round 4, DEC-48): the reason belongs to this answer only. The
  // fallback notes it by start order.
  if (session !== null) {
    recordEnd(session, order, reason);
  }
  if (!isCurrentSession(session)) {
    return { kind: "failed" };
  }
  return { kind: "signed-out", reason };
}

// A 422 answer: the validation items or one problem type (packet 165: split from otherFailureOf).
async function unprocessableOf<T>(response: Response): Promise<ApiResult<T>> {
  const body = await readBody(response);
  const items = validationItems(body);
  if (items !== null) {
    return { kind: "invalid", items };
  }
  const refusal = bulkRefusal(body);
  if (refusal !== null) {
    return { kind: "bulk-refused", ...refusal };
  }
  const { type, key } = (body ?? {}) as { type?: unknown; key?: unknown };
  if (typeof type === "string" && FIELD_PROBLEMS.has(type)) {
    const named = typeof key === "string" ? { key } : {};
    return { kind: "field-refused", problem: type as FieldProblem, ...named };
  }
  if (type === "project_dates_not_valid") {
    return { kind: "dates-not-valid" };
  }
  if (type === "rag_unchanged") {
    return { kind: "rag-unchanged" };
  }
  if (typeof type === "string" && ARCHIVE_UNCHANGED.has(type)) {
    return { kind: "archive-unchanged" };
  }
  if (type === "owner_unchanged") {
    return { kind: "owner-unchanged" };
  }
  if (type === "correction_with_managed_edit") {
    return { kind: "mixed-edit" };
  }
  return type === "invalid_reference" ? { kind: "invalid-reference" } : { kind: "failed" };
}

async function otherFailureOf<T>(response: Response): Promise<ApiResult<T>> {
  switch (response.status) {
    case 403:
      return { kind: "forbidden" };
    case 404:
      return { kind: "not-found" };
    case 409: {
      const body = (await readBody(response)) as { type?: unknown; current?: unknown } | null;
      const refusal = bulkRefusal(body);
      if (refusal !== null) {
        return { kind: "bulk-refused", ...refusal };
      }
      const problem = typeof body?.type === "string" ? body.type : null;
      return { kind: "conflict", problem, current: body?.current };
    }
    case 422:
      return unprocessableOf<T>(response);
    case 503: {
      const body = (await readBody(response)) as { type?: unknown } | null;
      return body?.type === "write_conflict_retry" ? { kind: "failed", retry: true } : { kind: "failed" };
    }
    default:
      return { kind: "failed" };
  }
}

// One request, read as JSON on success. A network error is a failure, never an exception. So is a
// request that was not sent because its session is not the current session (packet 051).
// Packet 073 (AC-29 rule 7, DEC-29.5): a screen renders its answer at once. An answer that comes
// while a session-end purge runs waits for the whole purge, also the Cache Storage step.
// Round 2 (packet 051 round 4, DEC-48): the screen that gets a 401 answer can keep or discard it.
// Round 4: a kept answer chooses through `onSignedOut(reason)`. When no screen keeps any answer of
// an ended session, the fallback runs after every caller had its turn.
export async function requestJson<T>(path: string, options: RequestOptions): Promise<ApiResult<T>> {
  // Round 2: the session is fixed when the call starts, before the first await.
  const session = sessionOf(options);
  const order = ++requestCount;
  track(session, 1);
  const result = await requestOnce<T>(path, options, session, order);
  await purgeEnd();
  if (session === null || !session.ended) {
    track(session, -1);
    return result;
  }
  void afterCallers().then(() => {
    // No screen kept an answer of the session, and none is in flight: the newest request chooses.
    const newest = newestEnd.get(session);
    if (track(session, -1) === 0 && isCurrentSession(session) && newest !== undefined) {
      sessionEndListener.settled(newest.reason);
    }
  });
  if (result.kind === "signed-out") {
    return result;
  }
  // Round 5 (AC8): any other answer of an ended session shows no data. The caller gets a failure
  // at once. A wait for the choice can block a screen that awaits several requests together.
  return { kind: "failed" };
}

// Resolves in a later task, after every microtask of the callers ran. A message task, not a
// timer, so a test clock that holds the timers does not hold it.
function afterCallers(): Promise<void> {
  return new Promise<void>((resolve) => {
    const channel = new MessageChannel();
    channel.port1.onmessage = () => {
      channel.port1.close();
      resolve();
    };
    channel.port2.postMessage(null);
  });
}

async function requestOnce<T>(
  path: string,
  options: RequestOptions,
  session: SessionHandle | null,
  order: number,
): Promise<ApiResult<T>> {
  let response: Response;
  try {
    response = await apiFetch(path, { ...options, session });
  } catch {
    return { kind: "failed" };
  }
  if (!response.ok) {
    return failureOf<T>(response, session, order);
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

// Packet 073: the purge that runs now, or null.
// Round 5: every purge that runs, not only the newest. The own sign-out starts two purges, and
// the second can end before the first.
const purging = new Set<Promise<void>>();

// Round 2: true while a purge runs.
export function purgeRunning(): boolean {
  return purging.size > 0;
}

// Resolves when no purge runs. A failed purge ends the wait too: the App then keeps the content
// hidden (App.tsx).
export async function purgeEnd(): Promise<void> {
  while (purging.size > 0) {
    await Promise.allSettled([...purging]);
  }
}

// DEC-29.5: remove every piece of application data that the browser holds. Sign-out goes to
// "/". An account switch keeps the current path, which holds IDs only.
// Packet 034 round 3: the history state clears before the asynchronous Cache Storage step, so
// the synchronous part of the purge is complete when the call returns.
// Packet 073: requestJson() holds every answer until the purge ends.
export function clearBrowserState(path = "/"): Promise<void> {
  const purge = purgeBrowserState(path);
  purging.add(purge);
  const done = () => {
    purging.delete(purge);
  };
  purge.then(done, done);
  return purge;
}

async function purgeBrowserState(path: string): Promise<void> {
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
  // Round 5: the purge of the App, from `clearMemory`, can still run.
  await purgeEnd();
  steps.navigate(SIGNED_OUT_PATH);
  return "signed-out";
}
