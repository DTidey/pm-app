// Packet 080 (DEC-50.7, DEC-50.21 row 2, part B): the web tests of the Increment 2 Gap cases of
// the live board and the live task page. A real LiveClient runs on a fake socket. The API answers
// come from one in-memory store, so a write of user A changes what every later read of B returns.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import type { TaskCard } from "./boardApi";
import { CARD_DRAG_TYPE } from "./boardDrag";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import {
  CONTRIBUTOR,
  DATA,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  board,
  bodyOf,
  callsTo,
  card,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const BOARD_TOPIC = `project-board:${PROJECT_ID}`;
const column = (status: string) => `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent&limit=50`;
const MARKER = "X-PM-Interaction";
const TASK_ID = "0190c000-0000-7000-8000-000000000030";
const TASK_TOPIC = `task:${TASK_ID}`;
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const STATES = ["todo", "in_progress", "blocked", "done"] as const;
const NOT_FOUND = () => json({ type: "not_found", title: "Not found.", status: 404 }, 404);

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

function page(cards: TaskCard[], status: string) {
  return { status, items: cards, total: cards.length, next_cursor: null, done_window: null };
}

// The saved state of the server. Every read answers from it, and the writes of A change it. A move
// checks the expected workflow revision, as the move route does (CON-01).
class Store {
  lost = false;
  constructor(
    public cards: TaskCard[],
    public task: Task | null = null,
  ) {}

  find(id: string): TaskCard {
    const found = this.cards.find((each) => each.id === id);
    if (found === undefined) {
      throw new Error(`no card ${id}`);
    }
    return found;
  }

  update(id: string, change: Partial<TaskCard>): void {
    this.cards = this.cards.map((each) => (each.id === id ? { ...each, ...change } : each));
  }

  move(id: string, init: RequestInit | undefined): Response {
    const body = JSON.parse(String(init?.body)) as { status: TaskCard["status"]; expected_workflow_revision: number };
    const current = this.find(id);
    if (body.expected_workflow_revision !== current.workflow_revision) {
      return json({ type: "revision_conflict", title: "Conflict.", status: 409, current }, 409);
    }
    this.update(id, { status: body.status, workflow_revision: current.workflow_revision + 1 });
    return json(this.find(id));
  }

  routes(): Record<string, Handler> {
    const routes: Record<string, Handler> = {
      [BOARD]: () => (this.lost ? NOT_FOUND() : json(board(this.cards))),
    };
    for (const status of STATES) {
      routes[column(status)] = () =>
        this.lost ? NOT_FOUND() : json(page(this.cards.filter((each) => each.status === status), status));
    }
    for (const each of this.cards) {
      routes[`POST /api/v1/tasks/${each.id}/move`] = (init) => this.move(each.id, init);
    }
    if (this.task !== null) {
      routes[TASK] = () => (this.lost || this.task === null ? NOT_FOUND() : json(this.task));
      routes[ACTIVITY] = () => (this.lost ? NOT_FOUND() : json({ items: [], total: 0, next_cursor: null }));
      routes[`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`] = () =>
        json({ items: [ADA, BEA], total: 2, next_cursor: null });
      routes[`GET /api/v1/tasks/${TASK_ID}/project-link-options`] = () =>
        json({ team: PLATFORM, detach: false, destinations: [], total: 0 });
    }
    return routes;
  }
}

function newClient(server: FakeServer) {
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

// B on the project board, with a live connection.
async function liveBoardOfB(fetchMock: ReturnType<typeof stubApi>) {
  const server = new FakeServer();
  const client = newClient(server);
  render(
    <LiveContext.Provider value={client}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(BOARD_TOPIC) };
}

function cardOf(displayId: string): HTMLElement {
  return screen.getByText(displayId).closest("li") as HTMLElement;
}

function region(name: RegExp): HTMLElement {
  return screen.getByRole("region", { name });
}

function displayIds(name: RegExp): string[] {
  return within(region(name))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

// The reloads of B after the first two board loads carry no user marker: no manual refresh.
function expectNoManualRefresh(fetchMock: ReturnType<typeof stubApi>) {
  const reads = fetchMock.mock.calls.slice(2).filter(([, init]) => (init?.method ?? "GET") === "GET");
  expect(reads.length).toBeGreaterThan(0);
  for (const call of reads) {
    expect(headersOf(call)[MARKER]).toBeUndefined();
  }
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
}

test("AT-62.2: a task that A creates shows as a new card on the board of B without a manual refresh", async () => {
  const store = new Store([card(1, "todo")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  expect(screen.queryByText("T-9")).toBeNull();
  // A creates T-9. The server sends B the frame of the change, with identifiers only
  store.cards = [...store.cards, { ...card(9, "todo"), title: "Created by A" }];
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "created" });
  await waitFor(() => expect(displayIds(/^To Do/)).toEqual(["T-1", "T-9"]));
  expect(within(cardOf("T-9")).getByText("Created by A")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "To Do (2)" })).toBeTruthy();
  expectNoManualRefresh(fetchMock);
});

test("AT-62.4: the card of B shows the assignees that A set, without a manual refresh", async () => {
  const one = card(1, "todo");
  const store = new Store([{ ...one, assignees: [ADA] }]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  expect(within(cardOf("T-1")).getByText("Assignees: Ada Lovelace")).toBeTruthy();
  store.update(one.id, { assignees: [ADA, BEA] });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "detail" });
  await waitFor(() => expect(within(cardOf("T-1")).getByText("Assignees: Ada Lovelace, Bea Builder")).toBeTruthy());
  expectNoManualRefresh(fetchMock);
});

test("AT-62.18: the card of B shows the responsible team that A set, without a manual refresh", async () => {
  const one = card(1, "todo");
  const store = new Store([one]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  expect(within(cardOf("T-1")).getByText("Team: Platform")).toBeTruthy();
  store.update(one.id, { team: DATA, scope_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "detail" });
  await waitFor(() => expect(within(cardOf("T-1")).getByText("Team: Data")).toBeTruthy());
  expect(within(cardOf("T-1")).queryByText("Team: Platform")).toBeNull();
  expectNoManualRefresh(fetchMock);
});

// AT-62.9 is the setup: B holds a live drag while A moves the same card, so the card of B stays.
test("AT-62.10, AT-62.17: a drop after a live move of the dragged card gets the CON-01 conflict and does not save", async () => {
  const one = card(1, "todo");
  const store = new Store([one, card(2, "in_progress")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  fireEvent.dragStart(cardOf("T-1"), { dataTransfer: dataTransfer() });
  // A moves T-1 to Blocked. The workflow revision of the card changes on the server
  store.update(one.id, { status: "blocked", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "blocked", change: "workflow" });
  await wait(400);
  expect(displayIds(/^To Do/)).toEqual(["T-1"]); // AT-62.9: the dragged card does not move
  const target = region(/^In Progress/);
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
  fireEvent.dragEnd(cardOf("T-1"), { dataTransfer: dataTransfer() });
  // AT-62.10: the move of B goes out with the revision of the drag start and gets the conflict
  expect((await screen.findByRole("alert")).textContent).toBe("This task changed. The board is reloaded.");
  const moves = callsTo(fetchMock, `POST /api/v1/tasks/${one.id}/move`);
  expect(moves).toHaveLength(1);
  expect(bodyOf(moves[0])).toMatchObject({ status: "in_progress", expected_workflow_revision: 1 });
  // AT-62.17: the move did not save. The server keeps the move of A, and B sees the saved state
  expect(store.find(one.id)).toMatchObject({ status: "blocked", workflow_revision: 2 });
  await waitFor(() => expect(displayIds(/^Blocked/)).toEqual(["T-1"]));
  expect(displayIds(/^In Progress/)).toEqual(["T-2"]);
  expect(displayIds(/^To Do/)).toEqual([]);
});

// Date.now is not frozen: the clock advances between the first load, the last update and the
// drop, so the indicator can only pass with the time of the last update.
test("AT-62.13: after a drop the indicator shows Reconnecting with the time of the last update received", async () => {
  let now = new Date(2026, 11, 13, 9, 5, 7).getTime();
  vi.spyOn(Date, "now").mockImplementation(() => now);
  const store = new Store([card(1, "todo")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  now = new Date(2026, 11, 13, 9, 6, 30).getTime();
  store.cards = [...store.cards, card(2, "todo")];
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "created" });
  await screen.findByText("T-2"); // the last update received, at 09:06:30
  now = new Date(2026, 11, 13, 9, 10, 0).getTime();
  await wait(50);
  server.last.serverClose(1006); // the connection drops at 09:10:00
  expect(screen.getByText("Reconnecting. Last update at 09:06:30.")).toBeTruthy();
  expect(document.body.textContent).not.toContain("09:10:00");
  expect(document.body.textContent).not.toContain("09:05:07");
});

// RT-07: the live channel has no presence. A second user on the board, and even a presence frame
// from the server, gives no "who is viewing" indicator.
test("AT-65.6: a board that two users have open shows no presence indicator", async () => {
  const store = new Store([card(1, "todo")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveBoardOfB(fetchMock);
  // A opens the same board and moves a card. B receives the change only
  store.update(card(1, "todo").id, { status: "blocked", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "blocked", change: "workflow" });
  server.last.frame({ type: "presence", sub, users: [{ id: "0190-user-a", name: "Olive Other" }] });
  await waitFor(() => expect(displayIds(/^Blocked/)).toEqual(["T-1"]));
  await wait(100);
  const text = document.body.textContent ?? "";
  expect(text).not.toContain("Olive Other");
  expect(text).not.toMatch(/viewing|watching|online|is here|also here|presence|active now/i);
  const labelled = [...document.querySelectorAll("[aria-label],[title]")].map(
    (element) => `${element.getAttribute("aria-label") ?? ""} ${element.getAttribute("title") ?? ""}`,
  );
  // Control: the label scan reads real labels, and the connection stays live after the frame.
  expect(labelled.length).toBeGreaterThan(0);
  expect(screen.getByText("Live")).toBeTruthy();
  expect(labelled.join(" ")).not.toMatch(/viewing|watching|online|presence/i);
  // The client asks the server for no presence either: it sends hello and the subscribes only.
  // Packet 153: the board header also subscribes to the project page topic.
  expect(server.last.sent.map((message) => message.type)).toEqual(["hello", "subscribe", "subscribe"]);
  expect(server.last.sent.slice(1).map((message) => message.topic)).toEqual([BOARD_TOPIC, `project:${PROJECT_ID}`]);
});

function taskOf(cards: TaskCard[]): Task {
  const shown = cards.find((each) => each.id === TASK_ID) as TaskCard;
  return {
    id: TASK_ID,
    display_id: "T-30",
    title: shown.title,
    description: "First draft",
    status: shown.status,
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    team: shown.team,
    assignees: shown.assignees,
    detail_revision: 1,
    workflow_revision: shown.workflow_revision,
    scope_revision: shown.scope_revision,
    change_revision: 3,
    updated_by: ADA,
  };
}

// B has the board and the task page open together, each in its own part of the page.
async function boardAndTask(store: Store, fetchMock: ReturnType<typeof stubApi>) {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  const server = new FakeServer();
  const client = newClient(server);
  render(
    <LiveContext.Provider value={client}>
      <div data-testid="board">
        <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </div>
      <div data-testid="task">
        <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </div>
    </LiveContext.Provider>,
  );
  const boardView = screen.getByTestId("board");
  const taskView = screen.getByTestId("task");
  await within(taskView).findByRole("heading", { level: 2, name: `${store.task?.title} (T-30)` });
  await within(boardView).findByText("T-30");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  await within(boardView).findByText("Live");
  return { server, boardView, taskView };
}

const T30 = (): TaskCard => ({ ...card(30, "todo"), id: TASK_ID, title: "Write docs", assignees: [ADA] });

// RT-07: a real reconnect through the backoff timer of the LiveClient, not an online event. A
// saves through the API routes of the store while B is offline, and the answers of B come from
// the same store. The edit and the move routes change both the card and the task detail.
test("AT-65.9: after a real reconnect, the board and the task page of B both match the state that A saved", async () => {
  const store = new Store([T30(), card(1, "todo")]);
  store.task = taskOf(store.cards);
  const fetchMock = stubApi({
    ...store.routes(),
    [`PATCH /api/v1/tasks/${TASK_ID}`]: (init) => {
      const change = JSON.parse(String(init?.body)) as { title: string; description: string };
      store.update(TASK_ID, { title: change.title });
      store.task = { ...taskOf(store.cards), description: change.description, detail_revision: 2, change_revision: 4 };
      return json(store.task);
    },
    [`POST /api/v1/tasks/${TASK_ID}/move`]: (init) => {
      const answer = store.move(TASK_ID, init);
      if (answer.ok && store.task !== null) {
        const { status, workflow_revision } = store.find(TASK_ID);
        store.task = { ...store.task, status, workflow_revision, change_revision: store.task.change_revision + 1 };
      }
      return answer;
    },
  });
  const { server, boardView, taskView } = await boardAndTask(store, fetchMock);
  // Control: the old title and description show before the reconnect
  expect(within(boardView).getByText("Write docs")).toBeTruthy();
  expect(within(taskView).getByText("First draft")).toBeTruthy();
  server.last.serverClose(1006); // the connection of B drops
  expect(within(boardView).getByText(/^Reconnecting/)).toBeTruthy();
  // A saves an edit and moves the task while B is offline
  await act(async () => {
    const edit = await fetch(`/api/v1/tasks/${TASK_ID}`, {
      method: "PATCH",
      body: JSON.stringify({ title: "Saved by A", description: "Second draft" }),
    });
    const move = await fetch(`/api/v1/tasks/${TASK_ID}/move`, {
      method: "POST",
      body: JSON.stringify({ status: "done", expected_workflow_revision: 1 }),
    });
    expect([edit.status, move.status]).toEqual([200, 200]);
  });
  expect(store.task).toMatchObject({ title: "Saved by A", description: "Second draft", status: "done" });
  expect(server.sockets).toHaveLength(1);
  // The LiveClient reconnects on its own after its first backoff step of 1 second
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  server.accept();
  await within(taskView).findByRole("heading", { level: 2, name: "Saved by A (T-30)" });
  await waitFor(() => expect(within(region(/^Done/)).queryByText("T-30")).not.toBeNull());
  // Both views match the saved state of the store
  const saved = store.find(TASK_ID);
  expect(saved).toMatchObject({ title: "Saved by A", status: "done", workflow_revision: 2 });
  expect(within(cardOf("T-30")).getByText(saved.title)).toBeTruthy();
  expect(displayIds(/^To Do/)).toEqual(["T-1"]);
  expect(taskView.querySelector(".task-facts dd")?.textContent).toBe("Done");
  expect(within(taskView).getByText("Second draft")).toBeTruthy();
  expect(within(boardView).queryByText("Write docs")).toBeNull();
  expect(within(taskView).queryByText("First draft")).toBeNull();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
  await within(boardView).findByText("Live");
});

// AT-90.1 is the setup: B disconnects, loses access to the project, and reconnects.
test("AT-90.3, AT-90.4: a reconnect after access loss refetches the board and the task page, and no project data shows", async () => {
  const store = new Store([T30(), { ...card(1, "todo"), title: "Secret card" }]);
  store.task = taskOf(store.cards);
  const fetchMock = stubApi(store.routes());
  const { server, boardView, taskView } = await boardAndTask(store, fetchMock);
  const secrets = ["Write docs", "Secret card", "Website relaunch", "P-7", "T-1", "T-30", "First draft", "Ada Lovelace"];
  // Control: every project text that the check below looks for shows before the access loss
  for (const text of secrets) {
    expect(document.body.textContent, text).toContain(text);
  }
  expect(screen.getByRole("region", { name: /^To Do/ })).toBeTruthy();
  server.last.serverClose(1006);
  store.lost = true; // an administrator removes the membership while B is offline
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  const socket = server.last;
  socket.open();
  // The server answers each subscribe to a lost view with the non-disclosing not_found error.
  // Packet 153: the board header subscribes to the project page topic too.
  await waitFor(() => expect(socket.sent.filter((message) => message.type === "subscribe")).toHaveLength(3));
  socket.frame({ type: "error", sub: socket.subOf(BOARD_TOPIC), code: "not_found" });
  socket.frame({ type: "error", sub: socket.subOf(TASK_TOPIC), code: "not_found" });
  // AT-90.3: each open view refetches
  await within(boardView).findByText("This project was not found.");
  await within(taskView).findByText("This task was not found.");
  expect(callsTo(fetchMock, BOARD).length).toBeGreaterThanOrEqual(3);
  expect(callsTo(fetchMock, TASK).length).toBeGreaterThanOrEqual(3);
  // AT-90.4: no data of the project on the board or the task page
  await wait(400);
  const text = document.body.textContent ?? "";
  for (const secret of secrets) {
    expect(text, secret).not.toContain(secret);
  }
  expect(screen.queryByRole("region", { name: /^To Do/ })).toBeNull();
});
