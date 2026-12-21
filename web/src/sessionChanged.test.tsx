// Packet 051 (DEC-48) AC9 and AC10: every API read carries the token of the last applied /me
// answer, and a `401 session_changed` closes the screens and reads /me again. An account change
// then runs the existing purge (AT-108, DEC-29.5). No new cross-tab logic.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test } from "vitest";

import { setSessionToken } from "./api";
import { App } from "./App";
import {
  CONTRIBUTOR,
  type Handler,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  projectSummary,
  settle,
  stubApi,
  UNREAD_COUNT,
} from "./testSupport";

const ME = CONTRIBUTOR; // csrf_token "csrf-abc"
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const ME_PATH = "GET /api/v1/me";
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const PROJECT = `GET /api/v1/projects/${PROJECT_ID}`;
const A_BOARD = () => json(board([{ ...card(1, "todo"), title: "A secret" }]));
const B_BOARD = () => json(board([{ ...card(2, "todo"), title: "B card" }]));
const SESSION_CHANGED = () =>
  json({ type: "session_changed", title: "The session changed. Read /api/v1/me again.", status: 401 }, 401);
const UNAUTHENTICATED = () => json({ type: "unauthenticated", title: "Sign-in required.", status: 401 }, 401);

function sequence(...answers: Handler[]): Handler {
  let index = 0;
  return (init) => answers[Math.min(index++, answers.length - 1)](init);
}

function tokenOf(call: Parameters<typeof fetch>): string | undefined {
  return headersOf(call)["X-PM-CSRF-Token"];
}

function onBoard(me: Handler, boardAnswers: Handler) {
  return stubApi({
    [ME_PATH]: me,
    [BOARD]: boardAnswers,
    [PROJECT]: () => json({ id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" }),
  });
}

async function refreshBoard() {
  fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
}

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

// AC9: before the first /me answer the tab holds no token, so only /me goes out. The reads after
// it carry the token of that answer. /me itself carries none.
test("before the first /me answer only /me goes out, then reads carry its token", async () => {
  setSessionToken(null);
  const held = deferred();
  const mock = onBoard(() => held.promise, A_BOARD);
  render(<App />);
  await settle();
  expect(mock.mock.calls.map(([input]) => String(input))).toEqual(["/api/v1/me"]);
  await act(async () => held.resolve(json({ ...ME, csrf_token: "csrf-first" })));
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(tokenOf(callsTo(mock, BOARD)[0])).toBe("csrf-first");
  expect(tokenOf(callsTo(mock, ME_PATH)[0])).toBeUndefined();
});

// AC10: another user behind the cookie. The board of A closes, /me is read again as background
// traffic, the purge runs, and the board of B loads with the token of B.
test("session_changed on a board read reads /me again and opens the screens of the new user", async () => {
  window.sessionStorage.setItem("draft", "A draft");
  const mock = onBoard(sequence(() => json(ME), () => json(ME_B)), sequence(A_BOARD, SESSION_CHANGED, B_BOARD));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByText("B card")).toBeTruthy();
  expect(screen.getByText("Bea Byte")).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(window.sessionStorage.length).toBe(0);
  const reads = callsTo(mock, BOARD).map(tokenOf);
  expect(reads).toEqual(["csrf-abc", "csrf-abc", "csrf-b"]);
  const meReads = callsTo(mock, ME_PATH);
  expect(meReads).toHaveLength(2);
  expect(headersOf(meReads[1])).toEqual({});
});

// AC10: the same user with a new session. The screens open again with the new token.
test("session_changed with the same user opens the board again with the new token", async () => {
  const fresh = { ...ME, csrf_token: "csrf-new" };
  const mock = onBoard(sequence(() => json(ME), () => json(fresh)), sequence(A_BOARD, SESSION_CHANGED, A_BOARD));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(3));
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(callsTo(mock, BOARD).map(tokenOf)).toEqual(["csrf-abc", "csrf-abc", "csrf-new"]);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
});

// AC10: no session behind the cookie any more. The second /me answers 401: the sign-in link.
test("session_changed followed by a 401 from /me shows the sign-in link", async () => {
  const mock = onBoard(sequence(() => json(ME), UNAUTHENTICATED), sequence(A_BOARD, SESSION_CHANGED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
});

// AC10 adversarial: the second /me read fails on the network. The app fails closed: the sign-in
// link, never the old board or an endless loading state.
test("session_changed followed by a failed /me read shows the sign-in link", async () => {
  const failed: Handler = () => Promise.reject(new TypeError("network"));
  onBoard(sequence(() => json(ME), failed), sequence(A_BOARD, SESSION_CHANGED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// AC10: a plain 401 keeps its packet 013 behaviour: the sign-in link, without a new /me read.
test("a plain 401 shows the sign-in link without a new /me read", async () => {
  const mock = onBoard(() => json(ME), sequence(A_BOARD, UNAUTHENTICATED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  await settle();
  expect(callsTo(mock, ME_PATH)).toHaveLength(1);
});

// AC10 adversarial: after session_changed, a later plain 401 does not start a second /me read.
// The App took the signal once.
test("the session_changed signal applies once", async () => {
  const mock = onBoard(
    sequence(() => json(ME), () => json(ME)),
    sequence(A_BOARD, SESSION_CHANGED, A_BOARD, UNAUTHENTICATED),
  );
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(3));
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  await settle();
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
});

// Round 2 (finding 2): an answer of an older session never decides for the current one. A held
// board read of A answers session_changed after the switch to B. A later plain 401 of B then shows
// the sign-in link, with no extra /me read.
test("an old session_changed answer, then a current plain 401, gives the sign-in link", async () => {
  const held = deferred();
  const mock = onBoard(
    sequence(() => json(ME), () => json(ME_B)),
    sequence(A_BOARD, () => held.promise, B_BOARD, UNAUTHENTICATED),
  );
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(2));
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(await screen.findByText("B card")).toBeTruthy();
  await act(async () => held.resolve(SESSION_CHANGED()));
  await settle();
  expect(screen.getByText("B card")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  await settle();
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
  expect(callsTo(mock, BOARD).map(tokenOf)).toEqual(["csrf-abc", "csrf-abc", "csrf-b", "csrf-b"]);
});

// Round 2 (finding 3): from session_changed until a /me answer applies, every /me read fails
// closed. A resume, a focus or a restore that replaces the recovery read, and then fails, shows the
// sign-in link, never "Loading." for ever. A late answer of the replaced recovery read changes
// nothing.
let visibility: DocumentVisibilityState = "visible";
Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });

function setVisibility(state: DocumentVisibilityState) {
  visibility = state;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

const REPLACEMENTS: Record<string, () => void> = {
  resume: () => {
    setVisibility("hidden");
    setVisibility("visible");
  },
  focus: () => {
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
  },
  pageshow: () => {
    const event = new Event("pageshow");
    Object.defineProperty(event, "persisted", { value: true });
    act(() => {
      window.dispatchEvent(event);
    });
  },
};

test.each(Object.keys(REPLACEMENTS))(
  "session_changed, a %s before the recovery read answers, and a failed read give the sign-in link",
  async (name) => {
    const recovery = deferred();
    const failed: Handler = () => Promise.reject(new TypeError("network"));
    const mock = onBoard(sequence(() => json(ME), () => recovery.promise, failed), sequence(A_BOARD, SESSION_CHANGED));
    render(<App />);
    expect(await screen.findByText("A secret")).toBeTruthy();
    await refreshBoard();
    await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
    REPLACEMENTS[name]();
    await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(3));
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Loading.")).toBeNull();
    // The replaced recovery read answers late with the old user. It changes nothing.
    await act(async () => recovery.resolve(json(ME)));
    await settle();
    expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("A secret")).toBeNull();
    visibility = "visible";
  },
);

// Round 3 (finding 1): the fail-closed mark is set before the purge. A resume, focus or restore
// while the Cache Storage step of the purge waits replaces the decision. When that /me read fails,
// the sign-in link shows, never "Loading." for ever. The same holds after a plain 401.
function holdCacheStorage() {
  const held = deferred();
  let calls = 0;
  const keys = () => (++calls === 1 ? held.promise.then(() => []) : Promise.resolve([]));
  Object.defineProperty(window, "caches", {
    configurable: true,
    value: { keys, delete: () => Promise.resolve(true) },
  });
  return Object.assign(held, { started: () => calls > 0 });
}

const ANSWERS: Record<string, () => Response> = { session_changed: SESSION_CHANGED, unauthenticated: UNAUTHENTICATED };

describe.each(Object.keys(ANSWERS))("a %s answer while the purge waits", (answer) => {
  afterEach(() => {
    Reflect.deleteProperty(window, "caches");
  });
  test.each(Object.keys(REPLACEMENTS))("a %s whose /me read fails gives the sign-in link", async (name) => {
    const failed: Handler = () => Promise.reject(new TypeError("network"));
    const mock = onBoard(sequence(() => json(ME), failed), sequence(A_BOARD, ANSWERS[answer]));
    render(<App />);
    expect(await screen.findByText("A secret")).toBeTruthy();
    const purge = holdCacheStorage();
    await refreshBoard();
    // Packet 073 (AC-29 rule 7): the tab renders nothing while the purge waits.
    await waitFor(() => expect(purge.started()).toBe(true));
    expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
    REPLACEMENTS[name]();
    await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    // The first purge ends late. It changes nothing.
    await act(async () => purge.resolve(new Response(null)));
    await settle();
    expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Loading.")).toBeNull();
    expect(callsTo(mock, ME_PATH)).toHaveLength(2);
    visibility = "visible";
  });
});

// Round 3 (finding 2): the same user with a new session token. A late 401 to a request of the old
// token does not end the new session: no sign-in link, the board shows a retryable failure, and
// the new token stays current.
test.each(Object.keys(ANSWERS))("a late %s answer to the old token keeps the new session", async (answer) => {
  const held = deferred();
  const fresh = { ...ME, csrf_token: "csrf-new" };
  const mock = onBoard(sequence(() => json(ME), () => json(fresh)), sequence(A_BOARD, () => held.promise, A_BOARD));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(2));
  // A resume applies the new token. The screens stay mounted and read nothing.
  REPLACEMENTS.resume();
  await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
  await waitFor(() => expect(screen.queryByText("A secret")).not.toBeNull());
  await act(async () => held.resolve(ANSWERS[answer]()));
  await settle();
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(screen.getByRole("alert").textContent).toBe("The board could not be loaded. Try Refresh.");
  await refreshBoard();
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(callsTo(mock, BOARD).map(tokenOf)).toEqual(["csrf-abc", "csrf-abc", "csrf-new"]);
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
  visibility = "visible";
});

// Round 4 (finding 1): the 401 reason belongs to the response that carried it. A superseded
// Projects load answers first, and the screen discards it. The later load answers with the other
// reason, and only that reason decides. Both orders. Packet 073 round 2: the first 401 starts the
// purge at once, but it chooses nothing (packet 051 rule restored).
const LIST = "GET /api/v1/projects?limit=200";
test.each([
  ["session_changed", "unauthenticated"],
  ["unauthenticated", "session_changed"],
])("a discarded %s answer, then a current %s answer, follows the current reason", async (first, second) => {
  window.history.replaceState(null, "", "/projects");
  const [older, newer] = [deferred(), deferred()];
  const mock = stubApi({
    [ME_PATH]: sequence(() => json(ME), () => json(ME)),
    [LIST]: sequence(() => older.promise, () => newer.promise, () => json({ items: [], total: 0, next_cursor: null })),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(2));
  await act(async () => older.resolve(ANSWERS[first]()));
  await settle();
  await act(async () => newer.resolve(ANSWERS[second]()));
  if (second === "unauthenticated") {
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    await settle();
    expect(callsTo(mock, ME_PATH)).toHaveLength(1);
  } else {
    await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
    expect(await screen.findByText("Ada Lovelace")).toBeTruthy();
  }
});

// Packet 073 round 3 (Codex finding 1, AC4, DEC-48): the Cache Storage step of the purge is held.
// The newest Projects load answers first and starts the purge. The superseded load answers last,
// during the held purge, with the other reason. After the purge, only the answer that the screen
// keeps chooses: the discarded answer that arrived last never replaces its reason.
describe("the kept answer chooses after a held purge", () => {
  afterEach(() => {
    Reflect.deleteProperty(window, "caches");
  });
  test.each([
    ["session_changed", "unauthenticated"],
    ["unauthenticated", "session_changed"],
  ])("a kept %s answer, then a discarded %s answer that arrives last", async (kept, discarded) => {
    window.history.replaceState(null, "", "/projects");
    const [older, newer] = [deferred(), deferred()];
    const mock = stubApi({
      [ME_PATH]: sequence(() => json(ME), () => json(ME)),
      [LIST]: sequence(() => older.promise, () => newer.promise, () => json({ items: [], total: 0, next_cursor: null })),
    });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
    await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(2));
    const purge = holdCacheStorage();
    await act(async () => newer.resolve(ANSWERS[kept]()));
    await waitFor(() => expect(purge.started()).toBe(true));
    await act(async () => older.resolve(ANSWERS[discarded]()));
    await settle();
    expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
    await act(async () => purge.resolve(new Response(null)));
    if (kept === "session_changed") {
      await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
      expect(await screen.findByText("Ada Lovelace")).toBeTruthy();
      await settle();
      expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
    } else {
      expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
      await settle();
      expect(callsTo(mock, ME_PATH)).toHaveLength(1);
    }
  });
});

// Packet 073 round 4 (Codex finding 1 of 2c2f674, AC4, DEC-48): the superseded `unauthenticated`
// answer reads its body while the kept `session_changed` answer reaches the screen. The sweep
// moves the body read over 0 to 15 microtasks after the purge ends, so one offset lands between
// the hand-over of the kept answer and the read of its reason. The reason travels on the kept
// answer only, so every offset gives the /me recovery and no Sign in.
describe("a superseded 401 body that resolves during the hand-over of the kept answer", () => {
  afterEach(() => {
    Reflect.deleteProperty(window, "caches");
  });
  test.each(Array.from({ length: 16 }, (_, hops) => hops))("after %i microtasks", async (hops) => {
    window.history.replaceState(null, "", "/projects");
    const [older, newer] = [deferred(), deferred()];
    const mock = stubApi({
      [ME_PATH]: sequence(() => json(ME), () => json(ME)),
      [LIST]: sequence(() => older.promise, () => newer.promise, () => json({ items: [], total: 0, next_cursor: null })),
    });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
    await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(2));
    const purge = holdCacheStorage();
    await act(async () => newer.resolve(ANSWERS.session_changed()));
    await waitFor(() => expect(purge.started()).toBe(true));
    // The body of the superseded answer resolves only after the purge ends, plus `hops` microtasks.
    const late = Object.assign(new Response(null, { status: 401 }), {
      json: async () => {
        await purge.promise;
        for (let hop = 0; hop < hops; hop += 1) {
          await Promise.resolve();
        }
        return { type: "unauthenticated" };
      },
    });
    await act(async () => older.resolve(late));
    await act(async () => purge.resolve(new Response(null)));
    await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
    expect(await screen.findByText("Ada Lovelace")).toBeTruthy();
    await settle();
    expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  });
});

// Packet 073 round 5 (Codex finding 1 of ed7c957, AC4, AC-29 rule 7): the 401 of a Projects load
// arrives, but its body stalls. The session end starts on the 401 status: the purge runs before
// the body is read. The unread count of the old session answers meanwhile and never shows. Then
// the body gives the reason, and the recovery follows it.
describe("a 401 whose body stalls", () => {
  afterEach(() => {
    Reflect.deleteProperty(window, "caches");
  });
  test.each(["session_changed", "unauthenticated"])("with a %s body", async (reason) => {
    window.history.replaceState(null, "", "/projects");
    const [count, list, body] = [deferred(), deferred(), deferred()];
    const mock = stubApi({
      [ME_PATH]: sequence(() => json(ME), () => json(ME)),
      [UNREAD_COUNT]: sequence(() => count.promise, () => json({ unread: 0 })),
      [LIST]: sequence(() => json({ items: [], total: 0, next_cursor: null }), () => list.promise, () => json({ items: [], total: 0, next_cursor: null })),
    });
    render(<App />);
    fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
    await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(2));
    window.sessionStorage.setItem("seed", "A");
    const purge = holdCacheStorage();
    const stalled = Object.assign(new Response(null, { status: 401 }), {
      json: async () => {
        await body.promise;
        return { type: reason };
      },
    });
    await act(async () => list.resolve(stalled));
    // The purge started on the status: the storage is clear while the body still stalls.
    expect(window.sessionStorage.length).toBe(0);
    expect(purge.started()).toBe(true);
    await act(async () => count.resolve(json({ unread: 7 })));
    await settle();
    expect(screen.queryByText(/7 unread/)).toBeNull();
    await act(async () => body.resolve(new Response(null)));
    await act(async () => purge.resolve(new Response(null)));
    if (reason === "session_changed") {
      await waitFor(() => expect(callsTo(mock, ME_PATH)).toHaveLength(2));
      expect(await screen.findByText("Ada Lovelace")).toBeTruthy();
      expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
    } else {
      expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
      expect(callsTo(mock, ME_PATH)).toHaveLength(1);
    }
    expect(screen.queryByText(/7 unread/)).toBeNull();
  });
});

// Packet 073 round 5 (Codex finding 2 of ed7c957, AC8): the superseded Projects load gets a 401
// and the screen discards it. The unread count of the session is still in flight, so the recovery
// waits. After the purge, the newer load answers with a new row. That answer belongs to the ended
// session, so the row never shows. The count then answers, and the fallback chooses.
test("a data answer of the ended session never shows while the recovery waits", async () => {
  window.history.replaceState(null, "", "/projects");
  const [count, older, newer] = [deferred(), deferred(), deferred()];
  const mock = stubApi({
    [ME_PATH]: sequence(() => json(ME), () => json(ME)),
    [UNREAD_COUNT]: sequence(() => count.promise, () => json({ unread: 0 })),
    [LIST]: sequence(
      () => json({ items: [], total: 0, next_cursor: null }),
      () => older.promise,
      () => newer.promise,
      () => json({ items: [], total: 0, next_cursor: null }),
    ),
  });
  render(<App />);
  const refresh = await screen.findByRole("button", { name: "Refresh" });
  fireEvent.click(refresh);
  fireEvent.click(refresh);
  await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(3));
  await act(async () => older.resolve(UNAUTHENTICATED()));
  await settle();
  const row = { ...projectSummary(), name: "Ended row" };
  await act(async () => newer.resolve(json({ items: [row], total: 1, next_cursor: null })));
  await settle();
  expect(screen.queryByText("Ended row")).toBeNull();
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  await act(async () => count.resolve(json({ unread: 7 })));
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("Ended row")).toBeNull();
  expect(screen.queryByText(/7 unread/)).toBeNull();
});
