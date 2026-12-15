// Packet 032 (RT-04, RT-05, NT-03, AC-27 rule 13, AC-29, AT-64, AT-66.4): live notifications and
// the polling fallback, in the App with a fake socket. The timing parts use fake timers, as in
// BoardLive.test.tsx: the setup runs with real timers, and a test fakes the timers before the
// interval or the window that it measures starts.
import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import type { InboxItem } from "./notificationsApi";
import { UNREAD_COUNT, callsTo, deferred, headersOf, json, page, settle, stubApi } from "./testSupport";
import { POLL_INTERVAL_MS } from "./useNotificationFeed";

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const TOPIC = `user:${ME.id}`;
const ALL = "GET /api/v1/me/notifications?state=all&limit=50";
const MARKER = "X-PM-Interaction";
type Handler = () => Response | Promise<Response>;

let server: FakeServer;
let visibility: DocumentVisibilityState = "visible";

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
  visibility = "visible";
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
});

afterEach(() => {
  vi.useRealTimers();
  cleanup();
  vi.unstubAllGlobals();
  Reflect.deleteProperty(document, "visibilityState");
  window.history.replaceState(null, "", "/");
});

function note(n: number): InboxItem {
  return {
    id: `0190e000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    kind: "assignment",
    created_at: `2026-12-10T10:${String(n).padStart(2, "0")}:00Z`,
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`, display_id: `T-${n}`, title: `Task ${n}` },
  };
}

// Answers in order. The last answer repeats.
function sequence(...answers: Handler[]): Handler {
  let index = 0;
  return () => answers[Math.min(index++, answers.length - 1)]();
}

function rows(): string[] {
  return [...document.querySelectorAll(".inbox .card-id")].map((element) => element.textContent ?? "");
}

// The App on `path`, signed in as ME, with its live connection created but not open.
async function openApp(path: string, handlers: Record<string, Handler>, me: object = ME) {
  window.history.replaceState(null, "", path);
  const mock = stubApi({ "GET /api/v1/me": () => json(me), ...handlers });
  render(<App />);
  await screen.findByText("Ada Lovelace");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  return mock;
}

// Open the last socket and confirm the user subscription.
async function goLive(): Promise<{ socket: FakeSocket; sub: string }> {
  const socket = server.last;
  socket.open();
  const sent = () => socket.sent.some((m) => m.type === "subscribe" && m.topic === TOPIC);
  await waitFor(() => expect(sent()).toBe(true));
  const sub = socket.subOf(TOPIC);
  socket.frame({ type: "subscribed", sub });
  return { socket, sub };
}

function fakeTimers() {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval"] });
}

// Advance the fake clock inside act(), so that a reload renders and its requests start.
async function advance(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

// The number of count and list reads so far, after the pending reads of the setup started.
async function tally(mock: ReturnType<typeof stubApi>) {
  await settle();
  await settle();
  return { count: callsTo(mock, UNREAD_COUNT).length, list: callsTo(mock, ALL).length };
}

function setVisibility(next: DocumentVisibilityState) {
  visibility = next;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

function noMarker(mock: ReturnType<typeof stubApi>, key: string, from = 0) {
  for (const call of callsTo(mock, key).slice(from)) {
    expect(headersOf(call)[MARKER]).toBeUndefined();
  }
}

// The server data that the stubs read now: the unread count and the rows of the first page.
function inboxServer(unread: number, items: InboxItem[]) {
  const data = { unread, items, next: null as string | null, countStatus: 200 };
  const handlers: Record<string, Handler> = {
    [UNREAD_COUNT]: () => json(data.countStatus === 200 ? { unread: data.unread } : {}, data.countStatus),
    [ALL]: () => json(page(data.items, data.next)),
  };
  return { data, handlers };
}

// AC2 (AC-21): one subscription to the own user topic, through the live client of the session
test("a Contributor subscribes once to the own user topic", async () => {
  await openApp("/nowhere", {});
  const { socket } = await goLive();
  const subscribes = socket.sent.filter((m) => m.type === "subscribe" && m.topic === TOPIC);
  expect(subscribes).toHaveLength(1);
  expect(socket.sent.filter((m) => m.type === "subscribe" && m.topic !== TOPIC)).toEqual([]);
});

// AC2 (AC-21): a Portfolio viewer has no inbox: no user subscription, no count and no poll
test("a Portfolio viewer subscribes to nothing and polls nothing", async () => {
  const mock = await openApp("/nowhere", {}, { ...ME, role: "portfolio_viewer" });
  server.last.open();
  fakeTimers();
  await advance(3 * POLL_INTERVAL_MS);
  expect(server.last.sent.filter((m) => m.type === "subscribe")).toEqual([]);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(0);
});

// AC4, AC9 (AT-64.1, AT-64.2): a frame reloads the count and the open inbox from the top, once,
// with no marker. The window starts at the first frame and does not restart
test("notifications.changed reloads the count and the open inbox once after 300 ms", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await screen.findByRole("link", { name: "Inbox (1 unread)" });
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const before = await tally(mock);
  fake.data.unread = 2;
  fake.data.items = [note(2), note(1)];
  fakeTimers();
  socket.frame({ type: "notifications.changed", sub });
  await advance(150);
  socket.frame({ type: "notifications.changed", sub });
  await advance(149);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  await advance(1000);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  vi.useRealTimers();
  await screen.findByRole("link", { name: "Inbox (2 unread)" });
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  noMarker(mock, UNREAD_COUNT);
  noMarker(mock, ALL, 1);
});

// AC4 (spec 025 section f): a Mark read in another tab publishes for the same user. The count of
// this tab goes down, and the row shows as read
test("a Mark read in another tab lowers the count and marks the row read", async () => {
  const fake = inboxServer(1, [note(1)]);
  await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await screen.findByRole("link", { name: "Inbox (1 unread)" });
  await screen.findByRole("button", { name: /^Mark read/ });
  fake.data.unread = 0;
  fake.data.items = [{ ...note(1), read: true }];
  socket.frame({ type: "notifications.changed", sub });
  await screen.findByRole("link", { name: "Inbox" });
  await waitFor(() => expect(screen.queryByRole("button", { name: /^Mark read/ })).toBeNull());
  expect(rows()).toEqual(["T-1"]);
});

// AC4 (AT-64.8, AT-64.10, DEC-45 condition 2, DEC-47.15): the purge invalidation reaches the
// connected inbox. The purged row goes after the reload. Server part:
// api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox
test("the purge invalidation removes the purged row from the open inbox", async () => {
  const fake = inboxServer(2, [note(2), note(1)]);
  await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await screen.findByRole("link", { name: "Inbox (2 unread)" });
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  // The purge deleted note 1, and the row of an unreadable task was never shown
  fake.data.unread = 1;
  fake.data.items = [note(2)];
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(rows()).toEqual(["T-2"]));
  await screen.findByRole("link", { name: "Inbox (1 unread)" });
});

// AC5 (AT-64.6, AT-64.9, RT-07): after each `subscribed`, also after a reconnect, one reload
test("subscribed reloads once, also after a reconnect", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const start = await tally(mock);
  await goLive();
  await waitFor(() => expect(callsTo(mock, ALL)).toHaveLength(start.list + 1));
  await waitFor(() => expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(start.count + 1));
  // Changes while the connection is down show after the reconnect
  server.last.serverClose(1006);
  fake.data.unread = 2;
  fake.data.items = [note(2), note(1)];
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  await screen.findByRole("link", { name: "Inbox (2 unread)" });
  const after = await tally(mock);
  expect(after).toEqual({ count: start.count + 2, list: start.list + 2 });
  noMarker(mock, UNREAD_COUNT);
  noMarker(mock, ALL, 1);
});

// AC5 (AC-29 rule 2): view.refetch reloads at once and drops the window. A row that the reload
// does not return goes
test("view.refetch reloads at once and removes the rows that the reload does not return", async () => {
  const fake = inboxServer(2, [note(2), note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  const before = await tally(mock);
  fake.data.items = [note(1)];
  fakeTimers();
  socket.frame({ type: "notifications.changed", sub });
  socket.frame({ type: "view.refetch", sub });
  await advance(0);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  // The window of the first frame was dropped: no second reload at 300 ms
  await advance(500);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  vi.useRealTimers();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
});

// AC6, AC9 (AT-64.3, AT-66.4): while the connection is down, the count and the open inbox reload
// every 60 seconds and not more often, with no marker
test("polling runs every 60 seconds while the connection is down, without the marker", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const before = await tally(mock);
  fakeTimers();
  // A live connection does not poll
  await advance(2 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  server.last.serverClose(1006);
  await advance(POLL_INTERVAL_MS - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  await advance(POLL_INTERVAL_MS - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 2);
  vi.useRealTimers();
  noMarker(mock, UNREAD_COUNT);
  noMarker(mock, ALL, 1);
});

// AC6 (AT-64.4): a new notification shows within one polling interval
test("a new notification shows at the next poll while the connection is down", async () => {
  const fake = inboxServer(0, []);
  await openApp("/inbox", fake.handlers);
  await goLive();
  await screen.findByText("No notifications.");
  fakeTimers();
  server.last.serverClose(1006);
  fake.data.unread = 1;
  fake.data.items = [note(3)];
  await advance(POLL_INTERVAL_MS);
  vi.useRealTimers();
  await waitFor(() => expect(rows()).toEqual(["T-3"]));
  await screen.findByRole("link", { name: "Inbox (1 unread)" });
});

// AC6: a closed inbox polls the count only
test("with the inbox closed, a poll reads the count only", async () => {
  const mock = await openApp("/nowhere", {});
  await goLive();
  const before = await tally(mock);
  fakeTimers();
  server.last.serverClose(1006);
  await advance(POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(0);
});

// AC6 adversarial: an `error {code: limit}` on the user topic leaves the connection open with no
// inbox delivery. It is not an access loss, and the feed polls
test("a limit error on the user topic starts polling and purges nothing", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const before = await tally(mock);
  fakeTimers();
  server.last.serverClose(1006);
  await advance(1000);
  expect(server.sockets).toHaveLength(2);
  const socket = server.last;
  socket.open();
  socket.frame({ type: "error", sub: socket.subOf(TOPIC), code: "limit" });
  expect(socket.readyState).toBe(1);
  await advance(POLL_INTERVAL_MS - 1000);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(1);
  expect(rows()).toEqual(["T-1"]);
});

// AC6 adversarial: reconnect attempts that never open do not restart the interval
test("failed reconnect attempts do not restart the polling interval", async () => {
  const mock = await openApp("/nowhere", {});
  await goLive();
  const before = await tally(mock);
  fakeTimers();
  server.last.serverClose(1006);
  // Each retry opens a socket that the server refuses at once
  for (let second = 0; second < 59; second += 1) {
    await advance(1000);
    const socket = server.last;
    if (socket.readyState === 0) {
      socket.serverClose(1006);
    }
  }
  expect(server.sockets.length).toBeGreaterThan(2);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  await advance(1000);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// AC7 (NT-03): a hidden page does not poll. When it shows again, one reload at once, and the
// interval starts again
test("a hidden page does not poll, and a reload runs when it shows again", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const before = await tally(mock);
  fakeTimers();
  server.last.serverClose(1006);
  setVisibility("hidden");
  await advance(5 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
  setVisibility("visible");
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  await advance(POLL_INTERVAL_MS - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
});

// AC7 (AT-64.5): when the connection returns, polling stops, and live delivery runs again
test("polling stops when the feed is live again", async () => {
  const mock = await openApp("/nowhere", {});
  await goLive();
  server.last.serverClose(1006);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  const { socket, sub } = await goLive();
  const before = await tally(mock);
  fakeTimers();
  await advance(3 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  socket.frame({ type: "notifications.changed", sub });
  await advance(300);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// AC8 (AT-64.13, DEC-45 condition 1): a late notification below the loaded cutoff shows after
// the reload. The reload starts from the top
test("a late notification below the cutoff shows after a live reload", async () => {
  const fake = inboxServer(2, [note(3), note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-1"]));
  fake.data.items = [note(3), note(2), note(1)];
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-2", "T-1"]));
  // Every list read starts from the top: no cursor
  expect(mock.mock.calls.some(([input]) => String(input).includes("cursor="))).toBe(false);
});

// AC8 adversarial (AT-64.7): a reload whose pages overlap shows each notification once
test("a reload whose pages overlap shows no row twice", async () => {
  const NEXT = `${ALL}&cursor=c1`;
  const fake = inboxServer(2, [note(2), note(1)]);
  const mock = await openApp("/inbox", {
    ...fake.handlers,
    // A late row moved the rows down: the second page holds note 3 again
    [NEXT]: () => json(page([note(3), note(2), note(1)])),
  });
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  fake.data.items = [note(3)];
  fake.data.next = "c1";
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-2", "T-1"]));
  expect(callsTo(mock, NEXT)).toHaveLength(1);
  noMarker(mock, NEXT);
});

// AC10 (AC-29): subscription.closed on the user topic clears the count and the rows at once and
// reads /me again. After /me answers, the feed subscribes again
test.each([
  ["subscription.closed", (sub: string) => ({ type: "subscription.closed", sub, reason: "access" })],
  ["the not_found error", (sub: string) => ({ type: "error", sub, code: "not_found" })],
])("%s clears the count and the rows and reads /me", async (_name, closing) => {
  const me = deferred();
  const fake = inboxServer(2, [note(2), note(1)]);
  const mock = await openApp("/inbox", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
  });
  const { socket, sub } = await goLive();
  await screen.findByRole("link", { name: "Inbox (2 unread)" });
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  socket.frame(closing(sub));
  expect(rows()).toEqual([]);
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
  expect(screen.getByText("The inbox is not available for your role.")).toBeTruthy();
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  const subscribes = () => socket.sent.filter((m) => m.type === "subscribe" && m.topic === TOPIC);
  expect(subscribes()).toHaveLength(1);
  me.resolve(json(ME));
  await waitFor(() => expect(subscribes()).toHaveLength(2));
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
});

// AC10 (DEC-48): a 401 of a poll takes the session-end path. No feed request goes out after it
test("a 401 of a poll ends the session and stops the feed", async () => {
  const fake = inboxServer(0, []);
  const mock = await openApp("/nowhere", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => new Response("{}", { status: 401 })),
  });
  await goLive();
  const before = await tally(mock);
  fake.data.countStatus = 401;
  fakeTimers();
  server.last.serverClose(1006);
  await advance(POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  vi.useRealTimers();
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  fakeTimers();
  await advance(3 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// AC10 (packet 029): a 4001 close takes the session-end path. No feed request goes out after it
test("a 4001 close ends the session and stops the feed", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => new Response("{}", { status: 401 })),
  });
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  server.last.serverClose(4001);
  expect(rows()).toEqual([]);
  await screen.findByRole("link", { name: "Sign in" });
  const before = await tally(mock);
  fakeTimers();
  await advance(3 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
});

// AC3 adversarial: a frame of the sub of an old connection reloads nothing
test("a frame of the sub of an old connection reloads nothing", async () => {
  const mock = await openApp("/nowhere", {});
  const first = await goLive();
  first.socket.serverClose(1006);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  const second = await goLive();
  expect(second.sub).not.toBe(first.sub);
  const before = await tally(mock);
  fakeTimers();
  second.socket.frame({ type: "notifications.changed", sub: first.sub });
  await advance(1000);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
});

// AC2: a denied inbox (a 403 of the count, packet 031 round 4) closes the open subscription with
// `unsubscribe` and polls nothing until /me answers
test("a denied inbox unsubscribes and polls nothing", async () => {
  const me = deferred();
  const fake = inboxServer(0, []);
  const mock = await openApp("/nowhere", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
  });
  const { socket, sub } = await goLive();
  await settle();
  fake.data.countStatus = 403;
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(socket.sent).toContainEqual({ type: "unsubscribe", sub }));
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  const before = await tally(mock);
  fakeTimers();
  socket.serverClose(1006);
  await advance(3 * POLL_INTERVAL_MS);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
});
