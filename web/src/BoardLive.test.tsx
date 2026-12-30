// Packet 029 AC3 to AC12: the live project board, with a real LiveClient on a fake socket.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import type { ProjectBoard, TaskCard } from "./boardApi";
import { CARD_DRAG_TYPE, LOST_DRAG } from "./boardDrag";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import {
  CONTRIBUTOR,
  type Handler,
  OWNER,
  PEOPLE_READ,
  PROJECT_ID,
  PROJECT_READ,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  stubApi,
  projectSummary,
  stubViewport,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project-board:${PROJECT_ID}`;
const column = (status: string, extra = "") =>
  `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent${extra}&limit=50`;
const MARKER = "X-PM-Interaction";

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// Answers the reads in order. The last answer repeats.
function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function page(cards: TaskCard[], status: string, total = cards.length) {
  return { status, items: cards, total, next_cursor: null, done_window: null };
}

function renderLive() {
  const server = new FakeServer();
  const signals = { onSessionEnded: vi.fn(), onCheckSession: vi.fn() };
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    ...signals,
  });
  clients.push(client);
  client.start();
  const onSignedOut = vi.fn<() => void>();
  render(
    <LiveContext.Provider value={client}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />
    </LiveContext.Provider>,
  );
  return { server, client, signals };
}

// The board shows its first answer, the connection opens and the server confirms the board
// subscription. The board then loads again (RT-07).
async function liveBoard(fetchMock: ReturnType<typeof stubApi>) {
  const live = renderLive();
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  live.server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("Live");
  return { ...live, sub: live.server.last.subOf(TOPIC) };
}

function changed(socket: FakeServer["last"], sub: string, status: string, change = "order") {
  socket.frame({ type: "column.changed", sub, column: status, change });
}

function titles(name: RegExp): string[] {
  return within(screen.getByRole("region", { name }))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });
const item = (displayId: string) => screen.getByText(displayId).closest("li") as HTMLElement;

// Round 3 (finding 7): the reads that check a departure candidate: the task, then its column
// with the filters of the board, 200 cards for each page.
const taskRead = (task: TaskCard) => `GET /api/v1/tasks/${task.id}`;
const checkPage = (status: string, extra = "", cursor = "") =>
  `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent${extra}&limit=200${cursor}`;

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));

// AC11 (AT-96, live reorder part), AC5, AC12
test("a reorder frame reloads the column in the new order, once for two frames, without the marker", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two, one], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  expect(titles(/^To Do/)).toEqual(["T-1", "T-2"]);
  changed(server.last, sub, "todo");
  changed(server.last, sub, "todo");
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(0);
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2", "T-1"]));
  await wait(400);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  for (const call of [...callsTo(fetchMock, column("todo")), callsTo(fetchMock, BOARD)[1]]) {
    expect(headersOf(call)[MARKER]).toBeUndefined();
  }
});

// AC5: two columns of one move, one unit each. The counts update in place (AT-62)
test("a move gives one reload for each named column, and the counts update in place", async () => {
  const one = card(1, "todo");
  const moved = { ...one, status: "in_progress" as const, workflow_revision: 2 };
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [column("todo")]: answers(page([], "todo")),
    [column("in_progress")]: answers(page([moved], "in_progress")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "workflow");
  changed(server.last, sub, "in_progress", "workflow");
  await screen.findByRole("heading", { name: "In Progress (1)" });
  expect(screen.getByRole("heading", { name: "To Do (0)" })).toBeTruthy();
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(1);
  // AC7: the card moved to another reloaded column, so no departure notice
  expect(screen.getByRole("status").textContent).toBe("");
});

// AC5: a column with a queued unit that has not started gets no second unit
test("a column waiting in the queue gets no second unit, and a frame during its run queues one more", async () => {
  const one = card(1, "todo");
  const held = deferred();
  let reloads = 0;
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [column("todo")]: () => (++reloads === 1 ? held.promise : json(page([one], "todo"))),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(reloads).toBe(1)); // running
  changed(server.last, sub, "todo");
  await wait(400); // a second unit waits behind the first
  changed(server.last, sub, "todo");
  await wait(400); // the same column already waits: no third unit
  held.resolve(json(page([one], "todo")));
  await waitFor(() => expect(reloads).toBe(2));
  await wait(100);
  expect(reloads).toBe(2);
});

// AC5: the reload uses the filters of packet 024 that are current when it starts
test("a live reload keeps the filters of the address", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  const filteredBoard = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent&assignment=me`;
  const reload = column("todo", "&assignment=me");
  const fetchMock = stubApi({
    [filteredBoard]: answers(board([card(1, "todo")])),
    [reload]: answers(page([card(1, "todo")], "todo")),
  });
  const { server } = renderLive();
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, filteredBoard)).toHaveLength(2));
  changed(server.last, server.last.subOf(TOPIC), "todo");
  await waitFor(() => expect(callsTo(fetchMock, reload)).toHaveLength(1));
});

// AC6 (RT-02, AT-62): no card moves under an ongoing drag. The reload runs after the drop
test("a live reload waits while a drag runs, and runs after the drag ends", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  changed(server.last, sub, "todo");
  server.last.frame({ type: "task.left_board", sub, task_id: one.id });
  await wait(500);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(0);
  expect(titles(/^To Do/)).toEqual(["T-1", "T-2"]);
  fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2"]));
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
});

// AC7 (RT-02): a card that no longer matches the filter leaves with a short notice
test("a card that leaves a filtered board gives the filter notice, which names no task", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  const filteredBoard = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent&assignment=me`;
  const reload = column("todo", "&assignment=me");
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [filteredBoard]: answers(board([one, two])),
    [reload]: answers(page([two], "todo")),
    [taskRead(one)]: () => json(one),
    [checkPage("todo", "&assignment=me")]: answers(page([two], "todo")),
  });
  const { server } = renderLive();
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, filteredBoard)).toHaveLength(2));
  changed(server.last, server.last.subOf(TOPIC), "todo", "detail");
  const status = screen.getByRole("status");
  await waitFor(() =>
    expect(status.textContent).toBe("A task no longer matches the filters and left the board."),
  );
  expect(status.textContent).not.toContain("T-1");
  expect(screen.queryByText("T-1")).toBeNull();
});

// AC7: task.left_board removes the card and reloads its column. No filter: "left this board"
test("task.left_board removes the card, reloads its column and says that a task left", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  server.last.frame({ type: "task.left_board", sub, task_id: one.id });
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("A task left this board."));
  expect(titles(/^To Do/)).toEqual(["T-2"]);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
});

// AC8 (AT-107, Increment 2 part): after a membership removal, the subscription closes. The board
// purges at once and loads again. The load gets the denial
test("subscription.closed purges the board at once and the reload shows the denial", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo")]), board([card(1, "todo")]), { detail: "x" }),
  });
  const gone = deferred();
  let count = 0;
  fetchMock.mockImplementation(async (input) => {
    // Packet 099 round 2: the owner read of the "Project fields" control is no board read.
    if (String(input) === `/api/v1/projects/${PROJECT_ID}`) {
      return json(projectSummary());
    }
    // Packet 109: the field read of the filters and Sort by is no board read either.
    if (String(input).startsWith("/api/v1/fields?")) {
      return json({ items: [], card_field_keys: null });
    }
    count += 1;
    if (String(input).endsWith("/board?done=recent") && count >= 3) {
      return gone.promise;
    }
    return json(board([card(1, "todo")]));
  });
  const live = renderLive();
  await screen.findByText("T-1");
  live.server.accept();
  await waitFor(() => expect(count).toBe(2));
  await screen.findByText("Live");
  live.server.last.frame({ type: "subscription.closed", sub: live.server.last.subOf(TOPIC), reason: "access" });
  // At once, before the reload answers: no card, the notice, no indicator
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByRole("region", { name: /^To Do/ })).toBeNull();
  expect(screen.getByRole("status").textContent).toBe("The board is loading again.");
  expect(screen.queryByText("Live")).toBeNull();
  gone.resolve(json({ detail: "not found" }, 404));
  await screen.findByText("This project was not found.");
  expect(screen.queryByText("T-1")).toBeNull();
  // No ok load, so no new subscribe of the board (packet 153: the header has its own topic)
  expect(live.server.last.sent.filter((m) => m.type === "subscribe" && m.topic === TOPIC)).toHaveLength(1);
});

// AC8 (AT-107): the drag is cancelled with the lost-drag notice
test("subscription.closed during a drag ends the drag with the lost-drag notice", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([card(1, "todo"), card(2, "todo")])) });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  expect(screen.getByRole("status").textContent).toBe(LOST_DRAG);
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  // The board is readable again: it subscribes again after the ok load
  await waitFor(() => expect(server.last.sent.filter((m) => m.type === "subscribe")).toHaveLength(2));
  expect(server.last.sent.at(-1)).toMatchObject({ type: "subscribe", topic: TOPIC });
  expect(screen.queryByText(/^T-1$/)?.closest("li")?.className).toBe("card");
});

// AC8 (AC-29 rules 2-4, DEC-37.11 web test): view.refetch drops the queued reloads, purges and
// loads again. The board shows only what the reload returns
test("view.refetch drops the queued reloads, purges the board and keeps only what the reload returns", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [taskRead(one)]: () => json(one),
    [checkPage("todo")]: answers(page([two], "todo")),
    [BOARD]: answers(board([one, two]), board([one, two]), board([two])),
    [column("todo")]: answers(page([one, two], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo"); // a debounced reload of the old authority
  server.last.frame({ type: "view.refetch", sub });
  expect(screen.queryByText("T-1")).toBeNull();
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2"]));
  await wait(400);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(0);
  expect(titles(/^To Do/)).toEqual(["T-2"]);
});

// AC8: after error, no new subscribe on the same connection
test("an error answer purges and does not subscribe again on the same connection", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([card(1, "todo")])) });
  const { server, sub } = await liveBoard(fetchMock);
  server.last.frame({ type: "error", sub, code: "not_found" });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  await screen.findByText("T-1");
  await wait(50);
  expect(server.last.sent.filter((m) => m.type === "subscribe" && m.topic === TOPIC)).toHaveLength(1);
  expect(screen.getByText("Reconnecting.", { exact: false })).toBeTruthy();
});

// AC4 (RT-02, KX-01): Live, or Reconnecting with the time of the last update
test("the indicator shows Live, then Reconnecting with the time of the last update", async () => {
  vi.spyOn(Date, "now").mockReturnValue(new Date(2026, 11, 13, 9, 5, 7).getTime());
  const fetchMock = stubApi({ [BOARD]: answers(board([card(1, "todo")])) });
  const { server } = await liveBoard(fetchMock);
  const indicator = screen.getByText("Live");
  expect(indicator.getAttribute("role")).toBeNull();
  expect(indicator.closest("[aria-live]")).toBeNull();
  server.last.serverClose(1006);
  expect(screen.getByText("Reconnecting. Last update at 09:05:07.")).toBeTruthy();
  vi.restoreAllMocks();
});

// AC3, AC9 (RT-07, AT-65): a close drops the debounced reload. After the reconnect, the board
// loads again once and matches the saved state. Nothing is replayed
test("a reconnect drops the reloads of the old connection and loads the board again", async () => {
  const one = card(1, "todo");
  const saved = board([{ ...one, status: "done" }, card(2, "blocked")]);
  const fetchMock = stubApi({
    [BOARD]: answers(board([one]), board([one]), saved),
    [column("todo")]: answers(page([], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  server.last.serverClose(1012);
  await wait(1100); // the 300 ms window passed, and the first retry starts after 1 second
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(0);
  expect(server.sockets).toHaveLength(2);
  server.accept();
  await waitFor(() => expect(titles(/^Done/)).toEqual(["T-1"]));
  expect(titles(/^Blocked/)).toEqual(["T-2"]);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
  expect(headersOf(callsTo(fetchMock, BOARD)[2])[MARKER]).toBeUndefined();
  await screen.findByText("Live");
});

// AC3 (AT-65 long outage, AT-132): the server restarts and refuses the first attempts. After a
// long outage with many changes, one load gives the saved state
test("a server restart with refused attempts ends with one load of the saved state", async () => {
  const many = Array.from({ length: 30 }, (_, n) => card(n + 10, n % 2 === 0 ? "done" : "blocked"));
  const fetchMock = stubApi({ [BOARD]: answers(board([card(1, "todo")]), board([card(1, "todo")]), board(many)) });
  const { server, signals } = await liveBoard(fetchMock);
  server.last.serverClose(1012);
  for (let attempt = 0; attempt < 3; attempt++) {
    await waitFor(() => expect(server.sockets).toHaveLength(attempt + 2), { timeout: 5000 });
    server.last.serverClose(1006); // the restarting server refuses the handshake
  }
  await waitFor(() => expect(signals.onCheckSession).toHaveBeenCalledTimes(3));
  await waitFor(() => expect(server.sockets).toHaveLength(5), { timeout: 10000 });
  server.accept();
  await waitFor(() => expect(screen.getByRole("heading", { name: "Done (15)" })).toBeTruthy());
  expect(screen.getByRole("heading", { name: "Blocked (15)" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "To Do (0)" })).toBeTruthy();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
}, 20000);

// AC3 (AT-90, client part): after a reconnect, a board that the user can no longer read shows the
// denial and no card of the project
test("a reconnect to a lost board shows the denial and removes every card", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo")]), board([card(1, "todo")]), { detail: "x" }),
  });
  fetchMock.mockImplementation(async () =>
    callsTo(fetchMock, BOARD).length >= 3 ? json({ detail: "not found" }, 404) : json(board([card(1, "todo")])),
  );
  const { server } = await liveBoard(fetchMock);
  server.last.serverClose(1006);
  await wait(1100);
  server.last.open();
  server.last.frame({ type: "error", sub: server.last.subOf(TOPIC), code: "not_found" });
  await screen.findByText("This project was not found.");
  expect(screen.queryByText("T-1")).toBeNull();
});

// AC9 (AT-108, AC-29 rule 4): a 4001 close drops the queued reloads. No queued board read goes out
test("a 4001 close reports the session end and no queued reload goes out after it", async () => {
  const one = card(1, "todo");
  const held = deferred();
  let reloads = 0;
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [column("todo")]: () => (++reloads === 1 ? held.promise : json(page([one], "todo"))),
    [column("blocked")]: () => json(page([], "blocked")),
  });
  const { server, sub, signals } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(reloads).toBe(1)); // in flight
  changed(server.last, sub, "blocked");
  await wait(400); // the blocked unit waits in the queue
  changed(server.last, sub, "todo"); // a debounced frame
  server.last.serverClose(4001);
  expect(signals.onSessionEnded).toHaveBeenCalledTimes(1);
  held.resolve(json(page([one], "todo")));
  await wait(500);
  expect(reloads).toBe(1);
  expect(callsTo(fetchMock, column("blocked"))).toHaveLength(0);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  expect(server.sockets).toHaveLength(1);
});

// AC10 (AT-31, KX-09): a live reload keeps the focus and announces nothing in an alert
test("a live reload keeps the focus on a control that stays on the page", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two, { ...one, title: "Renamed" }], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  const button = within(screen.getByRole("group", { name: "Move T-2 to" })).getByRole("button", {
    name: "Blocked",
  });
  button.focus();
  changed(server.last, sub, "todo", "detail");
  await screen.findByText("Renamed");
  expect(document.activeElement).toBe(button);
  expect(screen.queryByRole("alert")).toBeNull();
});

// AC5 (KX-09): the narrow column selector counts follow a live reload
test("on the narrow view, the column counts follow a live reload", async () => {
  stubViewport(true);
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo")])),
    [column("todo")]: answers(page([card(1, "todo"), card(2, "todo")], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  const select = screen.getByRole("combobox", { name: "Column" });
  expect(within(select).getByRole("option", { name: "To Do (1)" })).toBeTruthy();
  changed(server.last, sub, "todo", "created");
  await waitFor(() => expect(within(select).getByRole("option", { name: "To Do (2)" })).toBeTruthy());
});

// AC4: a board without a live client shows no indicator
test("a board without a live client shows no indicator", async () => {
  stubApi({ [BOARD]: answers(board([card(1, "todo")])) });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByText("T-1");
  expect(screen.queryByText("Live")).toBeNull();
  expect(screen.queryByText(/^Reconnecting/)).toBeNull();
});

// AC5: a queued Load more after a live reload uses the fresh cursor of the reload
test("Load more after a live reload uses the cursor of the reload", async () => {
  const cards = [card(1, "todo"), card(2, "todo")];
  const fresh = { ...page(cards, "todo", 4), next_cursor: "fresh" };
  const more = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&cursor=fresh`;
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards, { todo: 3 }, { todo: "old" })),
    [column("todo")]: answers(fresh),
    [more]: answers({ ...page([card(3, "todo"), card(4, "todo")], "todo", 4), next_cursor: null }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "created");
  await screen.findByText("2 of 4 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  await screen.findByText("T-4");
  expect(callsTo(fetchMock, more)).toHaveLength(1);
});

// AC5 (packet 024): a filter change drops a queued live unit. The load of the new filter runs
test("a filter change drops a queued live reload, and the board loads the new filter", async () => {
  const one = card(1, "todo");
  const held = deferred();
  const filtered = `${BOARD}&q=one`;
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [filtered]: answers(board([one])),
    [column("todo")]: () => held.promise,
    [column("blocked")]: () => json(page([], "blocked")),
    [`GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`]: () =>
      json({ items: [], total: 0, next_cursor: null }),
    ["GET /api/v1/teams?limit=200"]: () => json({ items: [] }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1)); // in flight
  changed(server.last, sub, "blocked");
  await wait(400); // the blocked unit waits behind it
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  fireEvent.change(screen.getByLabelText("Title or ID"), { target: { value: "one" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  held.resolve(json(page([one], "todo")));
  await waitFor(() => expect(callsTo(fetchMock, filtered)).toHaveLength(1));
  await wait(100);
  expect(callsTo(fetchMock, column("blocked"))).toHaveLength(0);
});

// ---- Round 2 of packet 029 (Codex review of 6c49699) ----

const TEAMS = "GET /api/v1/teams?limit=200";
const PERSON = { id: "0190-person-9", name: "Petra Private" };

// Round 2 (finding 3, AC-29 rule 3): the purge also clears the create form, its project notes and
// the filter options. The membership removal gives a 404 on the reload.
// Generalising check: every protected text of every read answer is gone from the page.
test("a purge with the create form and the filters open leaves no text of any read answer", async () => {
  const secret = { ...card(1, "todo"), title: "Secret plan" };
  let denied = false;
  const fetchMock = stubApi({
    [BOARD]: () => (denied ? json({ detail: "not found" }, 404) : json(board([secret]))),
    [PROJECT_READ]: () => (denied ? json({}, 404) : json(projectSummary("restricted"))),
    [PEOPLE_READ]: () =>
      denied ? json({}, 404) : json({ items: [PERSON], total: 1, next_cursor: null }),
    [TEAMS]: () => json({ items: [{ id: "0190-team-9", name: "Hidden team", retired: false }] }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await screen.findByText("Hidden team");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByText(/Project owner: Olive Owner/);
  const required = [secret.title, "Website relaunch", OWNER.name, "Hidden team"];
  for (const text of required) {
    expect(document.body.textContent).toContain(text);
  }
  // Every protected text that a read answer put on the page, also the people of the pickers
  const shown = [...required, PERSON.name].filter((text) => document.body.textContent?.includes(text));
  denied = true;
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  await screen.findByText("This project was not found.");
  await wait(100);
  const page = document.body.textContent ?? "";
  for (const text of shown) {
    expect(page, `"${text}" after the purge`).not.toContain(text);
  }
  expect(screen.queryByRole("heading", { name: "Before you save" })).toBeNull();
});

// Round 2 (finding 4): every close drops the queued and the held reloads of the old connection.
// Generalising check: each close code that reconnects, for a queued unit and for a held reload.
test.each([1006, 1012, 4002, 4003])(
  "a %i close drops a queued reload and a drag-held reload of the old connection",
  async (code) => {
    const [one, two] = [card(1, "todo"), card(2, "todo")];
    const held = deferred();
    let todo = 0;
    const fetchMock = stubApi({
      [BOARD]: answers(board([one, two])),
      [column("todo")]: () => (++todo === 1 ? held.promise : json(page([one, two], "todo"))),
      [column("blocked")]: () => json(page([], "blocked")),
      [column("done")]: () => json(page([], "done")),
    });
    const { server, sub } = await liveBoard(fetchMock);
    changed(server.last, sub, "todo");
    await waitFor(() => expect(todo).toBe(1)); // in flight
    changed(server.last, sub, "blocked");
    await wait(400); // the blocked unit waits in the queue
    server.last.serverClose(code);
    held.resolve(json(page([one, two], "todo")));
    await wait(100);
    expect(callsTo(fetchMock, column("blocked"))).toHaveLength(0);
    // A held reload: a frame during a drag, then a close, then the drop
    fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
    window.dispatchEvent(new Event("online")); // reconnect at once
    server.accept();
    changed(server.last, server.last.subOf(TOPIC), "done");
    await wait(400);
    server.last.serverClose(code);
    fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
    await wait(200);
    expect(callsTo(fetchMock, column("done"))).toHaveLength(0);
  },
);

// Round 2 (finding 5): a deferred full load after the drop decides the held departures.
// Generalising check: each kind of held work, with and without a deferred load.
test.each([
  ["a held task.left_board", false, "left"],
  ["a held task.left_board and a deferred load", true, "left"],
  ["a held column reload", false, "column"],
  ["a held column reload and a deferred load", true, "column"],
])("%s gives the departure notice once after the drop", async (_name, deferredLoad, kind) => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [taskRead(one)]: () => json(one),
    [checkPage("todo")]: answers(page([two], "todo")),
    [BOARD]: answers(board([one, two]), board([one, two]), board([two])),
    [column("todo")]: answers(page([two], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-2"), { dataTransfer: dataTransfer() });
  if (deferredLoad) {
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
  }
  if (kind === "left") {
    server.last.frame({ type: "task.left_board", sub, task_id: one.id });
  } else {
    changed(server.last, sub, "todo", "detail");
  }
  await wait(400);
  expect(titles(/^To Do/)).toEqual(["T-1", "T-2"]);
  fireEvent.dragEnd(item("T-2"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("A task left this board."));
  expect(titles(/^To Do/)).toEqual(["T-2"]);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(deferredLoad ? 3 : 2);
});

// Round 2 (finding 6): a reorder that brings the 51st card into the first 50 pushes the 50th card
// after the loaded range. That card still matches, so no departure notice
test("a card pushed after the loaded range by a reorder gives no departure notice", async () => {
  const cards = Array.from({ length: 50 }, (_, n) => card(n + 1, "todo"));
  const fifty = page([card(51, "todo"), ...cards.slice(0, 49)], "todo", 51);
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards, { todo: 51 }, { todo: "next" })),
    [column("todo")]: answers({ ...fifty, next_cursor: "next" }),
    // Round 3 (finding 7): the check finds T-50 on the next page, so it still matches
    [taskRead(cards[49])]: () => json(cards[49]),
    [checkPage("todo")]: answers(page([card(51, "todo"), ...cards], "todo", 51)),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await screen.findByText("T-51");
  await wait(50);
  expect(screen.queryByText("T-50")).toBeNull();
  expect(screen.getByRole("status").textContent).toBe("");
});

// Round 2 (finding 6): task.left_board removes the card, but the reload asks for the range that
// the column had before the removal. Generalising check: several column sizes
test.each([3, 50, 60, 100])("task.left_board in a column of %i cards reloads the measured range", async (size) => {
  const cards = Array.from({ length: size }, (_, n) => card(n + 1, "todo"));
  const limit = Math.max(size, 50);
  const reload = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=${limit}`;
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards)),
    [reload]: answers(page(cards.slice(1), "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  server.last.frame({ type: "task.left_board", sub, task_id: cards[0].id });
  await waitFor(() => expect(callsTo(fetchMock, reload)).toHaveLength(1));
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("A task left this board."));
});

// Round 2 (finding 7, AT-31): while the reload is in flight, the focused button keeps the focus.
// It is not disabled, it is inactive (aria-disabled), and a click sends nothing
test("a focused Move to button keeps the focus during a held live reload and after it", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  const button = () =>
    within(screen.getByRole("group", { name: "Move T-2 to" })).getByRole("button", { name: "Blocked" });
  button().focus();
  changed(server.last, sub, "todo", "detail");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1));
  expect(document.activeElement).toBe(button());
  // Packet 119: the start of background work renders in a transition (packet 091), so it can
  // commit after the read went out. The click must come after it.
  await waitFor(() => expect(button().getAttribute("aria-disabled")).toBe("true"));
  expect(document.activeElement).toBe(button());
  expect((button() as HTMLButtonElement).disabled).toBe(false);
  fireEvent.click(button());
  held.resolve(json(page([two, { ...one, title: "Renamed" }], "todo")));
  await screen.findByText("Renamed");
  expect(document.activeElement).toBe(button());
  expect(button().getAttribute("aria-disabled")).toBeNull();
  expect(fetchMock.mock.calls.some(([, init]) => init?.method === "POST")).toBe(false);
});

// Round 2 (finding 7): generalising check. During any background work (a live reload, a focus
// load, a reconnect load) no board control becomes disabled
test.each(["live reload", "focus load", "reconnect load"])(
  "no board control becomes disabled during a %s",
  async (work) => {
    const cards = [card(1, "todo"), card(2, "todo"), card(3, "blocked")];
    const held = deferred();
    let boards = 0;
    const fetchMock = stubApi({
      [BOARD]: () => (++boards >= 3 ? held.promise : json(board(cards, {}, { todo: "more" }))),
      [column("todo")]: () => held.promise,
    });
    const { server, sub } = await liveBoard(fetchMock);
    const disabled = () =>
      screen
        .getAllByRole("button")
        .filter((button) => (button as HTMLButtonElement).disabled)
        .map((button) => button.getAttribute("aria-label") ?? button.textContent);
    const before = disabled();
    if (work === "live reload") {
      changed(server.last, sub, "todo");
      await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1));
    } else if (work === "focus load") {
      act(() => {
        window.dispatchEvent(new Event("focus"));
      });
      await waitFor(() => expect(boards).toBe(3));
    } else {
      server.last.serverClose(1012);
      window.dispatchEvent(new Event("online"));
      server.accept();
      await waitFor(() => expect(boards).toBe(3));
    }
    expect(disabled()).toEqual(before);
    held.resolve(json(board(cards)));
  },
);

// ---- Round 3 of packet 029 (Codex review of 36eeaf3) ----

const TEAM_PAGE = () =>
  json({ items: [{ id: "0190b000-0000-7000-8000-000000000001", name: "Platform", retired: false, description: null }], total: 1, next_cursor: null });

// Round 3 (finding 1): a Create queued behind a read does not go out after view.refetch closes the
// form. The purge starts a new access generation, and the queued write does not start
test("a create queued behind a held read does not go out after a view.refetch", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo")])),
    [column("todo")]: () => held.promise,
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => json({ display_id: "T-9" }, 201),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Queued create" } });
  changed(server.last, sub, "todo");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1)); // held
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  server.last.frame({ type: "view.refetch", sub });
  held.resolve(json(page([card(1, "todo")], "todo")));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  await wait(100);
  expect(callsTo(fetchMock, "POST /api/v1/tasks")).toHaveLength(0);
});

// Round 3 (finding 1): a reorder that answers after a purge does not announce the card again
test("a reorder that answers after a purge announces nothing of the old card", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const write = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [`POST /api/v1/tasks/${two.id}/reorder`]: () => write.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Move T-2 up" }));
  await waitFor(() => expect(callsTo(fetchMock, `POST /api/v1/tasks/${two.id}/reorder`)).toHaveLength(1));
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  write.resolve(json({ ...two }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  await wait(100);
  expect(screen.getByRole("status").textContent).toBe("The board is loading again.");
  expect(document.body.textContent).not.toContain("T-2 moved");
});

// Round 3 (finding 5): the full load after `subscribed` belongs to its connection and its access
// generation. Generalising check: a socket close and a purge, for a queued and a deferred load
test.each([
  ["queued", "socket close"],
  ["queued", "purge"],
  ["deferred by a drag", "socket close"],
  ["deferred by a drag", "purge"],
])("a %s live full load does not run after a %s", async (where, change) => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const held = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    [BOARD]: () => {
      boards += 1;
      return json(board([one, two]));
    },
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  const before = boards;
  if (where === "queued") {
    changed(server.last, sub, "todo");
    await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1)); // blocks
  } else {
    fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  }
  server.last.frame({ type: "subscribed", sub }); // a live full load
  if (change === "socket close") {
    server.last.serverClose(1012);
  } else {
    server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  }
  // A purge removes the columns, so the drag ends with them. Otherwise the drag ends here
  if (where !== "queued" && screen.queryByText("T-1") !== null) {
    fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  }
  held.resolve(json(page([one, two], "todo")));
  await wait(200);
  // A purge runs its own load. Nothing else loads the board
  expect(boards - before).toBe(change === "purge" ? 1 : 0);
});

// Round 3 (finding 7): a real filter departure from a paginated column. The reload keeps the
// column incomplete, and the check reads every page: the card no longer matches
test("a filter departure from a paginated column gives the notice after the check", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  const filteredBoard = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent&assignment=me`;
  const cards = Array.from({ length: 50 }, (_, n) => card(n + 1, "todo"));
  const reload = column("todo", "&assignment=me");
  const fetchMock = stubApi({
    [filteredBoard]: answers(board(cards, { todo: 80 }, { todo: "more" })),
    [reload]: answers({ ...page([...cards.slice(1), card(60, "todo")], "todo", 79), next_cursor: "more" }),
    [taskRead(cards[0])]: () => json(cards[0]),
    [checkPage("todo", "&assignment=me")]: answers({ ...page(cards.slice(1), "todo", 79), next_cursor: "p2" }),
    [checkPage("todo", "&assignment=me", "&cursor=p2")]: answers(page([card(60, "todo")], "todo", 79)),
  });
  const { server } = renderLive();
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, filteredBoard)).toHaveLength(2));
  changed(server.last, server.last.subOf(TOPIC), "todo", "detail");
  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toBe("A task no longer matches the filters and left the board."),
  );
  expect(callsTo(fetchMock, checkPage("todo", "&assignment=me", "&cursor=p2"))).toHaveLength(1);
});

// Round 3 (finding 7): a move whose two frames fall in two windows. The first reload misses the
// card, and the check finds it in its new column: no notice
test("a move split over two windows gives no false departure notice", async () => {
  const one = card(1, "todo");
  const moved = { ...one, status: "in_progress" as const, workflow_revision: 2 };
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [column("todo")]: answers(page([], "todo")),
    [column("in_progress")]: answers(page([moved], "in_progress")),
    [taskRead(one)]: () => json(moved),
    [checkPage("in_progress")]: answers(page([moved], "in_progress")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "workflow");
  await waitFor(() => expect(callsTo(fetchMock, checkPage("in_progress"))).toHaveLength(1));
  changed(server.last, sub, "in_progress", "workflow");
  await screen.findByRole("heading", { name: "In Progress (1)" });
  await wait(100);
  expect(screen.getByRole("status").textContent).toBe("");
});

// Round 3 (finding 8): a live reorder makes the focused card first. Its Up button stays focusable
// and inactive, so the focus stays
test("a focused Up button keeps the focus when a live reorder makes its card first", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two, one], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  const up = () => screen.getByRole("button", { name: "Move T-2 up" });
  up().focus();
  changed(server.last, sub, "todo");
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2", "T-1"]));
  expect(document.activeElement).toBe(up());
  expect((up() as HTMLButtonElement).disabled).toBe(false);
  expect(up().getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(up());
  await wait(50);
  expect(fetchMock.mock.calls.some(([, init]) => init?.method === "POST")).toBe(false);
});

// Round 3 (finding 8): a live purge closes a focused create form with no focus restoration
test("a purge that closes a focused create form moves the focus nowhere", async () => {
  const reload = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++boards === 3 ? reload.promise : json(board([card(1, "todo")]))),
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: TEAM_PAGE,
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  expect(document.activeElement).toBe(screen.getByLabelText("Title"));
  server.last.frame({ type: "view.refetch", sub });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  // While the reload waits, no control or heading took the focus
  await wait(50);
  expect(document.activeElement).toBe(document.body);
  reload.resolve(json(board([card(1, "todo")])));
  await screen.findByRole("button", { name: "Create task" });
  expect(document.activeElement).toBe(document.body);
});

// Round 3 (finding 9): the 300 ms window, with fake timers. A second frame inside the window
// does not move it. Nothing at 299 ms, one reload at 300 ms
test("the debounce window ends exactly 300 ms after its first frame", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo")])),
    [column("todo")]: answers(page([card(1, "todo")], "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  try {
    changed(server.last, sub, "todo");
    await vi.advanceTimersByTimeAsync(150);
    changed(server.last, sub, "todo");
    await vi.advanceTimersByTimeAsync(149);
    expect(callsTo(fetchMock, column("todo"))).toHaveLength(0);
    await vi.advanceTimersByTimeAsync(1);
    expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  } finally {
    vi.useRealTimers();
  }
});

// Round 3 (finding 9): a real drop with a held write. The write goes out first, and the held
// reload waits until the write answered
test("a drop sends its write first, and the held live reload goes after the write", async () => {
  const one = card(1, "todo");
  const write = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, card(2, "blocked")])),
    [`POST /api/v1/tasks/${one.id}/move`]: () => write.promise,
    [column("blocked")]: answers(page([card(2, "blocked")], "blocked")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  changed(server.last, sub, "blocked");
  await wait(400);
  fireEvent.dragOver(screen.getByRole("region", { name: /^In Progress/ }), { dataTransfer: dataTransfer() });
  fireEvent.drop(screen.getByRole("region", { name: /^In Progress/ }), { dataTransfer: dataTransfer() });
  fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, `POST /api/v1/tasks/${one.id}/move`)).toHaveLength(1));
  await wait(200);
  expect(callsTo(fetchMock, column("blocked"))).toHaveLength(0);
  write.resolve(json({ ...one, status: "in_progress", workflow_revision: 2 }));
  await waitFor(() => expect(callsTo(fetchMock, column("blocked"))).toHaveLength(1));
  const order = fetchMock.mock.calls.map(([input, init]) => `${init?.method ?? "GET"} ${String(input)}`);
  expect(order.indexOf(`POST /api/v1/tasks/${one.id}/move`)).toBeLessThan(order.indexOf(column("blocked")));
});

// ---- Round 4 of packet 029 (Codex review of d8838dd, David, PM-113 A) ----

// Round 4 (finding 3): a live column reload in flight at a normal socket close applies nothing.
// A complete answer is dropped after it arrives
test("a live column reload in flight at a socket close applies nothing of a complete answer", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1));
  server.last.serverClose(1012);
  held.resolve(json(page([{ ...one, title: "Stale answer" }, two], "todo")));
  await wait(200);
  expect(screen.queryByText("Stale answer")).toBeNull();
});

// Round 4 (finding 3): a paginated answer asks for no further page after the close
test("a live column reload in flight at a socket close applies nothing", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1));
  server.last.serverClose(1012);
  held.resolve(json({ ...page([{ ...one, title: "Stale answer" }], "todo", 60), next_cursor: "more" }));
  await wait(200);
  expect(screen.queryByText("Stale answer")).toBeNull();
  expect(titles(/^To Do/)).toEqual(["T-1", "T-2"]);
  expect(fetchMock.mock.calls.filter(([input]) => String(input).includes("cursor="))).toHaveLength(0);
});

// Round 4 (finding 3): a live full load in flight at a normal socket close applies nothing
test("a live full load in flight at a socket close applies nothing", async () => {
  const held = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++boards === 3 ? held.promise : json(board([card(1, "todo")]))),
  });
  const { server, sub } = await liveBoard(fetchMock);
  server.last.frame({ type: "subscribed", sub }); // a live full load
  await waitFor(() => expect(boards).toBe(3));
  server.last.serverClose(1012);
  held.resolve(json(board([{ ...card(1, "todo"), title: "Stale board" }])));
  await wait(200);
  expect(screen.queryByText("Stale board")).toBeNull();
});

// Round 4 (finding 4, AT-90, AC-29): a REST denial with no socket control yet. The board read of
// a focus answers 404 while the create form and the filters are open. Both close, and the
// denial message stays
test("a denied board read closes the create form and drops the filter options, and keeps the message", async () => {
  let denied = false;
  const fetchMock = stubApi({
    [BOARD]: () => (denied ? json({ detail: "not found" }, 404) : json(board([card(1, "todo")]))),
    [PROJECT_READ]: () => json(projectSummary("restricted")),
    [PEOPLE_READ]: () => json({ items: [PERSON], total: 1, next_cursor: null }),
    [TEAMS]: () => json({ items: [{ id: "0190-team-9", name: "Hidden team", retired: false }] }),
  });
  await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await screen.findByText("Hidden team");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByText(/Project owner: Olive Owner/);
  denied = true;
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText("This project was not found.");
  await wait(100);
  for (const text of ["Hidden team", "Olive Owner", "Website relaunch", "Before you save"]) {
    expect(document.body.textContent, text).not.toContain(text);
  }
});

// Round 4 (finding 6, PM-113 A): every explicit task.left_board gets its notice, also beyond
// the bound of 10 checked cards
test("twelve task.left_board frames give the notice for all twelve", async () => {
  const cards = Array.from({ length: 14 }, (_, n) => card(n + 1, "todo"));
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards)),
    [column("todo")]: answers(page(cards.slice(12), "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  for (const each of cards.slice(0, 12)) {
    server.last.frame({ type: "task.left_board", sub, task_id: each.id });
  }
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("12 tasks left this board."));
  expect(fetchMock.mock.calls.some(([input]) => String(input).startsWith("/api/v1/tasks/"))).toBe(false);
});

// Round 4 (finding 7): a queued column unit records the filter generation. A held read blocks
// the queue. Behind it wait a focus load, then a column unit of the old filter. The filter then
// changes. The focus load starts first and installs the new filtered view. The old column unit
// must not reload its column with the new filter
test("a queued column reload of an older filter does not run after the filter changes", async () => {
  const one = card(1, "todo");
  const blocker = deferred();
  const filtered = `${BOARD}&q=one`;
  let todo = 0;
  const fetchMock = stubApi({
    [BOARD]: answers(board([one])),
    [filtered]: answers(board([one])),
    [column("blocked")]: () => blocker.promise,
    [column("todo")]: () => {
      todo += 1;
      return json(page([one], "todo"));
    },
    [column("todo", "&q=one")]: () => {
      todo += 1;
      return json(page([one], "todo"));
    },
    [`GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`]: () =>
      json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: () => json({ items: [] }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await wait(50);
  changed(server.last, sub, "blocked");
  await waitFor(() => expect(callsTo(fetchMock, column("blocked"))).toHaveLength(1)); // blocks
  act(() => {
    window.dispatchEvent(new Event("focus")); // a full load waits behind the blocker
  });
  changed(server.last, sub, "todo");
  await wait(400); // the column unit of the old filter waits behind the focus load
  fireEvent.change(screen.getByLabelText("Title or ID"), { target: { value: "one" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  blocker.resolve(json(page([], "blocked")));
  await waitFor(() => expect(callsTo(fetchMock, filtered).length).toBeGreaterThan(0));
  await wait(200);
  expect(todo).toBe(0);
});

// ---- Round 5 of packet 029 (Codex review of 3df2f47, David, PM-114 A) ----

// Round 5 (blocker 2, AC-29, AT-107): a live column reload that the API denies runs the board
// purge, as a denied board read does. No socket control comes.
test.each([
  [403, "You do not have access to this board."],
  [404, "This project was not found."],
])("a live column reload answered %i runs the board purge", async (status, message) => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([{ ...card(1, "todo"), title: "Secret card" }])),
    [column("todo")]: () => json({ detail: "denied" }, status),
    [PROJECT_READ]: () => json(projectSummary("restricted")),
    [PEOPLE_READ]: () => json({ items: [PERSON], total: 1, next_cursor: null }),
    [TEAMS]: () => json({ items: [{ id: "0190-team-9", name: "Hidden team", retired: false }] }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await screen.findByText("Hidden team");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByText(/Project owner: Olive Owner/);
  changed(server.last, sub, "todo");
  await screen.findByText(message);
  await wait(100);
  for (const text of ["Secret card", "Website relaunch", "Hidden team", "Olive Owner", "Before you save"]) {
    expect(document.body.textContent, text).not.toContain(text);
  }
  expect(screen.queryByRole("region", { name: /^To Do/ })).toBeNull();
});

// ---- Round 8 of packet 029 (Codex review of d20eeb2) ----

// Round 8 (finding 3, AC8, AC17): a denied board read or live column reload ends the queued units.
// A Create queued behind the denied read sends nothing, and the denial message stays
test.each([
  ["board read", 403, "You do not have access to this board."],
  ["board read", 404, "This project was not found."],
  ["live column reload", 403, "You do not have access to this board."],
  ["live column reload", 404, "This project was not found."],
])("a %s answered %i ends a queued Create, and the denial message stays", async (kind, status, message) => {
  const held = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++boards === 3 && kind === "board read" ? held.promise : json(board([card(1, "todo")]))),
    [column("todo")]: () => held.promise,
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => json({ display_id: "T-9" }, 201),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Queued create" } });
  if (kind === "board read") {
    act(() => {
      window.dispatchEvent(new Event("focus"));
    });
    await waitFor(() => expect(boards).toBe(3)); // held
  } else {
    changed(server.last, sub, "todo");
    await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1)); // held
  }
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await act(async () => held.resolve(json({ detail: "denied" }, status)));
  await screen.findByText(message);
  await wait(200);
  expect(callsTo(fetchMock, "POST /api/v1/tasks")).toHaveLength(0);
  expect(screen.getByText(message)).toBeTruthy();
});

// ---- Round 9 of packet 029 (Codex review of 8105d42) ----

// Round 9 (Codex item 1, AC5, AC17): a denial ends the queued live units and clears their columns.
// When access comes back on the same socket, a frame for one of those columns reloads it again
test.each([
  [403, "You do not have access to this board."],
  [404, "This project was not found."],
])("after a column reload answered %i, a frame on the same socket reloads a column again", async (status, message) => {
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([card(1, "todo"), card(2, "blocked"), card(3, "in_progress")])),
    [column("todo")]: () => held.promise,
    [column("blocked")]: answers(page([card(2, "blocked")], "blocked")),
    [column("in_progress")]: answers(page([card(3, "in_progress")], "in_progress")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo");
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1)); // held
  changed(server.last, sub, "blocked");
  changed(server.last, sub, "in_progress");
  await wait(400); // both columns now wait behind the held read
  await act(async () => held.resolve(json({ detail: "denied" }, status)));
  await screen.findByText(message);
  act(() => {
    window.dispatchEvent(new Event("focus")); // access is back: the board loads again
  });
  await screen.findByText("T-2");
  expect(callsTo(fetchMock, column("blocked"))).toHaveLength(0);
  changed(server.last, sub, "blocked");
  await waitFor(() => expect(callsTo(fetchMock, column("blocked"))).toHaveLength(1));
});

// Round 9 (Codex item 2, AC8, AC-29): access goes between the live reload and the departure check.
// The column page of the check answers 403 or 404: the board denial applies, and the batch stops
test.each([
  [403, "You do not have access to this board."],
  [404, "This project was not found."],
])("a departure check whose column page answers %i applies the board denial", async (status, message) => {
  const [one, two, three] = [card(1, "todo"), card(2, "todo"), { ...card(3, "todo"), title: "Secret card" }];
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two, three])),
    [column("todo")]: answers(page([three], "todo")),
    [taskRead(one)]: () => json(one),
    [taskRead(two)]: () => json(two),
    [checkPage("todo")]: () => json({ detail: "denied" }, status),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "detail");
  await screen.findByText(message);
  const sent = fetchMock.mock.calls.length;
  await wait(200);
  expect(fetchMock.mock.calls.length, "no request after the denial").toBe(sent);
  expect(callsTo(fetchMock, taskRead(two))).toHaveLength(0);
  expect(callsTo(fetchMock, checkPage("todo"))).toHaveLength(1);
  expect(screen.queryByText("Secret card")).toBeNull();
  expect(screen.getByRole("status").textContent).not.toMatch(/left/);
});

// Round 9 (Codex item 3, AC9, AC17): a drop with a deferred focus refresh and held live work. The
// unit token has no epoch. The socket closes while the first departure lookup waits: no second
// lookup goes out, and no departure notice of the closed connection shows
test("a socket close during a held departure lookup after a drop stops the lookups", async () => {
  const [one, two, three] = [card(1, "todo"), card(2, "blocked"), card(3, "blocked")];
  const moved = { ...one, status: "in_progress" as const, workflow_revision: 2 };
  const lookup = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    // The load after the move still shows both blocked cards. The held load after the drag shows
    // neither, so both are departure candidates
    [BOARD]: () => {
      boards += 1;
      if (boards <= 2) {
        return json(board([one, two, three]));
      }
      return json(board(boards === 3 ? [moved, two, three] : [moved]));
    },
    [`POST /api/v1/tasks/${one.id}/move`]: () => json(moved),
    [taskRead(two)]: () => lookup.promise,
    [taskRead(three)]: () => json(three),
    [checkPage("blocked")]: answers(page([], "blocked")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  changed(server.last, sub, "blocked");
  await wait(400); // held by the drag
  act(() => {
    window.dispatchEvent(new Event("focus")); // deferred by the drag
  });
  const progress = screen.getByRole("region", { name: /^In Progress/ });
  fireEvent.dragOver(progress, { dataTransfer: dataTransfer() });
  fireEvent.drop(progress, { dataTransfer: dataTransfer() });
  fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, taskRead(two))).toHaveLength(1)); // held
  server.last.serverClose(1012);
  await act(async () => lookup.resolve(json(two)));
  await wait(200);
  expect(callsTo(fetchMock, checkPage("blocked"))).toHaveLength(0);
  expect(callsTo(fetchMock, taskRead(three))).toHaveLength(0);
  expect(screen.getByRole("status").textContent).not.toMatch(/left/);
});

// Round 9 (Codex item 4, PM-113 A): the bound of the departure check. Of eleven inferred
// candidates, only ten are read. The eleventh gives no read and no count
test("the departure check reads ten inferred candidates, not the eleventh", async () => {
  const cards = Array.from({ length: 11 }, (_, n) => card(n + 1, "todo"));
  const handlers: Record<string, Handler> = {
    [BOARD]: answers(board(cards)),
    [column("todo")]: answers(page([], "todo")),
    [checkPage("todo")]: answers(page([], "todo")),
  };
  cards.forEach((each) => {
    handlers[taskRead(each)] = () => json(each);
  });
  const fetchMock = stubApi(handlers);
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "detail");
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("10 tasks left this board."));
  expect(cards.map((each) => callsTo(fetchMock, taskRead(each)).length)).toEqual([...Array(10).fill(1), 0]);
});

// Round 9 (Codex item 4, PM-113 A): each candidate reads at most five pages. The sixth page is not
// read, and the candidate gives no notice
test("the departure check reads five pages of a candidate, not the sixth", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const next = (cursor: string) => answers({ ...page([two], "todo", 1200), next_cursor: cursor });
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: answers(page([two], "todo")),
    [taskRead(one)]: () => json(one),
    [checkPage("todo")]: next("p1"),
    [checkPage("todo", "", "&cursor=p1")]: next("p2"),
    [checkPage("todo", "", "&cursor=p2")]: next("p3"),
    [checkPage("todo", "", "&cursor=p3")]: next("p4"),
    [checkPage("todo", "", "&cursor=p4")]: next("p5"),
    [checkPage("todo", "", "&cursor=p5")]: next("p6"),
  });
  const { server, sub } = await liveBoard(fetchMock);
  changed(server.last, sub, "todo", "detail");
  await waitFor(() => expect(callsTo(fetchMock, checkPage("todo", "", "&cursor=p4"))).toHaveLength(1));
  await wait(200);
  expect(callsTo(fetchMock, checkPage("todo", "", "&cursor=p5"))).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe("");
});

// ---- Round 10 of packet 029 (Codex review of c96aba1, David, PM-122 A) ----

// Round 10 (blocker 1): a drop with a deferred focus refresh and held live work. The column page of
// the first departure lookup waits. The socket closes, a new socket opens and queues a column
// reload. The late 403 of the old lookup then arrives: it applies no denial, and the new reload runs
test("a late denial of a departure lookup after a reconnect keeps the reload of the new socket", async () => {
  const [one, two, three] = [card(1, "todo"), card(2, "blocked"), card(3, "blocked")];
  const moved = { ...one, status: "in_progress" as const, workflow_revision: 2 };
  const lookup = deferred();
  let boards = 0;
  const fetchMock = stubApi({
    // The load after the move still shows both blocked cards. The held load after the drag shows
    // neither, so both are departure candidates
    [BOARD]: () => {
      boards += 1;
      if (boards <= 2) {
        return json(board([one, two, three]));
      }
      return json(board(boards === 3 ? [moved, two, three] : [moved]));
    },
    [`POST /api/v1/tasks/${one.id}/move`]: () => json(moved),
    [taskRead(two)]: () => json(two),
    [checkPage("blocked")]: () => lookup.promise,
    [column("in_progress")]: answers(page([moved], "in_progress")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  changed(server.last, sub, "blocked");
  await wait(400); // held by the drag
  act(() => {
    window.dispatchEvent(new Event("focus")); // deferred by the drag
  });
  const progress = screen.getByRole("region", { name: /^In Progress/ });
  fireEvent.dragOver(progress, { dataTransfer: dataTransfer() });
  fireEvent.drop(progress, { dataTransfer: dataTransfer() });
  fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, checkPage("blocked"))).toHaveLength(1)); // held
  server.last.serverClose(1012);
  act(() => {
    window.dispatchEvent(new Event("online"));
  });
  await waitFor(() => expect(server.sockets).toHaveLength(2));
  const socket = server.accept();
  changed(socket, socket.subOf(TOPIC), "in_progress");
  await wait(400); // the reload of the new socket waits behind the lookup
  await act(async () => lookup.resolve(json({ detail: "denied" }, 403)));
  await waitFor(() => expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(1));
  expect(screen.queryByText("You do not have access to this board.")).toBeNull();
  expect(screen.getByText("T-1")).toBeTruthy();
});

// Packet 095 round 3 (AT-101, watcher 3): the project board shares `liveColumns()`. A departed
// card on a page that the board did not load reloads the column with a next page only
test("AT-101: task.left_board of an unloaded card reloads the project board column with a next page", async () => {
  const one = card(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: answers(board([one], { todo: 3 }, { todo: "next" })),
    [column("todo")]: answers({ ...page([one], "todo", 2), next_cursor: "next" }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  expect(screen.getByRole("region", { name: /^To Do \(3\)$/ })).toBeTruthy();
  server.last.frame({ type: "task.left_board", sub, task_id: "unloaded-task" });
  await screen.findByRole("region", { name: /^To Do \(2\)$/ });
  expect(titles(/^To Do/)).toEqual(["T-1"]);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(0);
});

export type { ProjectBoard };
