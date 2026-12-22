// Packet 029 AC1, AC2 and AC9: the live client rules, with a fake socket and fake timers.
import { type Mock, afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  FIRST_RETRY_CEILING_MS,
  LiveClient,
  type LiveOptions,
  MAX_RETRY_MS,
  MIN_RETRY_MS,
  type SubscriptionHandlers,
  WATCHDOG_MS,
  retryDelay,
} from "./live";
import { FakeServer } from "./liveTestSupport";
import { freezeSession, onSessionFreeze, sessionFrozen, thawSession } from "./sessionFreeze";

const TOPIC = "project-board:0190a000-0000-7000-8000-000000000001";
const URL = "wss://pm.localhost:8443/api/v1/live";

let server: FakeServer;
let client: LiveClient;
let options: { onSessionEnded: Mock<() => void>; onCheckSession: Mock<() => void> };

interface Handlers extends SubscriptionHandlers {
  frame: Mock<SubscriptionHandlers["frame"]>;
  subscribed: Mock<SubscriptionHandlers["subscribed"]>;
  closed: Mock<SubscriptionHandlers["closed"]>;
  refetch: Mock<SubscriptionHandlers["refetch"]>;
  reset: Mock<SubscriptionHandlers["reset"]>;
}

function handlers(): Handlers {
  return {
    frame: vi.fn(),
    subscribed: vi.fn(),
    closed: vi.fn(),
    refetch: vi.fn(),
    reset: vi.fn(),
  };
}

function start(random = () => 0, extra: Partial<LiveOptions> = {}) {
  server = new FakeServer();
  options = { onSessionEnded: vi.fn<() => void>(), onCheckSession: vi.fn<() => void>() };
  client = new LiveClient({
    csrfToken: "csrf-abc",
    url: URL,
    socket: server.factory,
    random,
    ...options,
    ...extra,
  });
  client.start();
}

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  client.dispose();
  vi.useRealTimers();
});

test("the client opens the live address with the subprotocol, sends hello first, then one subscribe each", () => {
  start();
  const board = handlers();
  const other = handlers();
  client.subscribe(TOPIC, board);
  client.subscribe("project-board:other", other);
  expect(server.sockets).toHaveLength(1);
  expect(server.last.url).toBe(URL);
  expect(server.last.url).not.toContain("csrf");
  expect(server.last.protocol).toBe("pm.live.v1");
  server.last.open();
  expect(server.last.sent).toEqual([
    { type: "hello", csrf_token: "csrf-abc" },
    { type: "subscribe", sub: "s1", topic: TOPIC },
    { type: "subscribe", sub: "s2", topic: "project-board:other" },
  ]);
  expect(client.state).toBe("open");
});

test("the live address follows the page scheme and host, with no token", async () => {
  const { liveUrl } = await import("./live");
  expect(liveUrl({ protocol: "https:", host: "pm.localhost:8443" } as Location)).toBe(URL);
  expect(liveUrl({ protocol: "http:", host: "localhost:5173" } as Location)).toBe(
    "ws://localhost:5173/api/v1/live",
  );
  start();
});

test("a subscribe on an open connection goes out at once, and the server answers drive the handlers", () => {
  start();
  server.last.open();
  const board = handlers();
  const live = client.subscribe(TOPIC, board);
  expect(server.last.sent.at(-1)).toEqual({ type: "subscribe", sub: "s1", topic: TOPIC });
  expect(live.confirmed).toBe(false);
  server.last.frame({ type: "subscribed", sub: "s1" });
  expect(live.confirmed).toBe(true);
  expect(board.subscribed).toHaveBeenCalledTimes(1);
  const frame = { type: "column.changed", sub: "s1", column: "todo", change: "order" };
  server.last.frame(frame);
  expect(board.frame).toHaveBeenCalledWith(frame);
  server.last.frame({ type: "view.refetch", sub: "s1" });
  expect(board.refetch).toHaveBeenCalledTimes(1);
});

test("an unknown sub, an unknown frame type, a heartbeat and malformed JSON change nothing", () => {
  start();
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.accept();
  board.subscribed.mockClear();
  server.last.frame({ type: "column.changed", sub: "s99", column: "todo", change: "order" });
  // Packets 030 and 032 know `task.changed` and `notifications.changed`. `comment.changed` is not
  // a frame of Increment 2.
  server.last.frame({ type: "comment.changed", sub: "s1" });
  server.last.frame({ type: "heartbeat" });
  server.last.frame("{not json");
  server.last.frame("[1, 2]");
  server.last.frame({ sub: "s1" });
  for (const handler of Object.values(board)) {
    expect(handler).not.toHaveBeenCalled();
  }
});

test("subscription.closed closes the subscription. Renew subscribes again with a new sub, and the old sub is dead", () => {
  start();
  const board = handlers();
  const live = client.subscribe(TOPIC, board);
  server.accept();
  server.last.frame({ type: "subscription.closed", sub: "s1", reason: "access" });
  expect(board.closed).toHaveBeenCalledWith("access");
  expect(live.confirmed).toBe(false);
  live.renew();
  expect(server.last.sent.at(-1)).toEqual({ type: "subscribe", sub: "s2", topic: TOPIC });
  server.last.frame({ type: "column.changed", sub: "s1", column: "todo", change: "order" });
  expect(board.frame).not.toHaveBeenCalled();
});

test("error closes the subscription with the kind error", () => {
  start();
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.last.open();
  server.last.frame({ type: "error", sub: "s1", code: "not_found" });
  // Packet 030 round 2: the code goes to the handler as a second argument
  expect(board.closed).toHaveBeenCalledWith("error", "not_found");
});

// Packet 030 round 2: an error frame without a string code passes no code
test("an error without a string code passes no code", () => {
  start();
  const page = handlers();
  client.subscribe(TOPIC, page);
  server.last.open();
  server.last.frame({ type: "error", sub: "s1", code: 7 });
  expect(page.closed).toHaveBeenCalledWith("error", undefined);
});

test("close() of a subscription sends unsubscribe", () => {
  start();
  const live = client.subscribe(TOPIC, handlers());
  server.accept();
  live.close();
  expect(server.last.sent.at(-1)).toEqual({ type: "unsubscribe", sub: "s1" });
});

test("after a close the client reconnects with backoff, and subscribes again with new sub IDs", () => {
  start(() => 0);
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.accept();
  server.last.serverClose(1012);
  expect(board.reset).toHaveBeenCalledWith(false);
  expect(client.state).toBe("waiting");
  vi.advanceTimersByTime(999);
  expect(server.sockets).toHaveLength(1);
  vi.advanceTimersByTime(1);
  expect(server.sockets).toHaveLength(2);
  server.last.open();
  expect(server.last.sent).toEqual([
    { type: "hello", csrf_token: "csrf-abc" },
    { type: "subscribe", sub: "s2", topic: TOPIC },
  ]);
  expect(options.onCheckSession).not.toHaveBeenCalled();
});

// Packet 053 AC3: with `random` at its top, each wait is the ceiling: 5 seconds, doubled each time
test("the backoff ceiling doubles from 5 to 30 seconds, and the first valid frame resets it", async () => {
  start(() => 1);
  const waits: number[] = [];
  for (let attempt = 0; attempt < 7; attempt++) {
    server.last.open();
    server.last.serverClose(1006);
    const before = server.sockets.length;
    let waited = 0;
    while (server.sockets.length === before) {
      await vi.advanceTimersByTimeAsync(100);
      waited += 100;
    }
    waits.push(waited);
  }
  expect(waits).toEqual([5000, 10000, 20000, 30000, 30000, 30000, 30000]);
  expect(options.onCheckSession).toHaveBeenCalledTimes(7);
  server.last.open();
  server.last.frame({ type: "heartbeat" });
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(4999);
  expect(server.sockets).toHaveLength(8);
  await vi.advanceTimersByTimeAsync(1);
  expect(server.sockets).toHaveLength(9);
});

// Packet 053 AC1: before, every first retry waited exactly 1 second, so a herd came back together
test("the first retry delay covers the whole window from 1 to 5 seconds", () => {
  expect(FIRST_RETRY_CEILING_MS).toBe(5000);
  expect(retryDelay(0, () => 0)).toBe(1000);
  expect(retryDelay(0, () => 0.25)).toBe(2000);
  expect(retryDelay(0, () => 0.5)).toBe(3000);
  expect(retryDelay(0, () => 1)).toBe(5000);
  const draws = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.999];
  const delays = draws.map((value) => retryDelay(0, () => value));
  expect(new Set(delays).size).toBe(draws.length);
  expect(Math.min(...delays)).toBe(1000);
  expect(Math.max(...delays)).toBeGreaterThan(4990);
  start();
});

// Packet 053 AC2: full jitter. The floor stays 1 second, the ceiling doubles up to 30 seconds
test("retryDelay stays from 1 second to the doubled ceiling, at most 30 seconds", () => {
  const ceilings: number[] = [];
  for (let attempt = 0; attempt < 12; attempt++) {
    const ceiling = Math.min(MAX_RETRY_MS, FIRST_RETRY_CEILING_MS * 2 ** attempt);
    ceilings.push(retryDelay(attempt, () => 1));
    for (const random of [0, 0.25, 0.5, 0.999]) {
      const delay = retryDelay(attempt, () => random);
      expect(delay).toBeGreaterThanOrEqual(MIN_RETRY_MS);
      expect(delay).toBeLessThanOrEqual(ceiling);
    }
  }
  expect(ceilings.slice(0, 5)).toEqual([5000, 10000, 20000, 30000, 30000]);
  // Adversarial: a huge attempt number stays at 30 seconds, never Infinity or NaN
  expect(retryDelay(5000, () => 0.999)).toBeLessThanOrEqual(MAX_RETRY_MS);
  expect(retryDelay(5000, () => 0)).toBe(MIN_RETRY_MS);
  start();
});

// Packet 053 AC3: the client waits the drawn delay, here 3 seconds, before the first reconnect
test("the first reconnect waits the drawn delay, not 1 second", async () => {
  start(() => 0.5);
  client.subscribe(TOPIC, handlers());
  server.accept();
  server.last.serverClose(1012);
  await vi.advanceTimersByTimeAsync(2999);
  expect(server.sockets).toHaveLength(1);
  await vi.advanceTimersByTimeAsync(1);
  expect(server.sockets).toHaveLength(2);
  expect(options.onCheckSession).not.toHaveBeenCalled();
});

test("a visibility change to visible and an online event end a reconnect wait at once", async () => {
  start(() => 1);
  server.accept();
  server.last.frame({ type: "heartbeat" });
  server.last.serverClose(1006);
  expect(server.sockets).toHaveLength(1);
  window.dispatchEvent(new Event("online"));
  expect(server.sockets).toHaveLength(2);
  server.last.open();
  server.last.frame({ type: "heartbeat" });
  server.last.serverClose(1006);
  document.dispatchEvent(new Event("visibilitychange"));
  expect(server.sockets).toHaveLength(3);
});

test("60 seconds without a frame close the socket and start a reconnect", () => {
  start(() => 0);
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.accept();
  vi.advanceTimersByTime(WATCHDOG_MS - 1);
  server.last.frame({ type: "heartbeat" });
  vi.advanceTimersByTime(WATCHDOG_MS - 1);
  expect(server.last.closedBy).toBeNull();
  vi.advanceTimersByTime(1);
  expect(server.last.closedBy).toBe(4000);
  expect(board.reset).toHaveBeenCalledWith(false);
  vi.advanceTimersByTime(1000);
  expect(server.sockets).toHaveLength(2);
});

test("a 4003 close reconnects only at the next visibility change, not on a timer", () => {
  start(() => 0);
  server.accept();
  server.last.serverClose(4003);
  vi.advanceTimersByTime(5 * 60_000);
  expect(server.sockets).toHaveLength(1);
  expect(client.state).toBe("waiting");
  document.dispatchEvent(new Event("visibilitychange"));
  expect(server.sockets).toHaveLength(2);
});

test("a close before the open asks for a session check, then reconnects with backoff", async () => {
  start(() => 0);
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(0);
  expect(options.onCheckSession).toHaveBeenCalledTimes(1);
  await vi.advanceTimersByTimeAsync(1000);
  expect(server.sockets).toHaveLength(2);
});

// Round 2 (finding 2): a close after the open but before the first valid frame. A tab with the
// cookie of B and the CSRF token of A gets 1008 after the open. Every such close checks /me, and
// the next retry waits for the answer
test.each([1006, 1008, 1011, 1012, 4002])(
  "a %i close before the first valid frame checks /me, and the retry waits for the answer",
  async (code) => {
    let answer: () => void = () => undefined;
    start(() => 0, {
      onCheckSession: () => {
        options.onCheckSession();
        return new Promise<void>((resolve) => (answer = resolve));
      },
    });
    server.last.open();
    server.last.serverClose(code);
    await vi.advanceTimersByTimeAsync(5000);
    expect(options.onCheckSession).toHaveBeenCalledTimes(1);
    expect(server.sockets).toHaveLength(1); // no retry before /me answers
    answer();
    await vi.advanceTimersByTimeAsync(1000);
    expect(server.sockets).toHaveLength(2);
  },
);

test.each([1006, 1008, 1011, 1012, 4002])(
  "a %i close after a valid frame retries without a /me check",
  async (code) => {
    start(() => 0);
    server.last.open();
    server.last.frame({ type: "heartbeat" });
    server.last.serverClose(code);
    await vi.advanceTimersByTimeAsync(1000);
    expect(options.onCheckSession).not.toHaveBeenCalled();
    expect(server.sockets).toHaveLength(2);
  },
);

// Packet 030 AC6: `task.changed` of an open sub goes to the frame handler, and it is a valid frame
test("a task.changed frame of an open sub reaches the frame handler", () => {
  start();
  const page = handlers();
  client.subscribe("task:t1", page);
  server.accept();
  const frame = { type: "task.changed", sub: "s1", task_id: "t1", change: "detail" };
  server.last.frame(frame);
  expect(page.frame).toHaveBeenCalledWith(frame);
  server.last.frame({ ...frame, sub: "s2" });
  expect(page.frame).toHaveBeenCalledTimes(1);
});

// Packet 032 AC3 (AC-27 rule 13): `notifications.changed` of an open sub reaches the frame handler.
// A frame of an unknown sub changes nothing
test("a notifications.changed frame of an open sub reaches the frame handler", () => {
  start();
  const inbox = handlers();
  client.subscribe("user:u1", inbox);
  server.accept();
  const frame = { type: "notifications.changed", sub: "s1" };
  server.last.frame(frame);
  expect(inbox.frame).toHaveBeenCalledWith(frame);
  server.last.frame({ ...frame, sub: "s2" });
  expect(inbox.frame).toHaveBeenCalledTimes(1);
});

// Round 2 (finding 8): ignored input is not proof that hello passed. It resets no backoff and
// rearms no watchdog
test.each([
  ["malformed JSON", "{not json"],
  ["a JSON array", "[1, 2]"],
  ["an unknown sub", JSON.stringify({ type: "column.changed", sub: "s99", column: "todo" })],
  ["an unknown type", JSON.stringify({ type: "comment.changed", sub: "s1" })],
  ["no type", JSON.stringify({ sub: "s1" })],
])("%s counts for nothing: no backoff reset and no watchdog rearm", async (_name, data) => {
  start(() => 1);
  client.subscribe(TOPIC, handlers());
  // Two closes before any valid frame raise the backoff ceiling to 10 seconds (packet 053)
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(5000);
  server.last.open();
  await vi.advanceTimersByTimeAsync(WATCHDOG_MS - 1000);
  server.last.frame(data);
  await vi.advanceTimersByTimeAsync(1000);
  // The watchdog of the open still fired at 60 seconds: the ignored frame did not rearm it
  expect(server.last.closedBy).toBe(4000);
  expect(options.onCheckSession).toHaveBeenCalledTimes(2);
  // The retry waits 10 seconds, not 5: the backoff was not reset
  await vi.advanceTimersByTimeAsync(9999);
  expect(server.sockets).toHaveLength(2);
  await vi.advanceTimersByTimeAsync(1);
  expect(server.sockets).toHaveLength(3);
});

test("a 4001 close reports the session end first, then drops the queued work, and never reconnects", () => {
  start(() => 0);
  const board = handlers();
  const order: string[] = [];
  board.reset.mockImplementation((ended: boolean) => order.push(`reset ${ended}`));
  options.onSessionEnded.mockImplementation(() => order.push("ended"));
  client.subscribe(TOPIC, board);
  server.accept();
  server.last.serverClose(4001);
  expect(order).toEqual(["ended", "reset true"]);
  expect(client.state).toBe("stopped");
  expect(options.onCheckSession).not.toHaveBeenCalled();
  vi.advanceTimersByTime(10 * 60_000);
  window.dispatchEvent(new Event("online"));
  expect(server.sockets).toHaveLength(1);
});

// Packet 085 round 2: a session end callback that throws still leaves the client stopped, with
// each subscription reset once and no reconnect. The error reaches the close handler, as before.
test("a 4001 close stops the client also when the session end callback throws", () => {
  start(() => 0, {
    onSessionEnded: () => {
      throw new Error("the app failed");
    },
  });
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.accept();
  expect(() => server.last.serverClose(4001)).toThrow("the app failed");
  expect(client.state).toBe("stopped");
  expect(board.reset).toHaveBeenCalledTimes(1);
  expect(board.reset).toHaveBeenCalledWith(true);
  vi.advanceTimersByTime(10 * 60_000);
  window.dispatchEvent(new Event("online"));
  expect(server.sockets).toHaveLength(1);
});

// Packet 085 (AC-29 rule 7, AT-108.37): the app freezes the old screens when it learns of the
// session end, and its freeze hook halts the client (liveContext.ts). So on a 4001 close, every
// subscription reset runs inside the freeze, once.
test("a 4001 close resets each subscription once, inside the freeze of the app", () => {
  const frozenAtReset: boolean[] = [];
  let off: () => void = () => undefined;
  start(() => 0, { onSessionEnded: () => freezeSession() });
  off = onSessionFreeze(() => client.halt());
  const board = handlers();
  board.reset.mockImplementation(() => frozenAtReset.push(sessionFrozen()));
  client.subscribe(TOPIC, board);
  server.accept();
  try {
    server.last.serverClose(4001);
    expect(frozenAtReset).toEqual([true]);
    expect(client.state).toBe("stopped");
  } finally {
    off();
    thawSession();
  }
});

test("pagehide closes the socket and stops the client", () => {
  start(() => 0);
  const board = handlers();
  client.subscribe(TOPIC, board);
  server.accept();
  window.dispatchEvent(new Event("pagehide"));
  expect(server.last.closedBy).toBe(1000);
  expect(client.state).toBe("stopped");
  expect(board.reset).toHaveBeenCalledWith(false);
  vi.advanceTimersByTime(60_000);
  expect(server.sockets).toHaveLength(1);
});

test("dispose closes the socket, and a late close event of it changes nothing", () => {
  start(() => 0);
  server.accept();
  const socket = server.last;
  const onclose = socket.onclose;
  client.dispose();
  expect(socket.closedBy).toBe(1000);
  onclose?.(new CloseEvent("close", { code: 4001 }));
  expect(options.onSessionEnded).not.toHaveBeenCalled();
});

test("the client tells its listeners each state change", async () => {
  start(() => 0);
  const seen: string[] = [];
  client.onChange(() => seen.push(client.state));
  server.last.open();
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(1000);
  expect(seen).toEqual(["open", "waiting", "connecting"]);
});

// Packet 073 (AC-29 rule 7): a 4001 close tells no listener. A listener would render before the
// purge of the app ends. The app disposes the client after its purge.
test("a 4001 close tells no listener, and the state is stopped", () => {
  start(() => 0);
  const seen: string[] = [];
  server.last.open();
  client.onChange(() => seen.push(client.state));
  server.last.serverClose(4001);
  expect(seen).toEqual([]);
  expect(client.state).toBe("stopped");
  expect(options.onSessionEnded).toHaveBeenCalledTimes(1);
});

// Round 3 (finding 6): the /me check after a close before the first valid frame is not a
// wakeable wait. An online event and a visibility change during the check open no socket
test("online and visibilitychange during the /me check open no socket", async () => {
  let answer: () => void = () => undefined;
  start(() => 0, {
    onCheckSession: () => {
      options.onCheckSession();
      return new Promise<void>((resolve) => (answer = resolve));
    },
  });
  server.last.open();
  server.last.serverClose(1008); // a rejected hello
  await vi.advanceTimersByTimeAsync(0);
  expect(options.onCheckSession).toHaveBeenCalledTimes(1);
  window.dispatchEvent(new Event("online"));
  document.dispatchEvent(new Event("visibilitychange"));
  await vi.advanceTimersByTimeAsync(5000);
  expect(server.sockets).toHaveLength(1);
  answer();
  await vi.advanceTimersByTimeAsync(0);
  // After the answer, the wait is a normal backoff wait again, and a wake event ends it
  window.dispatchEvent(new Event("online"));
  expect(server.sockets).toHaveLength(2);
});

// Packet 073 round 2, finding 1 (AC-29 rule 7): `halt()` stops the client at once, as a 4001 close
// does. No later frame reaches a subscription, its queued work is reset, no listener is told, and
// no retry opens a socket.
test("halt stops the client with no listener told and no later frame", () => {
  start(() => 0);
  const seen: string[] = [];
  const board = handlers();
  client.subscribe(TOPIC, board);
  const socket = server.accept();
  client.onChange(() => seen.push(client.state));
  const sub = socket.subOf(TOPIC);
  client.halt();
  socket.frame({ type: "task.left_board", sub, task_id: "t-1" });
  expect(board.frame).not.toHaveBeenCalled();
  expect(board.reset).toHaveBeenCalledWith(true);
  expect(seen).toEqual([]);
  expect(client.state).toBe("stopped");
  expect(socket.closedBy).toBe(1000);
  vi.advanceTimersByTime(60_000);
  expect(server.sockets).toHaveLength(1);
  expect(options.onSessionEnded).not.toHaveBeenCalled();
});
