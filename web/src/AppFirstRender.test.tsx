// Packet 071 (AT-108, AC-29, DEC-29.5, DEC-50.9): the order of the purge and the first render
// after a session end. A tab clears localStorage, sessionStorage and the history state before
// its first change of the document: after its own sign-out (AT-108.1), after the session signal
// of another tab (AT-108.19, AT-108.36), and after a 4001 live close (AT-108.21, AT-108.24,
// AT-108.38, AT-108.40). The recorder wraps the Storage, History and DOM methods, so the order is
// exact, not a later read.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import { PROJECT_ID, board, card, json, stubApi } from "./testSupport";

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;

let server: FakeServer;

// A BroadcastChannel of this tab. `deliver` is a message from another tab.
class FakeChannel {
  static channels: FakeChannel[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  onmessageerror: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(): void {}
  close(): void {
    this.closed = true;
  }
  deliver(data: unknown): void {
    act(() => {
      this.onmessage?.(new MessageEvent("message", { data }));
    });
  }
}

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
  FakeChannel.channels = [];
  vi.stubGlobal("BroadcastChannel", FakeChannel);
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

// Each purge step and each change of the document, in call order, from the moment of `start()`.
function recordOrder(): { order: string[]; start: () => void } {
  const order: string[] = [];
  let armed = false;
  const note = (step: string) => {
    if (armed) {
      order.push(step);
    }
  };
  const clear = Storage.prototype.clear;
  vi.spyOn(Storage.prototype, "clear").mockImplementation(function (this: Storage) {
    note(this === window.localStorage ? "localStorage" : "sessionStorage");
    clear.call(this);
  });
  const replace = History.prototype.replaceState;
  vi.spyOn(History.prototype, "replaceState").mockImplementation(function (
    this: History,
    state: unknown,
    unused: string,
    url?: string | URL | null,
  ) {
    replace.call(this, state, unused, url);
    note(state === null ? "history" : "history write");
  });
  const nodeMethods = ["appendChild", "insertBefore", "removeChild", "replaceChild"] as const;
  for (const method of nodeMethods) {
    const original = Node.prototype[method] as (...args: unknown[]) => unknown;
    vi.spyOn(Node.prototype, method).mockImplementation(function (this: Node, ...args: unknown[]) {
      note("render");
      return original.apply(this, args);
    } as never);
  }
  for (const method of ["setAttribute", "removeAttribute"] as const) {
    const original = Element.prototype[method] as (...args: unknown[]) => unknown;
    vi.spyOn(Element.prototype, method).mockImplementation(function (this: Element, ...args: unknown[]) {
      note("render");
      return original.apply(this, args);
    } as never);
  }
  return {
    order,
    start: () => {
      armed = true;
    },
  };
}

// The tab of A shows the board, with seeded storage and a board return state of A.
async function signedInBoard(): Promise<void> {
  render(<App navigate={() => undefined} />);
  await screen.findByText("Ada Lovelace");
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  window.localStorage.setItem("seed", "A");
  window.sessionStorage.setItem("seed", "A");
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", window.location.pathname);
}

// Every purge step comes before the first change of the document.
function expectPurgeBeforeRender(order: string[]): void {
  const firstRender = order.indexOf("render");
  expect(firstRender, `a render after the session end: ${order.join(", ")}`).toBeGreaterThanOrEqual(0);
  const before = order.slice(0, firstRender);
  expect(before, `the purge before the first render: ${order.join(", ")}`).toEqual(
    expect.arrayContaining(["localStorage", "sessionStorage", "history"]),
  );
  expect(before).not.toContain("history write");
}

// Negative controls: the order check fails when a render comes before a purge step, when a step
// is missing, or when a history write of the old state comes before the render.
test.each([
  ["a render before the purge", ["render", "localStorage", "sessionStorage", "history"]],
  ["a render before the history purge", ["localStorage", "sessionStorage", "render", "history"]],
  ["no sessionStorage purge", ["localStorage", "history", "render"]],
  ["a history write before the render", ["localStorage", "sessionStorage", "history", "history write", "render"]],
  ["no render", ["localStorage", "sessionStorage", "history"]],
])("the order check refuses %s", (_name, order) => {
  expect(() => expectPurgeBeforeRender(order)).toThrow();
});

test("AT-108.1: the own sign-out clears storage and history state before the first render", async () => {
  const recorder = recordOrder();
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
    "POST /auth/logout": () => {
      recorder.start();
      return new Response(null, { status: 204 });
    },
  });
  await signedInBoard();
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(recorder.order).toContain("render"));
  expectPurgeBeforeRender(recorder.order);
  expect(window.localStorage.length).toBe(0);
  expect(window.sessionStorage.length).toBe(0);
});

test("AT-108.19, AT-108.36: the session signal of another tab clears before the first render", async () => {
  const recorder = recordOrder();
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  const open = FakeChannel.channels.filter((channel) => !channel.closed);
  expect(open).toHaveLength(1);
  recorder.start();
  open[0].deliver("session-end");
  expectPurgeBeforeRender(recorder.order);
});

test("AT-108.21, AT-108.24, AT-108.38, AT-108.40: a 4001 live close clears before the first render", async () => {
  const recorder = recordOrder();
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  server.accept();
  recorder.start();
  server.last.serverClose(4001);
  expectPurgeBeforeRender(recorder.order);
});

// A Cache Storage that holds one cache. Each step answers only when the test releases it, as a
// browser answers a little later than the next render.
function holdCaches(order: string[]): () => Promise<void> {
  const waiting: (() => void)[] = [];
  const later = <T,>(value: T) => new Promise<T>((resolve) => waiting.push(() => resolve(value)));
  let names = ["seed"];
  vi.stubGlobal("caches", {
    keys: () => later([...names]),
    delete: (name: string) =>
      later(true).then((value) => {
        names = names.filter((each) => each !== name);
        order.push("cache");
        return value;
      }),
  });
  return async () => {
    while (waiting.length > 0) {
      await act(async () => waiting.splice(0).forEach((release) => release()));
    }
  };
}

// The order of the 4001 case with held Cache Storage answers. Round 7: the unmarked check below
// sets it only when the order holds both a render and a cache delete.
let heldOrder: string[] | undefined;

test("with held Cache Storage answers, a 4001 close records a render and a cache delete", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  server.accept();
  recorder.start();
  server.last.serverClose(4001);
  await release();
  expect(recorder.order, "a render after the close").toContain("render");
  expect(recorder.order, "a cache delete after the close").toContain("cache");
  heldOrder = [...recorder.order];
});

// Known application failure (packet 071): clearBrowserState() deletes the Cache Storage caches
// asynchronously, and the tab renders its loading view first. AT-108.1, AT-108.35, AT-108.37 and
// AT-108.39 ask for the clear before the tab renders anything. `test.fails` passes while the
// order is wrong. When the application waits for the delete, this test fails, and the mark must go.
// Round 7: it reads only the order that the unmarked check validated. With no such order it is
// skipped, so missing events never pass as the expected failure.
test.fails(
  "AT-108.1, AT-108.35, AT-108.37, AT-108.39: the Cache Storage clears before the first render",
  ({ skip }) => {
    if (heldOrder === undefined) {
      skip("the unmarked check recorded no render and cache delete");
    }
    const order = heldOrder ?? [];
    expect(order.indexOf("cache"), "the cache delete before the first render").toBeLessThan(order.indexOf("render"));
  },
);
