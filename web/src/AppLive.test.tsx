// Packet 029 AC9 and AC13 (AT-108 live parts, AC-29 rule 7, DEC-29.5): the live channel of the
// app. One connection for each signed-in tab. A 4001 close hides the content before the next
// paint, drops the queued reloads and reads /me. The /me path purges or switches the account.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import {
  PEOPLE_READ,
  PROJECT_ID,
  PROJECT_READ,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  settle,
  projectSummary,
  stubApi,
} from "./testSupport";

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project-board:${PROJECT_ID}`;
const MARKER = "X-PM-Interaction";

let server: FakeServer;

beforeEach(() => {
  server = new FakeServer();
  const sockets = server;
  class BrowserSocket extends FakeSocket {
    constructor(url: string, protocol: string) {
      super(url, protocol);
      sockets.sockets.push(this);
    }
  }
  vi.stubGlobal("WebSocket", BrowserSocket);
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

// Answers in order. The last answer repeats.
function sequence(...answers: (() => Response | Promise<Response>)[]) {
  let index = 0;
  return () => answers[Math.min(index++, answers.length - 1)]();
}

// Open the connection and confirm the board subscription. Under load, the board can subscribe
// after the open. `accept()` then confirms nothing, so this waits for that subscribe and confirms it
async function acceptBoard() {
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  const socket = server.accept();
  const sent = () => socket.sent.some((message) => message.type === "subscribe" && message.topic === TOPIC);
  if (!sent()) {
    await waitFor(() => expect(sent()).toBe(true));
    socket.frame({ type: "subscribed", sub: socket.subOf(TOPIC) });
  }
}

async function liveBoardOf(name: string) {
  await screen.findByText(name);
  await screen.findByText("T-1");
  await acceptBoard();
  await screen.findByText("Live");
}

test("a signed-in tab opens one live connection with the CSRF token of its session", async () => {
  stubApi({ "GET /api/v1/me": () => json(ME), [BOARD]: () => json(board([card(1, "todo")])) });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  expect(server.sockets).toHaveLength(1);
  expect(server.last.url).toBe(`ws://${window.location.host}/api/v1/live`);
  expect(server.last.sent[0]).toEqual({ type: "hello", csrf_token: "csrf-abc" });
  expect(server.last.sent[1]).toMatchObject({ type: "subscribe", topic: TOPIC });
});

test("no session, no live connection", async () => {
  stubApi({ "GET /api/v1/me": () => new Response("{}", { status: 401 }) });
  render(<App />);
  await screen.findByRole("link", { name: "Sign in" });
  await settle();
  expect(server.sockets).toHaveLength(0);
});

// AT-108 (live part): a sign-out in another tab ends the session. The tab hides right after the
// purge, with no focus, and the /me 401 purges it
test("a 4001 close hides the content after the purge, reads /me without the marker and purges on a 401", async () => {
  const me = deferred();
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  window.localStorage.setItem("seed", "A");
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", window.location.pathname);
  server.last.serverClose(4001);
  // Round 2 (finding 1): every signed-in screen is gone before /me answers. Packet 073 (AC-29
  // rule 7): right after the purge, not in the same task as the close event.
  await waitFor(() => expect(within(screen.getByRole("main")).getByText("Loading.")).toBeTruthy());
  const main = screen.getByRole("main");
  expect(within(main).queryByText("Ada Lovelace")).toBeNull();
  expect(within(main).queryByText("T-1")).toBeNull();
  expect(main.querySelector(".user-bar")).toBeNull();
  // Round 3 (finding 3): /me follows the purge of the browser state
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(window.localStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  // No reconnect after the session end, and no board read after it
  await settle();
  expect(server.sockets).toHaveLength(1);
  expect(callsTo(mock, BOARD)).toHaveLength(2);
});

// AT-108 (live part): a sign-in of B in another tab ends the session of A. The tab shows only B,
// with no focus, and B gets a new connection with the CSRF token of B
test("a 4001 close after a sign-in of B shows only B and opens a new connection for B", async () => {
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(
      () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
      () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
      () => json(board([card(2, "todo")])),
    ),
  });
  render(<App />);
  await screen.findByText("Ada Lovelace");
  await screen.findByText("A secret");
  await acceptBoard();
  await screen.findByText("Live");
  server.last.serverClose(4001);
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  await waitFor(() => expect(server.sockets).toHaveLength(2));
  server.last.open();
  expect(server.last.sent[0]).toEqual({ type: "hello", csrf_token: "csrf-b" });
  // The 4001 adds a /me read to the first one
  expect(callsTo(mock, "GET /api/v1/me").length).toBeGreaterThanOrEqual(2);
});

// A refused handshake has one form: the client asks for a /me check. A valid session stays
test("a close before the open checks the session with /me, and a valid session stays signed in", async () => {
  const mock = stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.last.serverClose(1006);
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  await settle();
  expect(screen.getByText("T-1")).toBeTruthy();
  expect(screen.getByText("Reconnecting.", { exact: false })).toBeTruthy();
});

test("a refused handshake of an ended session purges the tab through the /me 401", async () => {
  stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => new Response("{}", { status: 401 })),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.last.serverClose(1006);
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("T-1")).toBeNull();
});

test("a sign-out in this tab closes the live connection", async () => {
  const navigate = vi.fn();
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
    "POST /auth/logout": () => new Response(null, { status: 204 }),
  });
  render(<App navigate={navigate} />);
  await liveBoardOf("Ada Lovelace");
  const socket = server.last;
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  expect(socket.closedBy).toBe(1000);
  // A 4001 that arrives after the sign-out changes nothing
  act(() => socket.onclose?.(new CloseEvent("close", { code: 4001 })));
  await settle();
  expect(server.sockets).toHaveLength(1);
});

// ---- Round 2 of packet 029 (Codex review of 6c49699) ----

// A fake BroadcastChannel: `deliver` is a message from another tab, `posted` what this tab sent.
class FakeChannel {
  static channels: FakeChannel[] = [];
  readonly posted: unknown[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  onmessageerror: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(data: unknown): void {
    this.posted.push(data);
  }
  close(): void {
    this.closed = true;
  }
  deliver(data: unknown): void {
    act(() => {
      this.onmessage?.(new MessageEvent("message", { data }));
    });
  }
}

function channel(): FakeChannel {
  const open = FakeChannel.channels.filter((each) => !each.closed);
  expect(open).toHaveLength(1);
  expect(open[0].name).toBe("pm-session");
  return open[0];
}

function useFakeChannel() {
  FakeChannel.channels = [];
  vi.stubGlobal("BroadcastChannel", FakeChannel);
}

// Round 2 (finding 1): a 4001 closes the request gate of the old screen at once. A queued board
// read never goes out, a late answer of the old board applies nothing, and a same-user /me
// mounts a fresh board with fresh data only
test("a 4001 stops a queued board read, and a same-user /me shows only a fresh board", async () => {
  const focusLoad = deferred();
  const me = deferred();
  let boards = 0;
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
    [BOARD]: () => {
      boards += 1;
      if (boards <= 2) {
        return json(board([{ ...card(1, "todo"), title: "Old board" }]));
      }
      return boards === 3 ? focusLoad.promise : json(board([{ ...card(2, "todo"), title: "Fresh board" }]));
    },
  });
  render(<App />);
  await screen.findByText("Old board");
  await acceptBoard();
  await screen.findByText("Live");
  await waitFor(() => expect(boards).toBe(2));
  act(() => {
    window.dispatchEvent(new Event("focus")); // a held board read
  });
  await waitFor(() => expect(boards).toBe(3));
  // A second focus queues another board read behind the held one. The focus /me answers first
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  me.resolve(json(ME));
  await settle();
  const later = deferred();
  const sameUser = { ...ME, csrf_token: "csrf-new" };
  mock.mockImplementation(async (input, init) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    if (key === "GET /api/v1/me") {
      return later.promise.then(() => json(sameUser)); // one answer for each read
    }
    if (key === BOARD) {
      boards += 1;
      return json(board([{ ...card(2, "todo"), title: "Fresh board" }]));
    }
    return json({ unread: 0 });
  });
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  server.last.serverClose(4001);
  // Packet 073: the board goes right after the purge.
  await act(async () => undefined);
  expect(screen.queryByText("Old board")).toBeNull();
  // The held read answers, and the queued read never goes out while /me waits
  await act(async () => focusLoad.resolve(json(board([{ ...card(1, "todo"), title: "Old board" }]))));
  await settle();
  expect(boards).toBe(3);
  expect(screen.queryByText("Old board")).toBeNull();
  later.resolve(new Response());
  await screen.findByText("Fresh board");
  expect(screen.queryByText("Old board")).toBeNull();
});

// Round 2 (finding 1): generalising check. On every screen, a 4001 stops every request of the
// old screen until /me answers. A window focus during the wait sends nothing but /me
test.each([`/projects/${PROJECT_ID}`, "/projects", "/my-tasks", "/inbox", "/search", `/tasks/0190c000-0000-7000-8000-000000000001`])(
  "after a 4001 on %s, no screen request goes out before /me answers",
  async (path) => {
    window.history.replaceState(null, "", path);
    const me = deferred();
    let meReads = 0;
    const calls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        calls.push(url);
        if (url === "/api/v1/me") {
          meReads += 1;
          return meReads === 1 ? json(ME) : me.promise;
        }
        return new Response("{}", { status: 500 });
      }),
    );
    render(<App />);
    await screen.findByText("Ada Lovelace");
    await waitFor(() => expect(server.sockets).toHaveLength(1));
    await settle();
    server.last.serverClose(4001);
    const from = calls.length;
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
    await settle();
    expect(calls.slice(from).every((url) => url === "/api/v1/me")).toBe(true);
    me.resolve(new Response("{}", { status: 401 }));
    await screen.findByRole("link", { name: "Sign in" });
  },
);

// Round 2 (PM-108 A): a tab that waits after a 4003 eviction has no socket. The sign-out of a
// sibling tab reaches it through the session signal. It purges at once and reads /me
test("a tab that waits after a 4003 purges at once on the session signal of a sibling", async () => {
  useFakeChannel();
  const me = deferred();
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
    [BOARD]: () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  server.last.serverClose(4003);
  await screen.findByText(/^Reconnecting/);
  channel().deliver("session-end");
  // Packet 073: the screens go right after the purge, before /me answers.
  await act(async () => undefined);
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  // Round 7 (DEC-48): the session-end path of packet 051 purges, then reads /me
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  // A receiving tab does not post again, so signals never chain between tabs
  expect(channel().posted).toEqual([]);
});

// Round 2 (PM-108 A): an account change in one tab tells the other tabs. A tab that gets the
// signal reads /me and shows only B
test("a session signal makes a tab of A read /me and show only B", async () => {
  useFakeChannel();
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(
      () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
      () => json(board([card(2, "todo")])),
    ),
  });
  render(<App />);
  await screen.findByText("A secret");
  // The signal of another tab: this tab reads /me and switches
  channel().deliver("session-end");
  await act(async () => undefined);
  expect(screen.queryByText("A secret")).toBeNull();
  await screen.findByText("Bea Byte");
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  // Round 7: a receiving tab does not post again
  expect(channel().posted).toEqual([]);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
});

// Round 2 (PM-108 A): a receiver never trusts the content. A malformed or crafted message only
// starts the purge and the /me read. The same user then gets a fresh screen
test.each([
  ["a crafted object", { type: "session-end", user: "0190-user-b", html: "<img src=x>" }],
  ["malformed text", "{not json"],
  ["a number", 42],
])("%s only starts the purge and the /me read", async (_name, data) => {
  useFakeChannel();
  const mock = stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  const before = mock.mock.calls.length;
  channel().deliver(data);
  await screen.findByText("T-1");
  const sent = mock.mock.calls.slice(before).map(([input]) => String(input));
  // The signal starts with one /me read. Only the reads of the fresh screens follow it
  expect(sent[0]).toBe("/api/v1/me");
  // Packet 099 round 2: the fresh board also reads the project owner for the "Project fields" control
  expect(sent.every((url) => url === "/api/v1/me" || url.startsWith(`/api/v1/projects/${PROJECT_ID}/board`) || url === `/api/v1/projects/${PROJECT_ID}` || url.includes("unread-count"))).toBe(true);
  expect(screen.queryByText("0190-user-b")).toBeNull();
  expect(document.querySelector("img")).toBeNull();
  // The same user: no session end was confirmed, so nothing is posted
  expect(channel().posted).toEqual([]);
});

// Round 2 (PM-108 A): generalising check. Every confirmed session end posts exactly one
// content-free signal: a 4001, a screen 401 and a sign-out
test.each(["4001", "screen 401", "sign-out"])(
  "a %s posts one content-free session signal",
  async (end) => {
    useFakeChannel();
    const navigate = vi.fn();
    let ended = false;
    stubApi({
      "GET /api/v1/me": () => (ended ? json({}, 401) : json(ME)),
      [BOARD]: () => (ended && end === "screen 401" ? json({}, 401) : json(board([card(1, "todo")]))),
      "POST /auth/logout": () => new Response(null, { status: 204 }),
    });
    render(<App navigate={navigate} />);
    await liveBoardOf("Ada Lovelace");
    ended = true;
    if (end === "4001") {
      server.last.serverClose(4001);
    } else if (end === "sign-out") {
      fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    } else if (end === "screen 401") {
      fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
    } else {
      act(() => {
        window.dispatchEvent(new Event("focus"));
      });
    }
    await waitFor(() => expect(channel().posted.length).toBeGreaterThan(0));
    await settle();
    expect(channel().posted.every((data) => data === "session-end")).toBe(true);
    expect(channel().posted.length).toBeLessThanOrEqual(2);
  },
);

// Round 2 (PM-108 A): a signed-out tab ignores the signal, and a browser without
// BroadcastChannel keeps the old behaviour
test("a signed-out tab ignores the signal", async () => {
  useFakeChannel();
  const mock = stubApi({ "GET /api/v1/me": () => new Response("{}", { status: 401 }) });
  render(<App />);
  await screen.findByRole("link", { name: "Sign in" });
  channel().deliver("session-end");
  await settle();
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(1);
});

test("without BroadcastChannel the app works and posts nothing", async () => {
  vi.stubGlobal("BroadcastChannel", undefined);
  // Packet 073: the second /me waits, so the check sees the hide before the same user returns.
  const me = deferred();
  stubApi({ "GET /api/v1/me": sequence(() => json(ME), () => me.promise), [BOARD]: () => json(board([card(1, "todo")])) });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  server.last.serverClose(4001);
  await act(async () => undefined);
  expect(screen.queryByText("T-1")).toBeNull();
});

// Round 2: Chromium evicts a cached page when its channel receives a message. The channel
// closes at pagehide and opens again when the page comes back from the back-forward cache
test("pagehide closes the session channel, and a restore opens a new one", async () => {
  useFakeChannel();
  stubApi({ "GET /api/v1/me": () => json(ME), [BOARD]: () => json(board([card(1, "todo")])) });
  render(<App />);
  await screen.findByText("T-1");
  const first = channel();
  act(() => {
    window.dispatchEvent(new PageTransitionEvent("pagehide", { persisted: true }));
  });
  expect(first.closed).toBe(true);
  expect(FakeChannel.channels.filter((each) => !each.closed)).toHaveLength(0);
  act(() => {
    window.dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }));
  });
  await screen.findByText("T-1");
  expect(channel()).not.toBe(first);
});

// ---- Round 3 of packet 029 (Codex review of 36eeaf3) ----

const COLUMN_TODO = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=50`;
const COLUMN_BLOCKED = `GET /api/v1/projects/${PROJECT_ID}/board/columns/blocked?done=recent&limit=50`;
const TEAMS = "GET /api/v1/teams?limit=200";
const TEAM_PAGE = () =>
  json({ items: [{ id: "0190b000-0000-7000-8000-000000000001", name: "Platform", retired: false, description: null }], total: 1, next_cursor: null });

// Round 3 (findings 1, 2, 3 and 5): generalising check of the common root cause. Each kind of
// change meets each kind of queued or held unit of the board. A held column read blocks the
// queue. Then a column reload, a live full load and a create wait behind it, queued or held by a
// drag. After the change, the column reload and the live load never go out. The create goes out
// only after a socket close, because a socket close ends no session and no access.
const CHANGES = ["socket close", "purge", "4001", "401", "sign-out"] as const;
test.each(CHANGES.flatMap((change) => [[change, "queued"], [change, "held by a drag"]]))(
  "a %s drops the stale board units that are %s",
  async (change, mode) => {
    const navigate = vi.fn();
    const blocker = deferred();
    const counts = { board: 0, blocked: 0, create: 0 };
    // After a socket close the session is still A. Every other change ends it
    const afterwards = () => (change === "socket close" ? json(ME) : new Response("{}", { status: 401 }));
    stubApi({
      "GET /api/v1/me": sequence(() => json(ME), afterwards),
      [BOARD]: () => {
        counts.board += 1;
        return json(board([card(1, "todo"), card(2, "todo")]));
      },
      [COLUMN_TODO]: () => blocker.promise,
      [COLUMN_BLOCKED]: () => {
        counts.blocked += 1;
        return json({ status: "blocked", items: [], total: 0, next_cursor: null, done_window: null });
      },
      [PROJECT_READ]: () => json(projectSummary()),
      [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
      [TEAMS]: TEAM_PAGE,
      "POST /api/v1/tasks": () => {
        counts.create += 1;
        return json({ display_id: "T-9" }, 201);
      },
      "POST /auth/logout": () => new Response(null, { status: 204 }),
    });
    render(<App navigate={navigate} />);
    await liveBoardOf("Ada Lovelace");
    const sub = server.last.subOf(TOPIC);
    fireEvent.click(screen.getByRole("button", { name: "Create task" }));
    await screen.findByRole("option", { name: "Platform" });
    fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Queued create" } });
    // The blocker: a held column read
    server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
    await waitFor(() => expect(callsTo(vi.mocked(fetch), COLUMN_TODO)).toHaveLength(1));
    const card1 = () => screen.queryByText("T-1")?.closest("li") ?? null;
    if (mode === "held by a drag") {
      fireEvent.dragStart(card1() as HTMLElement, {
        dataTransfer: { setData: vi.fn(), effectAllowed: "", types: ["application/x-pm-card"] },
      });
    }
    server.last.frame({ type: "column.changed", sub, column: "blocked", change: "order" });
    await act(async () => new Promise((resolve) => setTimeout(resolve, 400)));
    server.last.frame({ type: "subscribed", sub }); // a live full load
    fireEvent.click(screen.getByRole("button", { name: "Create" }));
    const boardsBefore = counts.board;
    if (change === "socket close") {
      server.last.serverClose(1012);
    } else if (change === "purge") {
      server.last.frame({ type: "subscription.closed", sub, reason: "access" });
    } else if (change === "4001") {
      server.last.serverClose(4001);
    } else if (change === "sign-out") {
      fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
      await waitFor(() => expect(navigate).toHaveBeenCalled());
    }
    if (change === "401") {
      await act(async () => blocker.resolve(json({}, 401)));
    } else {
      await act(async () =>
        blocker.resolve(json({ status: "todo", items: [], total: 0, next_cursor: null, done_window: null })),
      );
    }
    if (card1() !== null && mode === "held by a drag") {
      fireEvent.dragEnd(card1() as HTMLElement);
    }
    await act(async () => new Promise((resolve) => setTimeout(resolve, 300)));
    expect(counts.blocked, "the column reload").toBe(0);
    // The purge loads the board once. The create after a socket close loads it once
    const own = change === "purge" || change === "socket close" ? 1 : 0;
    expect(counts.board - boardsBefore, "the live full load").toBe(own);
    expect(counts.create, "the create").toBe(change === "socket close" ? 1 : 0);
  },
);

// Round 3 (finding 3): a 4001 confirmed for the same user. The search memory, the history state
// and the storage of the old session go, and the new screen gets no old search term.
// Packet 073 round 4 (Codex finding 2 of 2c2f674): also when a focus /me of the same user replaces
// the 4001 recovery while the Cache Storage step of the purge waits.
test.each(["the /me recovery", "a focus /me during the held purge"])(
  "after a 4001 and the same user through %s, the search memory and the browser state are gone",
  async (path) => {
    window.history.replaceState(null, "", "/search");
    const search = "GET /api/v1/search?q=budget&limit=50";
    stubApi({
      "GET /api/v1/me": sequence(() => json(ME), () => json({ ...ME, csrf_token: "csrf-new" })),
      [search]: () => json({ items: [], total: 0, next_cursor: null }),
    });
    const held = deferred();
    if (path !== "the /me recovery") {
      vi.stubGlobal("caches", { keys: () => held.promise.then(() => []), delete: async () => true });
    }
    render(<App />);
    await screen.findByText("Ada Lovelace");
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "budget" } });
    fireEvent.click(screen.getByRole("button", { name: "Search", exact: true } as never));
    await waitFor(() => expect(screen.getByRole("searchbox")).toHaveProperty("value", "budget"));
    window.localStorage.setItem("seed", "A");
    window.sessionStorage.setItem("seed", "A");
    window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", window.location.pathname);
    await waitFor(() => expect(server.sockets).toHaveLength(1));
    server.accept();
    server.last.serverClose(4001);
    if (path !== "the /me recovery") {
      // The purge waits for its Cache Storage step. A focus sends /me, which replaces the recovery.
      act(() => {
        window.dispatchEvent(new Event("focus"));
      });
      await settle();
      expect(screen.getByRole("searchbox")).toHaveProperty("value", "budget");
      await act(async () => held.resolve(new Response(null)));
    }
    await waitFor(() => expect(server.sockets).toHaveLength(2));
    await screen.findByText("Ada Lovelace");
    expect(screen.getByRole("searchbox")).toHaveProperty("value", "");
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
    expect(window.history.state).toBeNull();
  },
);

// Round 3 (finding 3): a late 401 of the unmounted board after a same-user 4001 does not end the
// new session. The epoch advanced, and the gate of the old board closed
test("a late 401 of the old board after a same-user 4001 leaves the new session signed in", async () => {
  const late = deferred();
  let boards = 0;
  stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => json({ ...ME, csrf_token: "csrf-new" })),
    [BOARD]: () => {
      boards += 1;
      return boards === 3 ? late.promise : json(board([card(boards, "todo")]));
    },
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  act(() => {
    window.dispatchEvent(new Event("focus")); // the third board read waits
  });
  await waitFor(() => expect(boards).toBe(3));
  server.last.serverClose(4001);
  await waitFor(() => expect(boards).toBe(4)); // the new board of the same user
  await act(async () => late.resolve(json({}, 401)));
  await settle();
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
});

// ---- Round 4 of packet 029 (Codex review of d8838dd, David, PM-113 A) ----

// ---- Round 5 of packet 029 (Codex review of 3df2f47, David, PM-114 A) ----

// ---- Round 6 of packet 029 (Codex review of e4cf9ca, David, PM-115 A) ----

// Round 6 (blocker 2), kept in round 7: a 401 of a screen request is a session end at once, also
// after an eviction. The purge runs when the /me read is held and when it fails, and the create
// form with its project notes goes
test.each(["held", "failing"])("a screen 401 after an eviction purges at once when the /me read is %s", async (mode) => {
  const navigate = vi.fn();
  const held = deferred();
  let expired = false;
  stubApi({
    "GET /api/v1/me": () => {
      if (!expired) {
        return json(ME);
      }
      return mode === "held" ? held.promise : Promise.reject(new TypeError("Failed to fetch"));
    },
    [BOARD]: () => (expired ? json({}, 401) : json(board([card(1, "todo")]))),
    [PROJECT_READ]: () => json(projectSummary("restricted")),
    [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App navigate={navigate} />);
  await liveBoardOf("Ada Lovelace");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByText(/Project owner/);
  server.last.serverClose(4003);
  await screen.findByText(/^Reconnecting/);
  expired = true;
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText(/Project owner/)).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByText("Website relaunch")).toBeNull();
});

// ---- Round 7 of packet 029 (DEC-48, David, PM-117 A) ----

const SESSION_CHANGED = () => json({ type: "session_changed", status: 401 }, 401);

// Round 7 (DEC-48): B signed in from another tab, so the server answers each read of this tab of
// A with 401 session_changed. A board read and a live column reload both get it. The board purges
// at once and the tab reads /me. The answer of B runs the account-change purge: no data of A stays
test.each(["board read", "live column reload"])(
  "a %s with 401 session_changed purges the board, and /me of B runs the account-change purge",
  async (kind) => {
    let changed = false;
    const mock = stubApi({
      "GET /api/v1/me": () => json(changed ? ME_B : ME),
      // As the server of DEC-48: a read with the token of A gets session_changed after the switch
      [BOARD]: (init) => {
        const token = (init?.headers as Record<string, string> | undefined)?.["X-PM-CSRF-Token"];
        if (token === ME_B.csrf_token) {
          return json(board([{ ...card(2, "todo"), title: "B card" }]));
        }
        return changed ? SESSION_CHANGED() : json(board([{ ...card(1, "todo"), title: "A secret" }]));
      },
      [`GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=50`]: SESSION_CHANGED,
    });
    let mixed = false;
    const observer = new MutationObserver(() => {
      const text = document.body.textContent ?? "";
      mixed ||= text.includes("Bea Byte") && text.includes("A secret");
    });
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    render(<App />);
    await liveBoardOf("Ada Lovelace");
    window.localStorage.setItem("seed", "A");
    changed = true; // B signs in elsewhere
    if (kind === "board read") {
      fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
    } else {
      server.last.frame({ type: "column.changed", sub: server.last.subOf(TOPIC), column: "todo", change: "order" });
    }
    await waitFor(() => expect(screen.queryByText("A secret")).toBeNull());
    await waitFor(() => expect(callsTo(mock, "GET /api/v1/me").length).toBeGreaterThanOrEqual(2));
    await screen.findByText("Bea Byte");
    await screen.findByText("B card");
    observer.disconnect();
    expect(mixed, "a frame with B and the data of A").toBe(false);
    expect(screen.queryByText("Ada Lovelace")).toBeNull();
    expect(window.localStorage.length).toBe(0);
  },
);

// ---- Round 8 of packet 029 (Codex review of d20eeb2) ----

// Round 8 (finding 1, AC16, AC17): a live column reload is in flight when the socket closes, so
// its unit is stale. Its answer 401 session_changed still ends the session: the board purges and
// the tab reads /me
test("a held live column reload that answers 401 session_changed after a socket close purges the board", async () => {
  const held = deferred();
  let changed = false;
  const mock = stubApi({
    "GET /api/v1/me": () => json(changed ? ME_B : ME),
    [BOARD]: () => json(board([{ ...card(1, "todo"), title: changed ? "B card" : "A secret" }])),
    [COLUMN_TODO]: () => held.promise,
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  server.last.frame({ type: "column.changed", sub: server.last.subOf(TOPIC), column: "todo", change: "order" });
  await waitFor(() => expect(callsTo(mock, COLUMN_TODO)).toHaveLength(1)); // held
  server.last.serverClose(1012);
  await screen.findByText(/^Reconnecting/);
  changed = true; // B signs in elsewhere
  await act(async () => held.resolve(SESSION_CHANGED()));
  await waitFor(() => expect(screen.queryByText("A secret")).toBeNull());
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me").length).toBeGreaterThanOrEqual(2));
  await screen.findByText("Bea Byte");
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// Round 8 (generalising check of finding 1): a Create in flight when a purge starts a new access
// generation. Its answer 401 session_changed still ends the session
test("a create that answers 401 session_changed after a purge ends the session", async () => {
  const held = deferred();
  let changed = false;
  const mock = stubApi({
    "GET /api/v1/me": () => json(changed ? ME_B : ME),
    [BOARD]: (init) => {
      const token = (init?.headers as Record<string, string> | undefined)?.["X-PM-CSRF-Token"];
      if (token === ME_B.csrf_token) {
        return json(board([{ ...card(2, "todo"), title: "B card" }]));
      }
      // Only the create answer tells this tab of the switch
      return json(board([{ ...card(1, "todo"), title: "A secret" }]));
    },
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => held.promise,
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Held create" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(mock, "POST /api/v1/tasks")).toHaveLength(1)); // held
  changed = true; // B signs in elsewhere
  server.last.frame({ type: "view.refetch", sub: server.last.subOf(TOPIC) });
  await act(async () => held.resolve(SESSION_CHANGED()));
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me").length).toBeGreaterThanOrEqual(2));
  await screen.findByText("Bea Byte");
  await screen.findByText("B card");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// Round 8 (finding 2, AC2): after a close before the first valid frame, the next retry waits for
// the /me answer. A wake event and the retry delay open no socket while /me is held
test("after a close before the first valid frame, no socket opens until /me answers", async () => {
  // Packet 053: at 0 the retry after the /me answer waits 1 second, inside the 3-second wait below.
  vi.spyOn(Math, "random").mockReturnValue(0);
  const held = deferred();
  let reads = 0;
  stubApi({
    "GET /api/v1/me": () => (++reads === 2 ? held.promise : json(ME)),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.last.serverClose(1006);
  await waitFor(() => expect(reads).toBe(2)); // held
  await act(async () => new Promise((resolve) => setTimeout(resolve, 1_300)));
  act(() => {
    window.dispatchEvent(new Event("online"));
  });
  await act(async () => new Promise((resolve) => setTimeout(resolve, 100)));
  expect(server.sockets).toHaveLength(1);
  await act(async () => held.resolve(json(ME)));
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3_000 });
}, 20000); // packet 058: about 3 seconds of real waits, far under its own limit

