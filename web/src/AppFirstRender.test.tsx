// Packet 071 (AT-108, AC-29, DEC-29.5, DEC-50.9): the order of the purge and the first render
// after a session end. A tab clears localStorage, sessionStorage and the history state before
// its first change of the document: after its own sign-out (AT-108.1), after the session signal
// of another tab (AT-108.19, AT-108.36), and after a 4001 live close (AT-108.21, AT-108.24,
// AT-108.38, AT-108.40). The recorder wraps the Storage, History and DOM methods, so the order is
// exact, not a later read.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { DISCUSSION_VIEW, PURGE_CHANNEL } from "./discussionPurge";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import { SESSION_CHANNEL } from "./sessionSignal";
import { type Handler, PLATFORM, PROJECT_ID, board, card, json, stubApi, stubViewport } from "./testSupport";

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

afterEach(async () => {
  for (const waiting of heldCaches.splice(0)) {
    while (waiting.length > 0) {
      await act(async () => waiting.splice(0).forEach((release) => release()));
    }
  }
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
  // Packet 073: React writes a text change through these setters, for example the live indicator.
  const textSetters: [object, string][] = [
    [Node.prototype, "nodeValue"],
    [Node.prototype, "textContent"],
    [CharacterData.prototype, "data"],
  ];
  for (const [proto, name] of textSetters) {
    const described = Object.getOwnPropertyDescriptor(proto, name);
    const setter = described?.set;
    if (setter === undefined) {
      throw new Error(`no setter ${name}`);
    }
    vi.spyOn(proto as Node, name as "nodeValue", "set").mockImplementation(function (this: Node, value) {
      note("render");
      setter.call(this, value);
    });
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
  // Packet 073: the render follows the purge, after its Cache Storage step.
  await waitFor(() => expect(recorder.order).toContain("render"));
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
  // The render of the open connection belongs before the close.
  await act(async () => undefined);
  recorder.start();
  server.last.serverClose(4001);
  await waitFor(() => expect(recorder.order).toContain("render"));
  expectPurgeBeforeRender(recorder.order);
});

// A Cache Storage that holds one cache. Each step answers only when the test releases it, as a
// browser answers a little later than the next render.
// Packet 073: a held purge holds every API answer, so a failed test must not leave one held.
const heldCaches: (() => void)[][] = [];

function holdCaches(order: string[]): () => Promise<void> {
  const waiting: (() => void)[] = [];
  heldCaches.push(waiting);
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

// Packet 073 (AT-108.1, AT-108.35, AT-108.37, AT-108.39): with held Cache Storage answers, the
// tab renders nothing until the cache delete answers. Packet 071 marked this as a known failure.
async function expectNoRenderUntilCacheDelete(order: string[], release: () => Promise<void>): Promise<void> {
  await act(async () => undefined);
  expect(order, `no render while the Cache Storage answers are held: ${order.join(", ")}`).not.toContain("render");
  await release();
  expect(order, "a render after the session end").toContain("render");
  expect(order, "a cache delete after the session end").toContain("cache");
  expect(order.indexOf("cache"), `the cache delete before the first render: ${order.join(", ")}`).toBeLessThan(
    order.indexOf("render"),
  );
  expectPurgeBeforeRender(order);
}

test("AT-108.1: the own sign-out clears the Cache Storage before the first render", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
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
  await waitFor(() => expect(recorder.order).toContain("localStorage"));
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

test("AT-108.35: the session signal of another tab clears the Cache Storage before the first render", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  recorder.start();
  FakeChannel.channels.filter((channel) => !channel.closed)[0].deliver("session-end");
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

test("AT-108.37, AT-108.39: a 4001 live close clears the Cache Storage before the first render", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  server.accept();
  // The render of the open connection belongs before the close.
  await act(async () => undefined);
  recorder.start();
  server.last.serverClose(4001);
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

// Negative control: the check refuses the order of packet 071, a render before the cache delete.
test("the Cache Storage order check refuses a render before the cache delete", () => {
  const order = ["localStorage", "sessionStorage", "history", "render", "cache"];
  expect(order.indexOf("cache")).toBeGreaterThan(order.indexOf("render"));
  expect(() =>
    expect(order.indexOf("cache"), "the cache delete before the first render").toBeLessThan(order.indexOf("render")),
  ).toThrow();
});

// Adversarial (packet 073): a board reload of A is in flight when the session ends. Its answer
// holds new data of A and comes during the held purge. It waits for the purge, so the data never
// shows.
test("a board answer that comes during the held purge never shows", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  let reads = 0;
  let boards = 0;
  let answerBoard: () => void = () => undefined;
  const fresh = new Promise<Response>((resolve) => {
    answerBoard = () => resolve(json(board([{ ...card(2, "todo"), title: "Fresh secret" }])));
  });
  stubApi({
    // The first /me signs A in. A later /me stays pending, so only the purge decides the view.
    "GET /api/v1/me": () => (++reads === 1 ? json(ME) : new Promise<Response>(() => undefined)),
    [BOARD]: () => (++boards === 1 ? json(board([card(1, "todo")])) : fresh),
  });
  await signedInBoard();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(boards).toBe(2));
  recorder.start();
  FakeChannel.channels.filter((channel) => !channel.closed)[0].deliver("session-end");
  await act(async () => answerBoard());
  await act(async () => undefined);
  expect(screen.queryByText("Fresh secret")).toBeNull();
  expect(recorder.order, "no render while the purge waits").not.toContain("render");
  await release();
  expect(screen.queryByText("Fresh secret")).toBeNull();
  expect(screen.getByText("Loading.")).toBeTruthy();
  expect(screen.queryByText("T-1")).toBeNull();
});

// Adversarial (packet 073): the Cache Storage step fails. The content hides, and nothing opens:
// no sign-in link and no data of A.
test("a failed Cache Storage step hides the content and opens nothing", async () => {
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  await signedInBoard();
  vi.stubGlobal("caches", {
    keys: () => Promise.reject(new Error("storage")),
    delete: async () => true,
  });
  server.accept();
  await act(async () => undefined);
  server.last.serverClose(4001);
  await waitFor(() => expect(screen.getByText("Loading.")).toBeTruthy());
  await act(async () => undefined);
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(window.localStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
});

// Packet 073 round 2, finding 1 (AC1, AC2): a `task.left_board` frame came before the session
// signal, so its reload waits in the debounce queue. The session end stops the live client at
// once. The queued removal never runs, a later frame reaches nothing, and nothing renders.
test("a live event queued before the session signal changes nothing during the held purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  const one = card(1, "todo");
  let reads = 0;
  const mock = stubApi({
    // A later /me stays pending, so the view after the purge stays "Loading.".
    "GET /api/v1/me": () => (++reads === 1 ? json(ME) : new Promise<Response>(() => undefined)),
    [BOARD]: () => json(board([one, card(2, "todo")])),
  });
  await signedInBoard();
  const socket = server.accept();
  await waitFor(() => expect(screen.getByText("Live")).toBeTruthy());
  const sub = socket.subOf(`project-board:${PROJECT_ID}`);
  const calls = mock.mock.calls.length;
  socket.frame({ type: "task.left_board", sub, task_id: one.id });
  recorder.start();
  FakeChannel.channels.filter((channel) => !channel.closed)[0].deliver("session-end");
  socket.frame({ type: "task.left_board", sub, task_id: card(2, "todo").id });
  // Longer than the debounce of the live reload (REFETCH_DEBOUNCE_MS).
  await act(async () => new Promise((resolve) => setTimeout(resolve, 400)));
  expect(recorder.order, `no render while the purge waits: ${recorder.order.join(", ")}`).not.toContain("render");
  expect(screen.getByText("T-1")).toBeTruthy();
  expect(screen.getByText("T-2")).toBeTruthy();
  expect(mock.mock.calls.length).toBe(calls);
  await release();
  expect(recorder.order.indexOf("cache")).toBeLessThan(recorder.order.indexOf("render"));
  expect(screen.getByText("Loading.")).toBeTruthy();
  expect(screen.queryByText("T-1")).toBeNull();
});

// Packet 073 round 2, finding 2 (AC1, AT-108.1): during the held Cache Storage step of a sign-out,
// the old screen is inert. A column choice on a narrow board renders no unseen card and writes
// no choice back to the purged sessionStorage. A link click adds no history entry.
test("a column choice and a link click during a held sign-out change and store nothing", async () => {
  stubViewport(true);
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo"), card(2, "blocked")])),
    "POST /auth/logout": () => {
      recorder.start();
      return new Response(null, { status: 204 });
    },
  });
  render(<App navigate={() => undefined} />);
  const selector = await screen.findByRole("combobox", { name: "Column" });
  await screen.findByText("T-1");
  const stored = `pm.board-column.${PROJECT_ID}`;
  const entries = window.history.length;
  // The closed Menu of the narrow view holds the user bar. A click reaches a closed panel too.
  fireEvent.click(screen.getByRole("button", { name: "Sign out", hidden: true }));
  await waitFor(() => expect(recorder.order).toContain("sessionStorage"));
  fireEvent.change(selector, { target: { value: "blocked" } });
  fireEvent.click(screen.getByRole("link", { name: "Projects", hidden: true }));
  await act(async () => undefined);
  expect(recorder.order, `no render while the purge waits: ${recorder.order.join(", ")}`).not.toContain("render");
  expect(screen.queryByText("T-2")).toBeNull();
  expect(window.sessionStorage.getItem(stored)).toBeNull();
  expect(window.history.length).toBe(entries);
  expect(window.location.pathname).not.toBe("/projects");
  await release();
  expect(recorder.order.indexOf("cache")).toBeLessThan(recorder.order.indexOf("render"));
  expect(window.sessionStorage.getItem(stored)).toBeNull();
  expect(screen.queryByText("T-2")).toBeNull();
  // After the purge, the next view takes user input again.
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
});

// Packet 085 (AT-108.19, AT-108.21, AT-108.35 to AT-108.38, AC-29 rule 7, DEC-29.5): a task page
// with a confirmed live subscription and a loaded project-link preview. Packet 077 revokes the
// discussion of the task on every close of the subscription, and the preview drops its answer on
// that purge. Before packet 085, that drop rendered on the old screen before the Cache Storage
// delete ended. Each session-end path now runs every old-session handler inside the freeze, and a
// discussion purge during the freeze tells no view.
const TASK_ID = "0190c000-0000-7000-8000-000000000085";
const TASK = {
  id: TASK_ID,
  display_id: "T-85",
  title: "Secret plan",
  description: "Secret notes",
  status: "todo",
  archived: false,
  project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
  team: PLATFORM,
  assignees: [],
  detail_revision: 1,
  workflow_revision: 1,
  scope_revision: 1,
  change_revision: 1,
  updated_by: { id: ME.id, name: ME.name },
};
const LINK_OPTIONS = {
  team: PLATFORM,
  detach: false,
  destinations: [
    {
      project: { id: "0190a000-0000-7000-8000-000000000002", display_id: "P-2", name: "Intranet refresh" },
      visibility: "organisation",
      owner: { id: ME.id, name: ME.name },
      people: [],
      teams: [],
      preview_token: "token-a",
    },
  ],
  total: 1,
  detach_preview_token: null,
  detail_revision: 1,
  description: "Secret notes",
  comments: [],
  comment_total: 0,
  comments_next_cursor: null,
};

function taskRoutes(extra: Record<string, Handler> = {}): Record<string, Handler> {
  return {
    "GET /api/v1/me": () => json(ME),
    [`GET /api/v1/tasks/${TASK_ID}`]: () => json(TASK),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () =>
      json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json(LINK_OPTIONS),
    ...extra,
  };
}

// The task page of A: the subscription is confirmed, so the preview loaded and the page shows
// "Change project". Seeded storage and a task opening state of A.
async function signedInTaskPage(): Promise<void> {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  render(<App navigate={() => undefined} />);
  await screen.findByRole("heading", { level: 2, name: "Secret plan (T-85)" });
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  const socket = server.accept();
  const topic = `task:${TASK_ID}`;
  // `sent` holds the messages of the client. `accept()` confirmed every subscribe sent by then.
  // Under load, the page can subscribe after the open, so only then the test confirms it here.
  const sent = () => socket.sent.some((m) => m.type === "subscribe" && m.topic === topic);
  if (!sent()) {
    await waitFor(() => expect(sent()).toBe(true));
    socket.frame({ type: "subscribed", sub: socket.subOf(topic) });
  }
  await screen.findByRole("button", { name: "Change project" });
  await act(async () => undefined);
  window.localStorage.setItem("seed", "A");
  window.sessionStorage.setItem("seed", "A");
  window.history.replaceState({ openingTaskId: TASK_ID }, "", window.location.pathname);
}

function channelNamed(name: string): FakeChannel {
  const open = FakeChannel.channels.filter((channel) => !channel.closed && channel.name === name);
  expect(open, `one open ${name} channel`).toHaveLength(1);
  return open[0];
}

test("AT-108.37, AT-108.38: a 4001 live close on a task page renders nothing before the purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi(taskRoutes());
  await signedInTaskPage();
  recorder.start();
  server.last.serverClose(4001);
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

test("AT-108.35, AT-108.36: the session signal of another tab on a task page renders nothing before the purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi(taskRoutes());
  await signedInTaskPage();
  recorder.start();
  channelNamed(SESSION_CHANNEL).deliver("session-end");
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

test("AT-108.1: the own sign-out on a task page renders nothing before the purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  stubApi(
    taskRoutes({
      "POST /auth/logout": () => {
        recorder.start();
        return new Response(null, { status: 204 });
      },
    }),
  );
  await signedInTaskPage();
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(recorder.order).toContain("localStorage"));
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

// Adversarial: a discussion purge of another tab arrives while the purge of this tab waits. It
// tells no view of the frozen task page, so nothing renders and the preview loads nothing.
test("a discussion purge of another tab during the held purge renders and loads nothing", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  const mock = stubApi(taskRoutes());
  await signedInTaskPage();
  const purgeChannel = channelNamed(PURGE_CHANNEL);
  recorder.start();
  server.last.serverClose(4001);
  const calls = mock.mock.calls.length;
  purgeChannel.deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID });
  await act(async () => undefined);
  expect(recorder.order, `no render while the purge waits: ${recorder.order.join(", ")}`).not.toContain("render");
  expect(mock.mock.calls.length).toBe(calls);
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

// AT-108 session expiry (DEC-37.3): a live reload of the task page gets a 401 of the current
// session. The App freezes and purges at the 401 status, and the frozen page renders nothing
// before the purge ends.
test("AT-108 session expiry: a screen 401 on a task page renders nothing before the purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  let expired = false;
  let reads = 0;
  stubApi(
    taskRoutes({
      // A later /me stays pending, so only the purge decides the view.
      "GET /api/v1/me": () => (++reads === 1 ? json(ME) : new Promise<Response>(() => undefined)),
      [`GET /api/v1/tasks/${TASK_ID}`]: () => (expired ? json({ type: "unauthenticated" }, 401) : json(TASK)),
    }),
  );
  await signedInTaskPage();
  const socket = server.last;
  expired = true;
  recorder.start();
  socket.frame({ type: "task.changed", sub: socket.subOf(`task:${TASK_ID}`), task_id: TASK_ID, change: "detail" });
  // Longer than the debounce of the live reload (REFETCH_DEBOUNCE_MS).
  await act(async () => new Promise((resolve) => setTimeout(resolve, 400)));
  await waitFor(() => expect(recorder.order).toContain("localStorage"));
  await expectNoRenderUntilCacheDelete(recorder.order, release);
});

// AT-108.21, AT-108.37, AT-108.38 (account switch): a focus refresh of the task page gets the /me
// answer of user B. The App freezes the page of A and purges before the view of B renders.
test("AT-108.37, AT-108.38: an account switch on a task page renders nothing before the purge", async () => {
  const recorder = recordOrder();
  const release = holdCaches(recorder.order);
  let reads = 0;
  const other = { ...ME, id: "0190-other", name: "Grace Hopper", csrf_token: "csrf-other" };
  stubApi(taskRoutes({ "GET /api/v1/me": () => json(++reads === 1 ? ME : other) }));
  await signedInTaskPage();
  recorder.start();
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(recorder.order).toContain("localStorage"));
  await expectNoRenderUntilCacheDelete(recorder.order, release);
  expect(await screen.findByText("Grace Hopper")).toBeTruthy();
});
