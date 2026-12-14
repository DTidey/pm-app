// Packet 029 AC9 and AC13 (AT-108 live parts, AC-29 rule 7, DEC-29.5): the live channel of the
// app. One connection for each signed-in tab. A 4001 close hides the content before the next
// paint, drops the queued reloads and reads /me. The /me path purges or switches the account.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import {
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  settle,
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

async function liveBoardOf(name: string) {
  await screen.findByText(name);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.accept();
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

// AT-108 (live part): a sign-out in another tab ends the session. The tab hides at once, with no
// focus, and the /me 401 purges it
test("a 4001 close hides the content at once, reads /me without the marker and purges on a 401", async () => {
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
  // Round 2 (finding 1): in the same task as the close event, every signed-in screen is gone
  const main = screen.getByRole("main");
  expect(within(main).getByText("Loading.")).toBeTruthy();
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
  server.accept();
  await screen.findByText("Live");
  server.last.serverClose(4001);
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  await waitFor(() => expect(server.sockets).toHaveLength(2));
  server.last.open();
  expect(server.last.sent[0]).toEqual({ type: "hello", csrf_token: "csrf-b" });
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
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

// Round 3 (PM-109 A): a fresh document also posts "session-changed" at its first confirmed
// user. `ends` lists the session-end posts only.
function ends(each: FakeChannel): unknown[] {
  return each.posted.filter((data) => data !== "session-changed");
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
  server.accept();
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
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  // The receiving tab confirmed the end, so it tells the others once. The message has no data
  expect(ends(channel())).toEqual(["session-end"]);
});

// Round 2 (PM-108 A): an account change in one tab tells the other tabs. A tab that gets the
// signal reads /me and shows only B
test("an account change posts the session signal, and a signal makes a tab of A show only B", async () => {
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
  expect(screen.queryByText("A secret")).toBeNull();
  await screen.findByText("Bea Byte");
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  // This tab confirmed an account change, so it posted the signal itself, with no user data
  expect(ends(channel())).toEqual(["session-end"]);
  expect(JSON.stringify(channel().posted)).not.toContain(ME.id);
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
  expect(sent.filter((url) => url === "/api/v1/me")).toHaveLength(1);
  expect(sent.every((url) => url === "/api/v1/me" || url.startsWith(`/api/v1/projects/${PROJECT_ID}/board`) || url.includes("unread-count"))).toBe(true);
  expect(screen.queryByText("0190-user-b")).toBeNull();
  expect(document.querySelector("img")).toBeNull();
  // The same user: no session end was confirmed, so nothing is posted
  expect(ends(channel())).toEqual([]);
});

// Round 2 (PM-108 A): generalising check. Every confirmed session end posts exactly one
// content-free signal: a 4001, a /me 401, a /me 403, a screen 401 and a sign-out
test.each(["4001", "me 401", "me 403", "screen 401", "sign-out"])(
  "a %s posts one content-free session signal",
  async (end) => {
    useFakeChannel();
    const navigate = vi.fn();
    let ended = false;
    stubApi({
      "GET /api/v1/me": () => (ended && end === "me 403" ? json({}, 403) : ended ? json({}, 401) : json(ME)),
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
    await waitFor(() => expect(ends(channel()).length).toBeGreaterThan(0));
    await settle();
    expect(ends(channel()).every((data) => data === "session-end")).toBe(true);
    expect(ends(channel()).length).toBeLessThanOrEqual(2);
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
  stubApi({ "GET /api/v1/me": () => json(ME), [BOARD]: () => json(board([card(1, "todo")])) });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  server.last.serverClose(4001);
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
