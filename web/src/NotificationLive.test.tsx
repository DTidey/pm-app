// Packet 032 (RT-04, RT-05, NT-03, AC-27 rule 13, AC-29, AT-64, AT-66.4): live notifications and
// the polling fallback, in the App with a fake socket. The timing parts use fake timers, as in
// BoardLive.test.tsx: the setup runs with real timers, and a test fakes the timers before the
// interval or the window that it measures starts.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import { INBOX_PAGE_SIZE, type InboxItem } from "./notificationsApi";
import { UNREAD_COUNT, callsTo, deferred, headersOf, json, page, settle, stubApi } from "./testSupport";

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const TOPIC = `user:${ME.id}`;
// Round 3: the 60 seconds of RT-04 and DEC-45.7, independent of the production constant.
const MINUTE = 60_000;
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
  // Packet 053: the app's live client draws its reconnect delay with Math.random. At 0 the first
  // reconnect waits 1 second, the time that these tests step the fake clock by.
  vi.spyOn(Math, "random").mockReturnValue(0);
  visibility = "visible";
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
});

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
  cleanup();
  vi.unstubAllGlobals();
  Reflect.deleteProperty(document, "visibilityState");
  window.history.replaceState(null, "", "/");
});

function note(n: number): InboxItem {
  return {
    id: `0190e000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    kind: "assignment",
    to_state: null,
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
  // Round 2: Date too, because the feed counts 60 seconds from its last reload.
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "Date"] });
}

// Round 2: let fetch answers and React work run without a move of the fake clock. `setImmediate`
// is not faked, so each turn lets the body reads of the stub answers go on.
const immediate = (globalThis as unknown as { setImmediate: (callback: () => void) => void }).setImmediate;

async function flushIO(turns = 20) {
  for (let turn = 0; turn < turns; turn += 1) {
    await act(async () => {
      await new Promise<void>((resolve) => immediate(resolve));
    });
  }
}

// Round 2: a quick hide and show is a resume. /me answers at once, so the indicator hides and shows
// again, and the polling timer starts again on the fake clock, whatever the polling rule.
async function resumeOnFakeClock() {
  setVisibility("hidden");
  setVisibility("visible");
  await flushIO();
  await advance(0);
  expect(screen.queryByText("Loading.")).toBeNull();
}

// Round 2: a reload at a known time of the fake clock. `view.refetch` reloads at once, so the
// polling rule counts its 60 seconds from here.
async function mark(mock: ReturnType<typeof stubApi>, socket: FakeSocket, sub: string) {
  socket.frame({ type: "view.refetch", sub });
  await advance(0);
  return { count: callsTo(mock, UNREAD_COUNT).length, list: callsTo(mock, ALL).length };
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
  await advance(3 * MINUTE);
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

// AC5 (AT-64.6, AT-64.9, RT-07): after each `subscribed`, also after a reconnect, one reload.
// Round 2: the timers are fake from before the disconnect, so a polling timer that survives the
// reconnect makes the case fail
test("subscribed reloads once, also after a reconnect", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const start = await tally(mock);
  await goLive();
  await waitFor(() => expect(callsTo(mock, ALL)).toHaveLength(start.list + 1));
  await waitFor(() => expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(start.count + 1));
  fakeTimers();
  server.last.serverClose(1006);
  // Changes while the connection is down show after the reconnect
  fake.data.unread = 2;
  fake.data.items = [note(2), note(1)];
  await advance(1000);
  expect(server.sockets).toHaveLength(2);
  const socket = server.last;
  socket.open();
  socket.frame({ type: "subscribed", sub: socket.subOf(TOPIC) });
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(start.count + 2);
  expect(callsTo(mock, ALL)).toHaveLength(start.list + 2);
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(start.count + 2);
  expect(callsTo(mock, ALL)).toHaveLength(start.list + 2);
  vi.useRealTimers();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  await screen.findByRole("link", { name: "Inbox (2 unread)" });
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

// AC6, AC9 (AT-64.3, AT-66.4): while the connection is not open, the count and the open inbox
// reload every 60 seconds after the last reload, and not more often, with no marker
test("polling runs every 60 seconds while the connection is not open, without the marker", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  await advance(MINUTE - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  await advance(MINUTE - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 2);
  vi.useRealTimers();
  noMarker(mock, UNREAD_COUNT);
  noMarker(mock, ALL, 1);
});

// AC6 (round 2): a live connection does not poll. A drop more than 60 seconds after the last
// reload reloads at once
test("a drop long after the last reload reloads at once, and a live connection never polls", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  await advance(2 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  socket.serverClose(1006);
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(MINUTE - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
});

// Generalising check (round 2): a live reload counts as the last reload. After a drop, the next
// poll comes 60 seconds after that reload, not 60 seconds after the reload before it
test("the next poll counts from the last live reload", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  await advance(30_000);
  socket.frame({ type: "notifications.changed", sub });
  await advance(300);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(10_000);
  socket.serverClose(1006);
  // The frame reload ran at 30.3 seconds. The poll comes at 90.3 seconds
  await advance(MINUTE - 10_001);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
});

// AC6 (AT-64.4): a new notification shows within one polling interval
test("a new notification shows at the next poll while the connection is not open", async () => {
  const fake = inboxServer(0, []);
  await openApp("/inbox", fake.handlers);
  await goLive();
  await screen.findByText("No notifications.");
  fakeTimers();
  server.last.serverClose(1006);
  fake.data.unread = 1;
  fake.data.items = [note(3)];
  await advance(MINUTE);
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
  await advance(MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(0);
});

// AC6 (round 2, spec 025 section f): an open connection is the live input, also while the user
// subscription waits for `subscribed`. The poll timer runs on the fake clock from the drop, and
// the reconnect opens a socket whose subscription stays pending. No poll in that gap
test("no poll while the connection is open and the subscription is pending", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  await resumeOnFakeClock();
  socket.serverClose(1006);
  await advance(1000);
  const next = server.last;
  expect(next).not.toBe(socket);
  next.open();
  expect(next.sent.some((m) => m.type === "subscribe" && m.topic === TOPIC)).toBe(true);
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
});

// AC6 (round 2): a refused user subscription (`error {code: limit}`) on an open connection is a
// gap of spec 025. No poll, and nothing is purged
test("a refused subscription on an open connection polls nothing and purges nothing", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  fakeTimers();
  const before = await mark(mock, socket, sub);
  await resumeOnFakeClock();
  const meReads = callsTo(mock, "GET /api/v1/me").length;
  socket.serverClose(1006);
  await advance(1000);
  const next = server.last;
  next.open();
  next.frame({ type: "error", sub: next.subOf(TOPIC), code: "limit" });
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
  // No access denial: no further /me read
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(meReads);
  expect(rows()).toEqual(["T-1"]);
});

// AC6 adversarial (round 2): attempts that open and close every second flip the connection state
// many times. The polls stay at least 60 seconds apart
test("open and close flips of the connection keep the polls 60 seconds apart", async () => {
  const times: number[] = [];
  const mock = await openApp("/nowhere", {
    [UNREAD_COUNT]: () => {
      times.push(Date.now());
      return json({ unread: 0 });
    },
  });
  const { socket, sub } = await goLive();
  fakeTimers();
  await mark(mock, socket, sub);
  times.length = 0;
  socket.serverClose(1006);
  for (let second = 0; second < 200; second += 1) {
    await advance(1000);
    const next = server.last;
    if (next.readyState === 0) {
      next.open();
      next.serverClose(1006);
    }
  }
  expect(server.sockets.length).toBeGreaterThan(3);
  expect(times.length).toBeGreaterThanOrEqual(2);
  expect(times.length).toBeLessThanOrEqual(3);
  for (let index = 1; index < times.length; index += 1) {
    expect(times[index] - times[index - 1]).toBeGreaterThanOrEqual(MINUTE);
  }
});

// AC7 (NT-03): a hidden page does not poll. When it shows again more than 60 seconds after the
// last reload, one reload runs at once, and the next one 60 seconds later
test("a hidden page does not poll, and a late return reloads at once", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  setVisibility("hidden");
  await advance(5 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
  // The return is a resume: the indicator shows again when /me answers, at this fake time
  setVisibility("visible");
  await flushIO();
  await advance(0);
  expect(screen.queryByText("Loading.")).toBeNull();
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  expect(callsTo(mock, ALL)).toHaveLength(before.list + 1);
  await advance(MINUTE - 1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
});

// AC7 (round 2, RT-04 "at most every 60 seconds"): a quick hide and show just after a poll runs
// no extra reload. The next poll comes 60 seconds after the last one
test("a quick hide and show after a poll does not bring the next poll forward", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  await advance(MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(5_000);
  setVisibility("hidden");
  await advance(2_000);
  setVisibility("visible");
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(MINUTE - 7_001);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  await advance(1);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 2);
});

// AC6, AC7 (round 2, spec 025 section f): a resume hides the inbox indicator until /me answers.
// No poll while it is hidden. A late /me answer shows it, and the overdue poll runs at once
test("a resume with a pending /me polls nothing until /me answers", async () => {
  const me = deferred();
  const mock = await openApp("/nowhere", {
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
  });
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  setVisibility("hidden");
  await advance(2 * MINUTE);
  setVisibility("visible");
  await advance(0);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(screen.getByRole("link", { name: "Inbox", hidden: true })).toBeTruthy();
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  me.resolve(json(ME));
  await flushIO();
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// AC6, AC7 (round 2): a failed /me read of a resume keeps the indicator hidden. No poll then
test("a failed /me read of a resume keeps the indicator hidden and polls nothing", async () => {
  const mock = await openApp("/nowhere", {
    "GET /api/v1/me": sequence(() => json(ME), () => json({}, 503)),
  });
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  setVisibility("hidden");
  await advance(1000);
  setVisibility("visible");
  await flushIO();
  await advance(0);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(screen.getByText("Loading.")).toBeTruthy();
  await advance(5 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
});

// Round 4 (finding 5): the tab hides, and the poll comes due before the App hears of it. The timer
// checks the tab again when it fires and sends nothing. When the tab shows again, the overdue poll
// runs at once
test("a poll that comes due in a hidden tab sends nothing", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  // No visibilitychange event yet: the effect still runs its timer
  visibility = "hidden";
  await advance(MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  setVisibility("hidden");
  await resumeOnFakeClock();
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// Round 5: open or close a fake socket inside an act() that also moves the fake clock. React
// applies the state changes only when the act() ends, so a timer in between sees the client state
// before React does.
function rawOpen(socket: FakeSocket) {
  socket.readyState = 1;
  socket.onopen?.(new Event("open"));
}

function rawClose(socket: FakeSocket) {
  socket.readyState = 3;
  socket.onclose?.(new CloseEvent("close", { code: 1006 }));
}

// Round 5 (finding 1): the socket opens at the poll time and closes again before React updates.
// The fire-time check skips that poll, but the timer is set again, so the poll runs a moment later
test("a poll skipped by the fire-time check runs once the socket is down again", async () => {
  const mock = await openApp("/nowhere", {});
  const { socket, sub } = await goLive();
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  await advance(1000);
  const next = server.last;
  expect(next).not.toBe(socket);
  await advance(MINUTE - 1001);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  await act(async () => {
    rawOpen(next);
    await vi.advanceTimersByTimeAsync(1);
    rawClose(next);
  });
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  await advance(MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// Round 5 (finding 2): the poll fires while the socket is down, and the socket opens before the
// count and the inbox start their requests. They check the guard of the poll and send nothing
test("a poll sends nothing when the socket opens before its requests start", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", fake.handlers);
  const { socket, sub } = await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  fakeTimers();
  const before = await mark(mock, socket, sub);
  socket.serverClose(1006);
  await advance(1000);
  const next = server.last;
  await advance(MINUTE - 1001);
  await act(async () => {
    await vi.advanceTimersByTimeAsync(1);
    rawOpen(next);
  });
  await advance(0);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
  expect(callsTo(mock, ALL)).toHaveLength(before.list);
});

// AC7 (AT-64.5): when the connection returns, polling stops, and live delivery runs again
test("polling stops when the connection is open again", async () => {
  const mock = await openApp("/nowhere", {});
  await goLive();
  server.last.serverClose(1006);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  const { socket, sub } = await goLive();
  const before = await tally(mock);
  fakeTimers();
  await advance(3 * MINUTE);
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

// Round 3: a paging inbox server of the real page size. `rows` is the whole list, newest first. A
// cursor `at:<id>` reads after that row, as the server anchors a cursor on a row ID.
function pagingServer(list: InboxItem[]) {
  const data = { rows: list };
  const answer = (after: string | null) => {
    const start = after === null ? 0 : data.rows.findIndex((item) => item.id === after) + 1;
    const items = data.rows.slice(start, start + INBOX_PAGE_SIZE);
    const more = start + INBOX_PAGE_SIZE < data.rows.length;
    return json(page(items, more ? `at:${items.at(-1)?.id}` : null, data.rows.length));
  };
  const handlers = new Proxy({} as Record<string, Handler>, {
    get: (_target, key) => {
      if (key === ALL) {
        return () => answer(null);
      }
      const prefix = `${ALL}&cursor=`;
      if (typeof key === "string" && key.startsWith(prefix)) {
        const cursor = decodeURIComponent(key.slice(prefix.length));
        return cursor.startsWith("at:") ? () => answer(cursor.slice(3)) : undefined;
      }
      return key === UNREAD_COUNT ? () => json({ unread: 0 }) : undefined;
    },
  });
  return { data, handlers };
}

function listReads(mock: ReturnType<typeof stubApi>): number {
  return mock.mock.calls.filter(([input]) => String(input).startsWith("/api/v1/me/notifications?")).length;
}

const range = (from: number, count: number) => Array.from({ length: count }, (_, index) => note(from + index));

// Open the inbox with 50 shown rows of a longer list, go live, and let the subscribed reload run.
// That first refresh learns the first row after the shown range.
// Round 4: the load also reads the row after the page (2 list requests). `beforeLive` runs after
// that, before the first refresh.
async function longInbox(list: InboxItem[], beforeLive: (server: ReturnType<typeof pagingServer>) => void = () => undefined) {
  const server = pagingServer(list);
  const mock = stubApi({ "GET /api/v1/me": () => json(ME) });
  mock.mockImplementation(async (input, init) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    const handler = key === "GET /api/v1/me" ? () => json(ME) : server.handlers[key];
    if (handler === undefined) {
      throw new Error(`unexpected request: ${key}`);
    }
    return handler();
  });
  window.history.replaceState(null, "", "/inbox");
  render(<App />);
  await screen.findByText("Ada Lovelace");
  await waitFor(() => expect(rows()).toHaveLength(INBOX_PAGE_SIZE));
  await waitFor(() => expect(listReads(mock)).toBe(2));
  await settle();
  beforeLive(server);
  const live = await goLive();
  await waitFor(() => expect(listReads(mock)).toBe(4));
  await settle();
  return { server, mock, ...live };
}

// AC8 (round 4, finding 1, AT-64.13): 50 shown rows, then 60 newer rows (more than one page) and a
// late row just below the old bottom row. The refresh reads with no page cap until it reaches the
// saved row after the range, and the late row shows once. The saved row stays for Load more
test("a late row below the old bottom row shows after 60 newer rows", async () => {
  const { server, mock, socket, sub } = await longInbox([...range(100, 50), ...range(200, 60)]);
  expect(rows()).toEqual(range(100, 50).map((item) => item.task.display_id));
  server.data.rows = [...range(300, 60), ...range(100, 50), note(1), ...range(200, 60)];
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(rows()).toHaveLength(111));
  expect(rows().filter((id) => id === "T-1")).toHaveLength(1);
  expect(rows().at(-1)).toBe("T-1");
  expect(rows()).not.toContain("T-200");
  expect(listReads(mock)).toBe(7);
  // Load more after the refresh: no gap and no repeated row
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toHaveLength(160));
  expect(rows().slice(110, 113)).toEqual(["T-1", "T-200", "T-201"]);
  expect(new Set(rows()).size).toBe(160);
});

// AC8 (round 4, finding 2): a late row commits just below the old bottom row before the first
// refresh. The load saved the row after the range, so the late row shows and never becomes the
// saved row: a second late row next to it shows too
test("a late row before the first refresh shows, and so does the next one", async () => {
  const { server, socket, sub } = await longInbox([...range(100, 50), ...range(200, 60)], (paging) => {
    paging.data.rows = [...range(100, 50), note(1), ...range(200, 60)];
  });
  await waitFor(() => expect(rows()).toHaveLength(51));
  expect(rows().at(-1)).toBe("T-1");
  server.data.rows = [...range(100, 50), note(1), note(2), ...range(200, 60)];
  socket.frame({ type: "notifications.changed", sub });
  await waitFor(() => expect(rows()).toHaveLength(52));
  expect(rows().slice(-2)).toEqual(["T-1", "T-2"]);
  expect(rows()).not.toContain("T-200");
});

// AC6, AC8 (round 3): refreshes of an unchanged inbox show the same rows and send the same number
// of list requests each time. Load more then shows the next rows with no gap and no repeat
test("refreshes of an unchanged long inbox keep the rows and the request count", async () => {
  const { mock, socket, sub } = await longInbox([...range(100, 50), ...range(200, 60)]);
  const shown = rows();
  for (let refresh = 1; refresh <= 3; refresh += 1) {
    socket.frame({ type: "notifications.changed", sub });
    await waitFor(() => expect(listReads(mock)).toBe(4 + 2 * refresh));
    await settle();
    expect(rows()).toEqual(shown);
  }
  await settle();
  expect(listReads(mock)).toBe(10);
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toHaveLength(100));
  expect(rows()).toEqual([...range(100, 50), ...range(200, 50)].map((item) => item.task.display_id));
});

// Generalising check (round 3): Mark read on a long inbox keeps the user range. Its follow-up
// refresh sends the same number of list requests as a live refresh
test("Mark read on a long inbox keeps the range and the request count", async () => {
  const { mock } = await longInbox([...range(100, 50), ...range(200, 60)]);
  const shown = rows();
  mock.mockImplementationOnce(async () => new Response(null, { status: 204 }));
  fireEvent.click(screen.getAllByRole("button", { name: /^Mark read/ })[0]);
  await waitFor(() => expect(listReads(mock)).toBe(6));
  await settle();
  expect(rows()).toEqual(shown);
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

// AC10 (DEC-48, packet 051 AC10): a 401 of a poll takes the session-end path. `session_changed`
// reads /me again. `unauthenticated` shows the sign-in link with no new /me read. No feed request
// goes out after either
test.each([
  ["unauthenticated", "unauthenticated", 1],
  ["session_changed", "session_changed", 2],
])("a 401 %s of a poll ends the session and stops the feed", async (_name, type, meReads) => {
  const fake = inboxServer(0, []);
  const mock = await openApp("/nowhere", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => json({ type: "unauthenticated", status: 401 }, 401)),
  });
  await goLive();
  const before = await tally(mock);
  const count = mock.getMockImplementation();
  mock.mockImplementation(async (input, init) =>
    `${init?.method ?? "GET"} ${String(input)}` === UNREAD_COUNT
      ? json({ type, status: 401 }, 401)
      : (count as typeof fetch)(input, init),
  );
  fakeTimers();
  server.last.serverClose(1006);
  await advance(MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
  vi.useRealTimers();
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  await settle();
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(meReads);
  fakeTimers();
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count + 1);
});

// AC10 (packet 029): a 4001 close takes the session-end path and reads /me again. No feed request
// goes out after it
test("a 4001 close ends the session and stops the feed", async () => {
  const fake = inboxServer(1, [note(1)]);
  const mock = await openApp("/inbox", {
    ...fake.handlers,
    "GET /api/v1/me": sequence(() => json(ME), () => json({ type: "unauthenticated", status: 401 }, 401)),
  });
  await goLive();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  server.last.serverClose(4001);
  // Packet 073 (AC-29 rule 7): the rows go right after the purge.
  await act(async () => undefined);
  expect(rows()).toEqual([]);
  await screen.findByRole("link", { name: "Sign in" });
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  const before = await tally(mock);
  fakeTimers();
  await advance(3 * MINUTE);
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
  await advance(3 * MINUTE);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before.count);
});
