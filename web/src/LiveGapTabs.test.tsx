// Packet 080 (DEC-50.7, DEC-50.21 row 2, part B): the web tests of the Increment 2 Gap cases that
// need two tabs or a resumed tab. Two tabs share the browser storage and the session channel, and
// each tab has its own live connection.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ComponentType } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import { CARD_DRAG_TYPE, LOST_DRAG } from "./boardDrag";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import type { TaskDetail as Task } from "./taskApi";
import { EDITOR_CLOSED, TaskDetail } from "./TaskDetail";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  json,
  stubApi,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const BOARD_TOPIC = `project-board:${PROJECT_ID}`;
const column = (status: string) => `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent&limit=50`;
const TASK_ID = "0190c000-0000-7000-8000-000000000030";
const TASK_TOPIC = `task:${TASK_ID}`;
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const NOT_FOUND = () => json({ type: "not_found", title: "Not found.", status: 404 }, 404);

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

// ---- AT-107: a Contributor with two tabs on the board of R loses the membership ----

const R_TEXTS = ["Secret plan", "Write docs", "First draft", "Secret draft", "Website relaunch", "Ada Lovelace", "T-1", "T-30", "P-7"];

const R_TASK: Task = {
  id: TASK_ID,
  display_id: "T-30",
  title: "Write docs",
  description: "First draft",
  status: "todo",
  archived: false,
  project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
  team: PLATFORM,
  assignees: [ADA],
  detail_revision: 1,
  workflow_revision: 1,
  scope_revision: 1,
  change_revision: 3,
  updated_by: ADA,
};

// A person whom only the people list of the R board names: a value of the stored filter options.
const RHEA = { id: "0190d000-0000-7000-8000-000000000077", name: "Rhea Restricted" };
const PEOPLE = `GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`;
const T1_CARD = { ...card(1, "todo"), title: "Secret plan" };
const MOVE_T1 = `POST /api/v1/tasks/${T1_CARD.id}/move`;

// The reads of R. After the removal each read waits until the test releases it. `release()`
// answers with the non-disclosing 404, so the checks "at once" run before any reload answers.
// `readmit()` answers with the readable answer instead, so the board shows its columns again.
function rServer() {
  let removed = false;
  const held: { resolve: (response: Response) => void; body: () => unknown }[] = [];
  const read = (body: () => unknown) => () => {
    if (!removed) {
      return json(body());
    }
    const answer = deferred();
    held.push({ resolve: answer.resolve, body });
    return answer.promise;
  };
  const answerHeld = async (respond: (body: () => unknown) => Response) => {
    while (held.length > 0) {
      await act(async () => held.splice(0).forEach((each) => each.resolve(respond(each.body))));
    }
  };
  const fetchMock = stubApi({
    [BOARD]: read(() => board([T1_CARD, { ...card(30, "todo"), id: TASK_ID, title: "Write docs", assignees: [ADA] }])),
    [TASK]: read(() => R_TASK),
    [ACTIVITY]: read(() => ({ items: [], total: 0, next_cursor: null })),
    [PEOPLE]: read(() => ({ items: [ADA, RHEA], total: 2, next_cursor: null })),
    [MOVE_T1]: () => json({ ...T1_CARD, status: "in_progress", workflow_revision: 2 }),
    [`GET /api/v1/teams?limit=200`]: () => json({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ items: [ADA], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () =>
      json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
  });
  return {
    fetchMock,
    remove: () => {
      removed = true;
    },
    release: () => answerHeld(() => NOT_FOUND()),
    readmit: () => answerHeld((body) => json(body())),
  };
}

function tabClient(server: FakeServer) {
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  return client;
}

// Tab one shows the board of R and drags T-1. Tab two shows the board of R and the task page of
// another R task, T-30, with its editor open. Each tab has its own connection.
// With `filters`, tab one also shows the filter options of the R board, with the people list.
async function twoTabs(r: ReturnType<typeof rServer>, { filters = false } = {}) {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  const servers = [new FakeServer(), new FakeServer()];
  const [one, two] = servers.map(tabClient);
  render(
    <>
      <div data-testid="tab-1">
        <LiveContext.Provider value={one}>
          <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
        </LiveContext.Provider>
      </div>
      <div data-testid="tab-2">
        <LiveContext.Provider value={two}>
          <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
          <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
        </LiveContext.Provider>
      </div>
    </>,
  );
  const tabs = [screen.getByTestId("tab-1"), screen.getByTestId("tab-2")];
  await within(tabs[0]).findByText("Secret plan");
  await within(tabs[1]).findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  servers.forEach((server) => server.accept());
  await waitFor(() => expect(callsTo(r.fetchMock, BOARD)).toHaveLength(4));
  await waitFor(() => expect(callsTo(r.fetchMock, TASK)).toHaveLength(2));
  for (const tab of tabs) {
    await within(tab).findByText("Live");
  }
  if (filters) {
    fireEvent.click(within(tabs[0]).getByRole("button", { name: "Show filters" }));
    fireEvent.change(await within(tabs[0]).findByLabelText("Assigned to"), { target: { value: "people" } });
    await within(tabs[0]).findByText(RHEA.name);
    expect(callsTo(r.fetchMock, PEOPLE)).toHaveLength(1);
  }
  // The drag in tab one, and the editor with a draft in tab two
  fireEvent.dragStart(within(tabs[0]).getByText("T-1").closest("li") as HTMLElement, { dataTransfer: dataTransfer() });
  fireEvent.click(within(tabs[1]).getByRole("button", { name: "Edit" }));
  const form = within(tabs[1]).getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Secret draft" } });
  for (const text of R_TEXTS.filter((each) => each !== "Secret draft")) {
    expect(document.body.textContent, text).toContain(text);
  }
  expect(screen.getByDisplayValue("Secret draft")).toBeTruthy();
  // An administrator removes the membership. The server sends each connection the purge control
  // for each subscription of R that it holds
  r.remove();
  const [first, second] = servers.map((server) => server.last);
  first.frame({ type: "subscription.closed", sub: first.subOf(BOARD_TOPIC), reason: "access" });
  second.frame({ type: "subscription.closed", sub: second.subOf(BOARD_TOPIC), reason: "access" });
  second.frame({ type: "subscription.closed", sub: second.subOf(TASK_TOPIC), reason: "access" });
  return { tabs };
}

// Every R card and value, with the person of the stored filter options: on the page and in the
// values of the form controls.
const R_VALUES = [...R_TEXTS, RHEA.name];

function expectNoR(where: string) {
  const page = document.body.textContent ?? "";
  const values = [...document.querySelectorAll("input, textarea, select")].map(
    (control) => (control as HTMLInputElement).value,
  );
  for (const text of R_VALUES) {
    expect(page, `${where}: "${text}" on the page`).not.toContain(text);
    expect(values.join("|"), `${where}: "${text}" in a control`).not.toContain(text);
  }
}

// The stored query data of the two tabs are the board answers, the task page answer and the
// filter options (useBoard, useTaskPage, useFilterOptions). Each tab showed them before the loss.
// The reloads after the purge are held, so a tab that still holds one of them shows it "at once".
// The browser storage holds no R value: the app writes only the column choice there, with IDs only
// (columnChoice.ts, DEC-29.5), and opens no Cache Storage cache. So the test records every storage
// write and cache opening of the whole run, from before the loss.
test("AT-107.2: both tabs remove every R card and value from the views and the stored query data, and the browser storage gets no R value", async () => {
  const setItem = vi.spyOn(Storage.prototype, "setItem");
  const openCache = vi.fn();
  vi.stubGlobal("caches", { keys: async () => [], open: openCache, delete: vi.fn() });
  const r = rServer();
  const { tabs } = await twoTabs(r, { filters: true });
  // At once, before any reload answers: the stored answers and options of R are gone from both tabs
  expectNoR("at once");
  await r.release();
  await wait(400);
  // After the reloads, and after a focus that renders the tabs again, still nothing of R
  expectNoR("after the reloads");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await r.release();
  await wait(100);
  expectNoR("after a focus");
  // The options of R load again only from a readable board answer, and none came
  expect(callsTo(r.fetchMock, PEOPLE)).toHaveLength(1);
  expect(within(tabs[0]).getByText("This project was not found.")).toBeTruthy();
  const writes = setItem.mock.calls.map(([key, stored]) => `${key}=${stored}`).join("|");
  for (const text of R_VALUES) {
    expect(writes, `"${text}" written to the browser storage`).not.toContain(text);
  }
  expect(openCache).not.toHaveBeenCalled();
});

test("AT-107.9: both tabs refetch their open views after the purge control", async () => {
  const r = rServer();
  const { tabs } = await twoTabs(r);
  await waitFor(() => expect(callsTo(r.fetchMock, BOARD)).toHaveLength(6)); // one board read for each tab
  await waitFor(() => expect(callsTo(r.fetchMock, TASK)).toHaveLength(3)); // the task page of tab two
  await r.release();
  await within(tabs[0]).findByText("This project was not found.");
  await within(tabs[1]).findByText("This project was not found.");
  await within(tabs[1]).findByText("This task was not found.");
});

const posts = (r: ReturnType<typeof rServer>) =>
  r.fetchMock.mock.calls.filter(([, init]) => init?.method === "POST");

// The purge removes the columns, so a drop right after it has no target. Here the reloads answer
// with the board again, so the columns are back while the old drag would still be active if the
// purge had not ended it. A new drag with the same drop is the positive control.
test("AT-107.3: the purge control cancels the drag on the R task", async () => {
  const r = rServer();
  const { tabs } = await twoTabs(r);
  expect(within(tabs[0]).getAllByRole("status").map((each) => each.textContent)).toContain(LOST_DRAG);
  await r.readmit();
  const inProgress = await within(tabs[0]).findByRole("region", { name: /^In Progress/ });
  expect(within(tabs[0]).getByText("T-1")).toBeTruthy();
  // The old drag is over: a drop on a real column sends no move
  fireEvent.dragOver(inProgress, { dataTransfer: dataTransfer() });
  fireEvent.drop(inProgress, { dataTransfer: dataTransfer() });
  await wait(100);
  expect(posts(r)).toHaveLength(0);
  // Control: a new drag of T-1 with the same drop sends the move
  fireEvent.dragStart(within(tabs[0]).getByText("T-1").closest("li") as HTMLElement, { dataTransfer: dataTransfer() });
  fireEvent.dragOver(inProgress, { dataTransfer: dataTransfer() });
  fireEvent.drop(inProgress, { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(r.fetchMock, MOVE_T1)).toHaveLength(1));
  expect(posts(r)).toHaveLength(1);
});

test("AT-107.4: the editor on another R task shows no R data after the purge control", async () => {
  const r = rServer();
  const { tabs } = await twoTabs(r);
  expect(within(tabs[1]).queryByRole("form", { name: "Edit task" })).toBeNull();
  expect(screen.queryByDisplayValue("Secret draft")).toBeNull();
  expect(within(tabs[1]).getByText(EDITOR_CLOSED)).toBeTruthy();
  for (const text of ["Write docs", "First draft", "Secret draft", "Ada Lovelace", "Website relaunch"]) {
    expect(tabs[1].textContent, text).not.toContain(text);
  }
  await r.release();
  await within(tabs[1]).findByText("This task was not found.");
  expect(within(tabs[1]).queryByRole("form", { name: "Edit task" })).toBeNull();
  expect(tabs[1].textContent).not.toContain("Write docs");
});

// ---- AT-108.12 and AT-108.34: the App ----

const ME = { ...CONTRIBUTOR };

// A BroadcastChannel that delivers each message to the other open channels of the same name, as a
// browser delivers it to the other tabs.
class TabChannel {
  static open: TabChannel[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  onmessageerror: ((event: MessageEvent) => void) | null = null;
  constructor(readonly name: string) {
    TabChannel.open.push(this);
  }
  postMessage(data: unknown): void {
    const others = TabChannel.open.filter((each) => each !== this && each.name === this.name);
    setTimeout(() => {
      act(() => others.forEach((each) => each.onmessage?.(new MessageEvent("message", { data }))));
    }, 0);
  }
  close(): void {
    TabChannel.open = TabChannel.open.filter((each) => each !== this);
  }
}

let sockets: FakeServer;

beforeEach(() => {
  sockets = new FakeServer();
  const server = sockets;
  class BrowserSocket extends FakeSocket {
    constructor(url: string, protocol: string) {
      super(url, protocol);
      server.sockets.push(this);
    }
  }
  vi.stubGlobal("WebSocket", BrowserSocket);
  TabChannel.open = [];
  vi.stubGlobal("BroadcastChannel", TabChannel);
});

// A tab is a fresh copy of the application modules, so the two tabs share no module state. They
// share the window, the storage, the session channel and the API, as two tabs of one browser do.
async function freshApp(): Promise<ComponentType<{ navigate?: (url: string) => void }>> {
  vi.resetModules();
  const module = await import("./App");
  return module.App;
}

async function acceptBoard(socket: FakeSocket) {
  socket.open();
  await waitFor(() => expect(socket.sent.some((m) => m.type === "subscribe" && m.topic === BOARD_TOPIC)).toBe(true));
  socket.frame({ type: "subscribed", sub: socket.subOf(BOARD_TOPIC) });
}

test("AT-108.12: after a sign-out in one of two live tabs, no queued refetch runs in either tab", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  let ended = false;
  const heldTodo: ((response: Response) => void)[] = [];
  const page = (status: string) => json({ status, items: [card(1, "todo")], total: 1, next_cursor: null, done_window: null });
  const mock = stubApi({
    "GET /api/v1/me": () => (ended ? json({ type: "unauthenticated" }, 401) : json(ME)),
    [BOARD]: () => json(board([card(1, "todo")])),
    [column("todo")]: () => {
      const answer = deferred();
      heldTodo.push(answer.resolve);
      return answer.promise;
    },
    [column("blocked")]: () => page("blocked"),
    [column("done")]: () => page("done"),
    "POST /auth/logout": () => {
      ended = true;
      return new Response(null, { status: 204 });
    },
  });
  const navigate = vi.fn();
  const TabOne = await freshApp();
  const TabTwo = await freshApp();
  render(
    <>
      <div data-testid="tab-1">
        <TabOne navigate={navigate} />
      </div>
      <div data-testid="tab-2">
        <TabTwo navigate={vi.fn()} />
      </div>
    </>,
  );
  const tabs = [screen.getByTestId("tab-1"), screen.getByTestId("tab-2")];
  for (const tab of tabs) {
    await within(tab).findByText("T-1");
  }
  await waitFor(() => expect(sockets.sockets).toHaveLength(2));
  for (const socket of sockets.sockets) {
    await acceptBoard(socket);
  }
  for (const tab of tabs) {
    await within(tab).findByText("Live");
  }
  // Each tab has a reload in flight, a queued reload and a debounced frame
  for (const socket of sockets.sockets) {
    socket.frame({ type: "column.changed", sub: socket.subOf(BOARD_TOPIC), column: "todo", change: "order" });
  }
  await waitFor(() => expect(heldTodo).toHaveLength(2));
  for (const socket of sockets.sockets) {
    socket.frame({ type: "column.changed", sub: socket.subOf(BOARD_TOPIC), column: "blocked", change: "order" });
  }
  await wait(400); // the blocked units wait behind the held reloads
  for (const socket of sockets.sockets) {
    socket.frame({ type: "column.changed", sub: socket.subOf(BOARD_TOPIC), column: "done", change: "order" });
  }
  const boardReads = () => mock.mock.calls.filter(([input]) => String(input).startsWith(`/api/v1/projects/${PROJECT_ID}/board`));
  const before = boardReads().length;
  // A signs out in tab one. The server ends the session and closes the connection of tab two
  fireEvent.click(within(tabs[0]).getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  sockets.sockets[1].serverClose(4001);
  await within(tabs[1]).findByRole("link", { name: "Sign in" });
  // The reloads in flight answer after the session end
  await act(async () => heldTodo.splice(0).forEach((resolve) => resolve(page("todo"))));
  await wait(600);
  expect(boardReads().length, "a board read after the session end").toBe(before);
  expect(callsTo(mock, column("blocked"))).toHaveLength(0);
  expect(callsTo(mock, column("done"))).toHaveLength(0);
  expect(heldTodo).toHaveLength(0);
  expect(sockets.sockets).toHaveLength(2); // no tab connects again
});

let visibility: DocumentVisibilityState = "visible";
Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
afterEach(() => {
  visibility = "visible";
});

function setVisibility(state: DocumentVisibilityState) {
  visibility = state;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

// The browser storage: local storage, session storage, Cache Storage and IndexedDB. The two
// stores that the app never writes still get a check, so a write of A there fails the test.
function stubBrowserStores() {
  let names = ["pm-app-a"];
  vi.stubGlobal("caches", {
    keys: async () => [...names],
    delete: async (name: string) => {
      names = names.filter((each) => each !== name);
      return true;
    },
    open: vi.fn(),
  });
  const databases: string[] = [];
  const indexedDB = {
    open: vi.fn((name: string) => {
      databases.push(name);
      return {};
    }),
    databases: async () => databases.map((name) => ({ name, version: 1 })),
  };
  vi.stubGlobal("indexedDB", indexedDB);
  return { cacheNames: () => names, indexedDB };
}

test("AT-108.34: a resumed tab that finds no session leaves the browser storage empty", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const stores = stubBrowserStores();
  const resumeMe = deferred();
  let me = 0;
  stubApi({
    "GET /api/v1/me": () => (++me === 1 ? json(ME) : resumeMe.promise),
    [BOARD]: () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
  });
  const App = await freshApp();
  render(<App />);
  await screen.findByText("A secret");
  // The storage of A: a stored column choice, a local entry and a cache
  window.sessionStorage.setItem(`pm.columns.${PROJECT_ID}`, JSON.stringify({ choice: "todo" }));
  window.localStorage.setItem("cached", "A data");
  setVisibility("hidden");
  setVisibility("visible");
  await act(async () => {
    resumeMe.resolve(json({ type: "unauthenticated" }, 401));
  });
  await screen.findByRole("link", { name: "Sign in" });
  await waitFor(() => expect(stores.cacheNames()).toEqual([]));
  expect(window.localStorage.length).toBe(0);
  expect(window.sessionStorage.length).toBe(0);
  expect(await window.caches.keys()).toEqual([]);
  expect(await stores.indexedDB.databases()).toEqual([]);
  expect(stores.indexedDB.open).not.toHaveBeenCalled();
});
