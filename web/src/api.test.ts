// Packet 007-identity-sessions, AC19: the interaction marker rule and sign-out.
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  type ApiResult,
  apiFetch,
  canWrite,
  clearBrowserState,
  currentSession,
  currentSessionEnded,
  fetchMe,
  inSession,
  registerSessionEnd,
  requestJson,
  setSessionToken,
  SIGNED_OUT_PATH,
  signOut,
} from "./api";

const fetchMock = vi.fn<typeof fetch>();

function headersOf(call: number): Record<string, string> {
  const init = fetchMock.mock.calls[call][1];
  return (init?.headers ?? {}) as Record<string, string>;
}

beforeEach(() => {
  fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  fetchMock.mockReset();
  window.localStorage.clear();
  window.sessionStorage.clear();
});

test("a user action sends X-PM-Interaction: user", async () => {
  await apiFetch("/api/v1/me", { interaction: "user" });
  expect(headersOf(0)).toEqual({ "X-PM-Interaction": "user" });
  expect(fetchMock.mock.calls[0][1]?.credentials).toBe("same-origin");
});

test("a background request never sends the marker", async () => {
  await apiFetch("/api/v1/me", { interaction: "background" });
  expect(headersOf(0)).toEqual({});
  fetchMock.mockResolvedValueOnce(new Response("{}", { status: 401 }));
  await fetchMe("background");
  expect(headersOf(1)).toEqual({});
});

test("fetchMe returns null on 401 and the user on 200", async () => {
  fetchMock.mockResolvedValueOnce(new Response("{}", { status: 401 }));
  expect(await fetchMe("user")).toBeNull();
  const me = { id: "1", name: "Ada", email: null, role: "contributor", csrf_token: "c" };
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(me), { status: 200 }));
  expect(await fetchMe("user")).toEqual(me);
});

test("clearBrowserState empties storage and the history state", async () => {
  window.localStorage.setItem("cached", "board data");
  window.sessionStorage.setItem("draft", "text");
  window.history.replaceState({ taskId: "T-1" }, "", "/tasks/1");
  await clearBrowserState();
  expect(window.localStorage.length).toBe(0);
  expect(window.sessionStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  expect(window.location.pathname).toBe("/");
});

test("sign-out posts the CSRF token, clears state, then shows the signed-out page", async () => {
  const order: string[] = [];
  fetchMock.mockImplementation(async () => {
    order.push("logout");
    return new Response(null, { status: 204 });
  });
  window.localStorage.setItem("cached", "board data");
  await signOut("csrf-123", {
    clearMemory: () => order.push("memory"),
    navigate: (url) => {
      order.push(`navigate ${url}`);
      expect(window.localStorage.length).toBe(0);
    },
  });
  expect(fetchMock.mock.calls[0][0]).toBe("/auth/logout");
  expect(fetchMock.mock.calls[0][1]?.method).toBe("POST");
  expect(headersOf(0)).toEqual({ "X-PM-Interaction": "user", "X-PM-CSRF-Token": "csrf-123" });
  expect(order).toEqual(["logout", "memory", "navigate /auth/signed-out"]);
});

// Round 2: sign-out checks the logout response. Only 2xx and 401 count as signed out.
test.each([
  [200, "signed-out"],
  [204, "signed-out"],
  [401, "signed-out"],
  [403, "failed"],
  [500, "failed"],
])("sign-out with status %i gives %s", async (status, expected) => {
  fetchMock.mockResolvedValue(new Response(null, { status }));
  window.localStorage.setItem("cached", "board data");
  const clearMemory = vi.fn<() => void>();
  const navigate = vi.fn<(url: string) => void>();
  const result = await signOut("csrf-123", { clearMemory, navigate });
  expect(result).toBe(expected);
  if (expected === "signed-out") {
    expect(clearMemory).toHaveBeenCalledOnce();
    expect(navigate).toHaveBeenCalledWith("/auth/signed-out");
    expect(window.localStorage.length).toBe(0);
    expect(clearMemory.mock.invocationCallOrder[0]).toBeLessThan(
      navigate.mock.invocationCallOrder[0],
    );
  } else {
    expect(clearMemory).not.toHaveBeenCalled();
    expect(navigate).not.toHaveBeenCalled();
    expect(window.localStorage.getItem("cached")).toBe("board data");
  }
});

test("a network error during sign-out keeps everything and reports failure", async () => {
  fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
  window.sessionStorage.setItem("draft", "text");
  const clearMemory = vi.fn<() => void>();
  const navigate = vi.fn<(url: string) => void>();
  expect(await signOut("csrf-123", { clearMemory, navigate })).toBe("failed");
  expect(clearMemory).not.toHaveBeenCalled();
  expect(navigate).not.toHaveBeenCalled();
  expect(window.sessionStorage.getItem("draft")).toBe("text");
});

// Packet 013: a JSON body adds Content-Type. requestJson maps every answer of the 012 routes.
test("a body is sent as JSON with Content-Type", async () => {
  await apiFetch("/api/v1/tasks", {
    interaction: "user",
    method: "POST",
    csrfToken: "c",
    body: { title: "<b>x</b>" },
  });
  expect(headersOf(0)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "c",
    "Content-Type": "application/json",
  });
  expect(fetchMock.mock.calls[0][1]?.body).toBe('{"title":"<b>x</b>"}');
});

test.each([
  [401, {}, { kind: "signed-out", reason: "unauthenticated" }],
  [403, { type: "csrf_rejected" }, { kind: "forbidden" }],
  [404, { type: "not_found" }, { kind: "not-found" }],
  // Packet 019: the `current` record of a revision conflict reaches the screen.
  [409, { type: "revision_conflict", current: {} }, {
    kind: "conflict",
    problem: "revision_conflict",
    current: {},
  }],
  // Packet 018: the problem type of a 409 reaches the screen. A body without a type gives null.
  [409, { type: "team_retired" }, { kind: "conflict", problem: "team_retired" }],
  [409, {}, { kind: "conflict", problem: null }],
  [422, { type: "invalid_reference" }, { kind: "invalid-reference" }],
  [422, { detail: [{ loc: ["body", "name"], msg: "m" }] }, {
    kind: "invalid",
    items: [{ loc: ["body", "name"], msg: "m" }],
  }],
  [422, { type: "something_else" }, { kind: "failed" }],
  // Packet 152 AC5: the date order refusal of packet 150 reaches the project page.
  [422, { type: "project_dates_not_valid", status: 422 }, { kind: "dates-not-valid" }],
  [500, {}, { kind: "failed" }],
  // Packet 157: the retryable 503 is a failure with `retry`. Another 503 body is a failure.
  [503, { type: "write_conflict_retry" }, { kind: "failed", retry: true }],
  [503, {}, { kind: "failed" }],
  // Packet 157: the unchanged archive and restore refusals.
  [422, { type: "task_already_archived" }, { kind: "archive-unchanged" }],
  [422, { type: "task_not_archived" }, { kind: "archive-unchanged" }],
  // Packet 166: the unchanged project archive and restore refusals.
  [422, { type: "project_already_archived" }, { kind: "archive-unchanged" }],
  [422, { type: "project_not_archived" }, { kind: "archive-unchanged" }],
])("requestJson maps status %i (%j)", async (status, body, expected) => {
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }));
  expect(await requestJson("/api/v1/x", { interaction: "background" })).toEqual(expected);
});

test("requestJson returns the data on 2xx, and failed for a network error or bad JSON", async () => {
  fetchMock.mockResolvedValueOnce(new Response('{"a":1}', { status: 201 }));
  expect(await requestJson("/x", { interaction: "user" })).toEqual({ kind: "ok", data: { a: 1 } });
  fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));
  expect(await requestJson("/x", { interaction: "user" })).toEqual({ kind: "failed" });
  fetchMock.mockResolvedValueOnce(new Response("<html>", { status: 200 }));
  expect(await requestJson("/x", { interaction: "user" })).toEqual({ kind: "failed" });
});

// Packet 018: a 204 answer is a success without data
test("requestJson returns ok for 204 without reading a body", async () => {
  fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
  expect(await requestJson("/x", { interaction: "user", method: "DELETE" })).toEqual({
    kind: "ok",
    data: undefined,
  });
});

test("only Contributors and administrators can write", () => {
  expect(canWrite("contributor")).toBe(true);
  expect(canWrite("service_administrator")).toBe(true);
  expect(canWrite("portfolio_viewer")).toBe(false);
});

// Packet 051 (DEC-48) AC9: every API request carries the token of the last applied /me answer,
// except /me itself, which hands it out.
test("an API read carries the session token, a user action too, and /me carries none", async () => {
  setSessionToken("tok-1");
  await apiFetch("/api/v1/projects?limit=200", { interaction: "background" });
  await apiFetch("/api/v1/projects/1/board", { interaction: "user" });
  await apiFetch("/api/v1/me", { interaction: "background" });
  expect(headersOf(0)).toEqual({ "X-PM-CSRF-Token": "tok-1" });
  expect(headersOf(1)).toEqual({ "X-PM-Interaction": "user", "X-PM-CSRF-Token": "tok-1" });
  expect(headersOf(2)).toEqual({});
  setSessionToken("tok-2");
  await apiFetch("/api/v1/me/notifications/unread-count", { interaction: "background" });
  expect(headersOf(3)).toEqual({ "X-PM-CSRF-Token": "tok-2" });
});

test("an explicit write token wins over the session token", async () => {
  setSessionToken("tok-1");
  await apiFetch("/api/v1/tasks", { interaction: "user", method: "POST", csrfToken: "write-tok" });
  expect(headersOf(0)["X-PM-CSRF-Token"]).toBe("write-tok");
});

// AC9: without a token no protected request goes out. /me still does, so the tab can get one.
// "/api/v1/me/..." is not /me.
test("without a session token only /me goes out", async () => {
  setSessionToken(null);
  expect(await requestJson("/api/v1/projects", { interaction: "user" })).toEqual({ kind: "failed" });
  expect(await requestJson("/api/v1/me/notifications", { interaction: "background" })).toEqual({
    kind: "failed",
  });
  await expect(apiFetch("/api/v1/teams", { interaction: "background" })).rejects.toThrow("no current session token");
  expect(fetchMock).not.toHaveBeenCalled();
  fetchMock.mockResolvedValueOnce(new Response("{}", { status: 401 }));
  expect(await fetchMe("user")).toBeNull();
  expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/me");
});

// AC10: both 401 types are "signed-out" for the screen. Round 2: a 401 marks only the session that
// sent the request. Round 3: it records its reason, and a held answer of an older session gives
// "failed" and marks that older session only. The same token again keeps its handle.
test("a 401 marks only the session that sent the request, with its reason", async () => {
  setSessionToken("tok-1");
  const changed = { type: "session_changed", title: "The session changed. Read /api/v1/me again.", status: 401 };
  // A 401 without a JSON body is a plain 401.
  fetchMock.mockResolvedValueOnce(new Response("not json", { status: 401 }));
  expect(await requestJson("/api/v1/projects", { interaction: "background" })).toEqual({
    kind: "signed-out",
    reason: "unauthenticated",
  });
  expect(currentSessionEnded()).toBe(true);
  setSessionToken(null);
  setSessionToken("tok-1");
  expect(currentSessionEnded()).toBe(false);
  // An answer of tok-1 that arrives after tok-2 applied marks tok-1 only.
  let answer: (response: Response) => void = () => undefined;
  fetchMock.mockReturnValueOnce(new Promise<Response>((resolve) => (answer = resolve)));
  const old = requestJson("/api/v1/projects", { interaction: "background" });
  const first = currentSession();
  setSessionToken("tok-2");
  answer(new Response(JSON.stringify(changed), { status: 401 }));
  expect(await old).toEqual({ kind: "failed" });
  expect(first?.ended).toBe(true);
  expect(currentSessionEnded()).toBe(false);
  // The current session: its own answer marks it. The same token keeps the handle and the mark.
  // Packet 073 round 4: the reason travels on the answer only.
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(changed), { status: 401 }));
  expect(await requestJson("/api/v1/projects", { interaction: "background" })).toEqual({
    kind: "signed-out",
    reason: "session_changed",
  });
  expect(currentSessionEnded()).toBe(true);
  setSessionToken("tok-2");
  expect(currentSessionEnded()).toBe(true);
  setSessionToken(null);
  expect(currentSessionEnded()).toBe(false);
});

// Round 2 (finding 1): a request bound to a session that is no longer current sends nothing.
test("a request bound to an older session does not go out with the new token", async () => {
  setSessionToken("tok-a");
  const session = currentSession();
  setSessionToken("tok-b");
  expect(await requestJson("/api/v1/projects", { interaction: "background", session })).toEqual({ kind: "failed" });
  expect(await inSession(session, () => requestJson("/api/v1/teams", { interaction: "background" }))).toEqual({
    kind: "failed",
  });
  expect(fetchMock).not.toHaveBeenCalled();
  // The binding ends with the call: a later request uses the current session.
  await requestJson("/api/v1/teams", { interaction: "background" });
  expect(headersOf(0)).toEqual({ "X-PM-CSRF-Token": "tok-b" });
});

// Round 3 (finding 5): an explicit token is for writes only. A protected GET always follows the
// session rule: without a current session it sends nothing, also with an explicit token.
test("an explicit token does not send a protected GET without a session", async () => {
  setSessionToken(null);
  expect(await requestJson("/api/v1/projects", { interaction: "user", csrfToken: "tok-x" })).toEqual({ kind: "failed" });
  expect(await requestJson("/api/v1/projects", { interaction: "user", method: "GET", csrfToken: "tok-x" })).toEqual({
    kind: "failed",
  });
  expect(fetchMock).not.toHaveBeenCalled();
  // A write still sends its explicit token.
  await apiFetch("/api/v1/tasks", { interaction: "user", method: "POST", csrfToken: "tok-x" });
  expect(headersOf(0)["X-PM-CSRF-Token"]).toBe("tok-x");
});

// Round 3 (finding 2): a 401 records its reason on the session that sent the request. A 401 of a
// session that is no longer current gives "failed", so no screen ends the current session.
test("a 401 of an older session gives failed and leaves the current session unmarked", async () => {
  setSessionToken("tok-1");
  let answer: (response: Response) => void = () => undefined;
  fetchMock.mockReturnValueOnce(new Promise<Response>((resolve) => (answer = resolve)));
  const old = requestJson("/api/v1/projects", { interaction: "background" });
  const first = currentSession();
  setSessionToken("tok-2");
  answer(new Response(JSON.stringify({ type: "unauthenticated" }), { status: 401 }));
  expect(await old).toEqual({ kind: "failed" });
  expect(first?.ended).toBe(true);
  expect(currentSessionEnded()).toBe(false);
});

// Packet 073 (AC-29 rule 7): a screen renders its answer at once. So requestJson() holds an answer
// while a session-end purge runs, until its Cache Storage step ends.
function heldCacheStorage(): { release: () => void; fail: (error: Error) => void } {
  let release: () => void = () => undefined;
  let fail: (error: Error) => void = () => undefined;
  const keys = new Promise<string[]>((resolve, reject) => {
    release = () => resolve([]);
    fail = reject;
  });
  vi.stubGlobal("caches", { keys: () => keys, delete: async () => true });
  return { release: () => release(), fail: (error) => fail(error) };
}

async function settled<T>(promise: Promise<T>): Promise<{ done: boolean }> {
  const state = { done: false };
  void promise.then(() => (state.done = true));
  for (let turn = 0; turn < 20; turn += 1) {
    await Promise.resolve();
  }
  return state;
}

test("requestJson holds an answer until the running purge ends", async () => {
  fetchMock.mockResolvedValue(new Response(JSON.stringify({ a: 1 }), { status: 200 }));
  setSessionToken("csrf-held");
  const cache = heldCacheStorage();
  const purge = clearBrowserState("/");
  const answer = requestJson<{ a: number }>("/api/v1/projects", { interaction: "background" });
  expect((await settled(answer)).done).toBe(false);
  cache.release();
  await purge;
  expect(await answer).toEqual({ kind: "ok", data: { a: 1 } });
  setSessionToken(null);
});

test("a failed purge ends the hold too", async () => {
  fetchMock.mockResolvedValue(new Response(JSON.stringify({ a: 1 }), { status: 200 }));
  setSessionToken("csrf-held");
  const cache = heldCacheStorage();
  const purge = clearBrowserState("/");
  const answer = requestJson<{ a: number }>("/api/v1/projects", { interaction: "background" });
  cache.fail(new Error("storage"));
  await expect(purge).rejects.toThrow("storage");
  expect(await answer).toEqual({ kind: "ok", data: { a: 1 } });
  setSessionToken(null);
});

test("without a purge an answer is not held", async () => {
  fetchMock.mockResolvedValue(new Response(JSON.stringify({ a: 1 }), { status: 200 }));
  setSessionToken("csrf-free");
  expect(await requestJson("/api/v1/projects", { interaction: "background" })).toEqual({ kind: "ok", data: { a: 1 } });
  setSessionToken(null);
});

// Round 2 (packet 051, DEC-48): the first 401 of the current session starts the end once. Round 4:
// the fallback runs after the callers had their turn, with the reason of the newest request.
test("a 401 of the current session starts the end once and settles after its last answer", async () => {
  const told: string[] = [];
  const restore = registerSessionEnd({
    started: () => told.push(`started ${String(currentSessionEnded())}`),
    settled: (reason) => told.push(`settled ${reason}`),
  });
  try {
    setSessionToken("csrf-old");
    const older = currentSession();
    setSessionToken("csrf-new");
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ type: "unauthenticated" }), { status: 401 }));
    // A 401 of an older session tells nothing.
    expect(await requestJson("/api/v1/projects", { interaction: "background", session: older })).toEqual({
      kind: "failed",
    });
    expect(told).toEqual([]);
    expect(await requestJson("/api/v1/projects", { interaction: "background" })).toEqual({
      kind: "signed-out",
      reason: "unauthenticated",
    });
    // The fallback runs in a later task, after the caller could keep the answer.
    expect(told).toEqual(["started true"]);
    await vi.waitFor(() => expect(told).toEqual(["started true", "settled unauthenticated"]));
  } finally {
    restore();
    setSessionToken(null);
  }
});

// Round 4 (packet 051 round 4, DEC-48): each answer carries its own reason, whatever the order of
// arrival. The fallback takes the reason of the newest request by start order, not the last to
// arrive.
test.each([
  ["session_changed", "unauthenticated", "older first"],
  ["unauthenticated", "session_changed", "older first"],
  ["session_changed", "unauthenticated", "newer first"],
  ["unauthenticated", "session_changed", "newer first"],
])("an older %s and a newer %s answer, %s: each carries its reason, the newer settles", async (older, newer, arrival) => {
  const told: string[] = [];
  const seen: string[] = [];
  const restore = registerSessionEnd({
    started: () => told.push("started"),
    settled: (reason) => told.push(`settled ${reason}`),
  });
  try {
    setSessionToken("csrf-two");
    let answerOlder: (response: Response) => void = () => undefined;
    let answerNewer: (response: Response) => void = () => undefined;
    fetchMock
      .mockReturnValueOnce(new Promise<Response>((resolve) => (answerOlder = resolve)))
      .mockReturnValueOnce(new Promise<Response>((resolve) => (answerNewer = resolve)));
    const note = (name: string) => (result: ApiResult<unknown>) => {
      seen.push(`${name} ${result.kind === "signed-out" ? result.reason : result.kind}`);
    };
    const one = requestJson("/api/v1/projects", { interaction: "background" }).then(note("older"));
    const two = requestJson("/api/v1/projects", { interaction: "background" }).then(note("newer"));
    const [first, second] =
      arrival === "older first"
        ? [() => answerOlder(new Response(JSON.stringify({ type: older }), { status: 401 })), () => answerNewer(new Response(JSON.stringify({ type: newer }), { status: 401 }))]
        : [() => answerNewer(new Response(JSON.stringify({ type: newer }), { status: 401 })), () => answerOlder(new Response(JSON.stringify({ type: older }), { status: 401 }))];
    first();
    await (arrival === "older first" ? one : two);
    // One request is still in flight, so nothing chose.
    expect(told).toEqual(["started"]);
    second();
    await Promise.all([one, two]);
    await vi.waitFor(() => expect(told).toEqual(["started", `settled ${newer}`]));
    expect(seen.sort()).toEqual([`newer ${newer}`, `older ${older}`]);
  } finally {
    restore();
    setSessionToken(null);
  }
});

// Packet 073 round 5 (Codex finding 3 of ed7c957): two purges run, and the second ends first. The
// hold of the answers ends only when the first ends too.
function firstPurgeHeld(): () => void {
  let release: () => void = () => undefined;
  const held = new Promise<string[]>((resolve) => {
    release = () => resolve([]);
  });
  let calls = 0;
  vi.stubGlobal("caches", {
    keys: () => (++calls === 1 ? held : Promise.resolve([])),
    delete: async () => true,
  });
  return release;
}

test("the hold ends only when every purge ends, also when the second ends first", async () => {
  fetchMock.mockResolvedValue(new Response(JSON.stringify({ a: 1 }), { status: 200 }));
  setSessionToken("csrf-two-purges");
  const release = firstPurgeHeld();
  const first = clearBrowserState("/");
  await clearBrowserState("/");
  const answer = requestJson<{ a: number }>("/api/v1/projects", { interaction: "background" });
  expect((await settled(answer)).done).toBe(false);
  release();
  await first;
  expect(await answer).toEqual({ kind: "ok", data: { a: 1 } });
  setSessionToken(null);
});

test("sign-out navigates only after the purge of the App ends too", async () => {
  fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
  const release = firstPurgeHeld();
  const navigate = vi.fn();
  let appPurge: Promise<void> = Promise.resolve();
  const result = signOut("csrf-out", {
    clearMemory: () => {
      appPurge = clearBrowserState("/projects");
    },
    navigate,
  });
  expect((await settled(result)).done).toBe(false);
  expect(navigate).not.toHaveBeenCalled();
  release();
  await appPurge;
  expect(await result).toBe("signed-out");
  expect(navigate).toHaveBeenCalledWith(SIGNED_OUT_PATH);
});
