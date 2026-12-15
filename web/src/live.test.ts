// Packet 029 AC1, AC2 and AC9: the live client rules, with a fake socket and fake timers.
import { type Mock, afterEach, beforeEach, expect, test, vi } from "vitest";

import {
  LiveClient,
  type LiveOptions,
  MAX_RETRY_MS,
  type SubscriptionHandlers,
  WATCHDOG_MS,
  retryDelay,
} from "./live";
import { FakeServer } from "./liveTestSupport";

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

test("the backoff doubles with jitter from 1 to 30 seconds, and the first valid frame resets it", async () => {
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
  expect(waits).toEqual([1000, 2000, 4000, 8000, 16000, 30000, 30000]);
  expect(options.onCheckSession).toHaveBeenCalledTimes(7);
  server.last.open();
  server.last.frame({ type: "heartbeat" });
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(1000);
  expect(server.sockets).toHaveLength(9);
});

test("retryDelay stays within half and all of the ceiling, and never under 1 second", () => {
  for (const random of [0, 0.25, 0.5, 0.999]) {
    for (let attempt = 0; attempt < 10; attempt++) {
      const ceiling = Math.min(MAX_RETRY_MS, 1000 * 2 ** attempt);
      const delay = retryDelay(attempt, () => random);
      expect(delay).toBeGreaterThanOrEqual(Math.max(1000, ceiling / 2));
      expect(delay).toBeLessThanOrEqual(ceiling);
    }
  }
  start();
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
  // Two closes before any valid frame raise the backoff to 2 seconds
  server.last.serverClose(1006);
  await vi.advanceTimersByTimeAsync(1000);
  server.last.open();
  await vi.advanceTimersByTimeAsync(WATCHDOG_MS - 1000);
  server.last.frame(data);
  await vi.advanceTimersByTimeAsync(1000);
  // The watchdog of the open still fired at 60 seconds: the ignored frame did not rearm it
  expect(server.last.closedBy).toBe(4000);
  expect(options.onCheckSession).toHaveBeenCalledTimes(2);
  // The retry waits 2 seconds, not 1: the backoff was not reset
  await vi.advanceTimersByTimeAsync(1999);
  expect(server.sockets).toHaveLength(2);
  await vi.advanceTimersByTimeAsync(1);
  expect(server.sockets).toHaveLength(3);
});

test("a 4001 close drops the queued work first, then reports the session end, and never reconnects", () => {
  start(() => 0);
  const board = handlers();
  const order: string[] = [];
  board.reset.mockImplementation((ended: boolean) => order.push(`reset ${ended}`));
  options.onSessionEnded.mockImplementation(() => order.push("ended"));
  client.subscribe(TOPIC, board);
  server.accept();
  server.last.serverClose(4001);
  expect(order).toEqual(["reset true", "ended"]);
  expect(client.state).toBe("stopped");
  expect(options.onCheckSession).not.toHaveBeenCalled();
  vi.advanceTimersByTime(10 * 60_000);
  window.dispatchEvent(new Event("online"));
  expect(server.sockets).toHaveLength(1);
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
