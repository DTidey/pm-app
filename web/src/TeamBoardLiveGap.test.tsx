// Packet 122 (Increment 3 Gap tests, part C): the web tests of the live team board cases. A real
// LiveClient runs on a fake socket. The API answers come from one in-memory store, so a write of
// user A changes what every later read of B returns. The project board tests of packet 080
// (LiveGap.test.tsx) are the model. The API side of the same cases is in
// api/tests/test_live_i3_gap_team_board.py.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { TeamBoard } from "./Board";
import type { TaskCard, TeamBoard as TeamBoardData } from "./boardApi";
import { CARD_DRAG_TYPE } from "./boardDrag";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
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

type Team = typeof PLATFORM;
const STATES = ["todo", "in_progress", "blocked", "done"] as const;
const MARKER = "X-PM-Interaction";
const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const base = (team: Team) => `/api/v1/teams/${team.id}/board`;
const boardKey = (team: Team, extra = "") => `GET ${base(team)}?done=recent${extra}`;
const columnKey = (team: Team, status: string, extra = "", limit = 50) =>
  `GET ${base(team)}/columns/${status}?done=recent${extra}&limit=${limit}`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;

let clients: LiveClient[] = [];

beforeEach(() => {
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

function teamCard(n: number, status: TaskCard["status"], team: Team = PLATFORM): TaskCard {
  return { ...card(n, status), team, project: WEBSITE };
}

function teamBoard(team: Team, cards: TaskCard[]): TeamBoardData {
  const { columns, done_window } = board(cards);
  return { team, columns, done_window };
}

function page(cards: TaskCard[], status: string) {
  return { status, items: cards, total: cards.length, next_cursor: null, done_window: null };
}

// The saved state of the server for one team board. A move checks the expected workflow revision,
// as the move route does (CON-01).
class Store {
  constructor(
    public team: Team,
    public cards: TaskCard[],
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
    const shown = () => this.cards.filter((each) => each.team.id === this.team.id);
    const routes: Record<string, Handler> = { [boardKey(this.team)]: () => json(teamBoard(this.team, shown())) };
    for (const status of STATES) {
      routes[columnKey(this.team, status)] = () =>
        json(page(shown().filter((each) => each.status === status), status));
    }
    for (const each of this.cards) {
      routes[moveKey(each)] = (init) => this.move(each.id, init);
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

// B on a team board, with a live connection. The board loads, the connection opens and the
// subscription is confirmed, then the board loads again (RT-07).
async function liveTeamBoardOfB(fetchMock: ReturnType<typeof stubApi>, team: Team = PLATFORM, extra = "") {
  const server = new FakeServer();
  const client = newClient(server);
  render(
    <LiveContext.Provider value={client}>
      <TeamBoard teamId={team.id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByRole("heading", { level: 2, name: new RegExp(team.name) });
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, boardKey(team, extra))).toHaveLength(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(`team-board:${team.id}`) };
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

// The reads of B after the first two board loads carry no user marker: no manual refresh.
function expectNoManualRefresh(fetchMock: ReturnType<typeof stubApi>, team: Team = PLATFORM, extra = "") {
  const reads = fetchMock.mock.calls.slice(2).filter(([, init]) => (init?.method ?? "GET") === "GET");
  expect(reads.length).toBeGreaterThan(0);
  for (const call of reads) {
    expect(headersOf(call)[MARKER]).toBeUndefined();
  }
  expect(callsTo(fetchMock, boardKey(team, extra))).toHaveLength(2);
}

function columnReloads(fetchMock: ReturnType<typeof stubApi>) {
  return fetchMock.mock.calls.filter(([input]) => String(input).startsWith(`${base(PLATFORM)}/columns/`));
}

function drop(target: HTMLElement) {
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
}

test("AT-62.24: the team board card of B shows the assignees that A set, without a manual refresh", async () => {
  const one = teamCard(1, "todo");
  const store = new Store(PLATFORM, [{ ...one, assignees: [ADA] }]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  expect(within(cardOf("T-1")).getByText("Assignees: Ada Lovelace")).toBeTruthy();
  store.update(one.id, { assignees: [ADA, BEA] });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "detail" });
  await waitFor(() => expect(within(cardOf("T-1")).getByText("Assignees: Ada Lovelace, Bea Builder")).toBeTruthy());
  expectNoManualRefresh(fetchMock);
});

test("AT-62.25: a card whose team A changes to Data shows on the Data team board of B, without a manual refresh", async () => {
  const moving = teamCard(1, "todo");
  const store = new Store(DATA, [moving, teamCard(2, "todo", DATA)]);
  const fetchMock = stubApi(store.routes());
  window.history.replaceState(null, "", `/teams/${DATA.id}`);
  const { server, sub } = await liveTeamBoardOfB(fetchMock, DATA);
  expect(displayIds(/^To Do/)).toEqual(["T-2"]);
  store.update(moving.id, { team: DATA, scope_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "scope" });
  await waitFor(() => expect(displayIds(/^To Do/)).toEqual(["T-1", "T-2"]));
  expect(screen.getByRole("heading", { name: "To Do (2)" })).toBeTruthy();
  expectNoManualRefresh(fetchMock, DATA);
});

test("AT-62.29: the dragged team board card of B does not move when A moves it, until B drops it", async () => {
  const one = teamCard(1, "todo");
  const store = new Store(PLATFORM, [one, teamCard(2, "todo")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  fireEvent.dragStart(cardOf("T-1"), { dataTransfer: dataTransfer() });
  store.update(one.id, { status: "blocked", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "blocked", change: "workflow" });
  await wait(500);
  expect(displayIds(/^To Do/)).toEqual(["T-1", "T-2"]);
  expect(displayIds(/^Blocked/)).toEqual([]);
  expect(columnReloads(fetchMock)).toHaveLength(0);
  // B drops the card where it started: the held reloads run, and the card shows where A put it
  drop(region(/^To Do/));
  fireEvent.dragEnd(cardOf("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(displayIds(/^Blocked/)).toEqual(["T-1"]));
  expect(displayIds(/^To Do/)).toEqual(["T-2"]);
  expect(callsTo(fetchMock, moveKey(one))).toHaveLength(0);
});

test("AT-62.30: the dragged team board card of B does not move when A moves other cards, until B drops it", async () => {
  const [one, two, three] = [teamCard(1, "todo"), teamCard(2, "todo"), teamCard(3, "todo")];
  const store = new Store(PLATFORM, [one, two, three]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  fireEvent.dragStart(cardOf("T-2"), { dataTransfer: dataTransfer() });
  store.update(one.id, { status: "in_progress", workflow_revision: 2 });
  store.update(three.id, { status: "in_progress", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "in_progress", change: "workflow" });
  await wait(500);
  expect(displayIds(/^To Do/)).toEqual(["T-1", "T-2", "T-3"]);
  expect(columnReloads(fetchMock)).toHaveLength(0);
  drop(region(/^To Do/));
  fireEvent.dragEnd(cardOf("T-2"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(displayIds(/^In Progress/)).toEqual(["T-1", "T-3"]));
  expect(displayIds(/^To Do/)).toEqual(["T-2"]);
});

test("AT-62.31, AT-62.32: a team board drop after a live move of the dragged card gets the CON-01 conflict and does not save", async () => {
  const one = teamCard(1, "todo");
  const store = new Store(PLATFORM, [one, teamCard(2, "in_progress")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  fireEvent.dragStart(cardOf("T-1"), { dataTransfer: dataTransfer() });
  store.update(one.id, { status: "blocked", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "blocked", change: "workflow" });
  await wait(400);
  expect(displayIds(/^To Do/)).toEqual(["T-1"]);
  drop(region(/^In Progress/));
  fireEvent.dragEnd(cardOf("T-1"), { dataTransfer: dataTransfer() });
  // AT-62.31: the move of B goes out with the revision of the drag start and gets the conflict
  expect((await screen.findByRole("alert")).textContent).toBe("This task changed. The board is reloaded.");
  const moves = callsTo(fetchMock, moveKey(one));
  expect(moves).toHaveLength(1);
  expect(bodyOf(moves[0])).toMatchObject({ status: "in_progress", expected_workflow_revision: 1, drop: { board: "team" } });
  // AT-62.32: the move did not save. The server keeps the move of A, and B sees the saved state
  expect(store.find(one.id)).toMatchObject({ status: "blocked", workflow_revision: 2 });
  await waitFor(() => expect(displayIds(/^Blocked/)).toEqual(["T-1"]));
  expect(displayIds(/^In Progress/)).toEqual(["T-2"]);
});

test("AT-62.33: a team board drop after live moves of other cards saves", async () => {
  const [one, two, three] = [teamCard(1, "todo"), teamCard(2, "todo"), teamCard(3, "todo")];
  const store = new Store(PLATFORM, [one, two, three]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  fireEvent.dragStart(cardOf("T-1"), { dataTransfer: dataTransfer() });
  store.update(two.id, { status: "in_progress", workflow_revision: 2 });
  store.update(three.id, { status: "blocked", workflow_revision: 2 });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "in_progress", change: "workflow" });
  server.last.frame({ type: "column.changed", sub, column: "blocked", change: "workflow" });
  await wait(400);
  drop(region(/^In Progress/));
  fireEvent.dragEnd(cardOf("T-1"), { dataTransfer: dataTransfer() });
  expect(await screen.findByText("T-1 moved to In Progress.")).toBeTruthy();
  const moves = callsTo(fetchMock, moveKey(one));
  expect(moves).toHaveLength(1);
  expect(bodyOf(moves[0])).toMatchObject({ status: "in_progress", expected_workflow_revision: 1 });
  expect(store.find(one.id)).toMatchObject({ status: "in_progress", workflow_revision: 2 });
  await waitFor(() => expect(displayIds(/^In Progress/)).toEqual(["T-1", "T-2"]));
  expect(displayIds(/^Blocked/)).toEqual(["T-3"]);
  expect(screen.queryByRole("alert")?.textContent ?? "").toBe("");
});


test("AT-62.34, AT-62.35: a task that no longer matches the team board filter leaves the board of B with a short notice", async () => {
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}?assignment=me`);
  const extra = "&assignment=me";
  const [one, two] = [teamCard(1, "todo"), teamCard(2, "todo")].map((each) => ({ ...each, assignees: [ADA] }));
  let mine = [one, two];
  const fetchMock = stubApi({
    [boardKey(PLATFORM, extra)]: () => json(teamBoard(PLATFORM, mine)),
    [columnKey(PLATFORM, "todo", extra)]: () => json(page(mine, "todo")),
    [`GET /api/v1/tasks/${one.id}`]: () => json({ ...one, assignees: [BEA] }),
    [columnKey(PLATFORM, "todo", extra, 200)]: () => json(page(mine, "todo")),
  });
  const { server, sub } = await liveTeamBoardOfB(fetchMock, PLATFORM, extra);
  expect(displayIds(/^To Do/)).toEqual(["T-1", "T-2"]);
  expect(screen.queryByText(/no longer matches/)).toBeNull();
  // A assigns T-1 to Bea only, so it no longer matches "assigned to me"
  mine = [two];
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "detail" });
  // AT-62.34: the task leaves the team board of B
  await waitFor(() => expect(displayIds(/^To Do/)).toEqual(["T-2"]));
  // AT-62.35: the short notice, which names no task
  const notice = await screen.findByText("A task no longer matches the filters and left the board.");
  expect(notice.textContent).not.toContain("T-1");
  expect(screen.queryByText("T-1")).toBeNull();
  expect(callsTo(fetchMock, `GET /api/v1/tasks/${one.id}`)).toHaveLength(1);
  expectNoManualRefresh(fetchMock, PLATFORM, extra);
});

// Date.now is not frozen: the clock advances between the first load, the last update and the
// drop of the connection, so the indicator can only pass with the time of the last update.
test("AT-62.37: when the connection of B drops, the team board indicator shows Reconnecting with the time of the last update received", async () => {
  let now = new Date(2026, 11, 13, 9, 5, 7).getTime();
  vi.spyOn(Date, "now").mockImplementation(() => now);
  const store = new Store(PLATFORM, [teamCard(1, "todo")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  expect(screen.getByText("Live")).toBeTruthy();
  now = new Date(2026, 11, 13, 9, 6, 30).getTime();
  store.cards = [...store.cards, teamCard(2, "todo")];
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "created" });
  await screen.findByText("T-2"); // the last update received, at 09:06:30
  now = new Date(2026, 11, 13, 9, 10, 0).getTime();
  await wait(50);
  server.last.serverClose(1006); // the connection drops at 09:10:00
  expect(screen.getByText("Reconnecting. Last update at 09:06:30.")).toBeTruthy();
  expect(screen.queryByText("Live")).toBeNull();
  expect(document.body.textContent).not.toContain("09:10:00");
  expect(document.body.textContent).not.toContain("09:05:07");
});

// AT-84.14 (DEC of 2026-12-25): the column invalidation and the refetch are the board outcome. A
// comment frame reloads the column of the card once, with no user marker. The card shows no comment
// count. api/tests/test_live_i3_gap_team_board.py proves the frame and that the task page shows the
// comment.
test("AT-84.14: a comments frame on the team board reloads the column once, and the card shows no comment count", async () => {
  const store = new Store(PLATFORM, [teamCard(1, "todo"), teamCard(2, "in_progress")]);
  const fetchMock = stubApi(store.routes());
  const { server, sub } = await liveTeamBoardOfB(fetchMock);
  const before = cardOf("T-1").textContent;
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "comments" });
  await waitFor(() => expect(callsTo(fetchMock, columnKey(PLATFORM, "todo"))).toHaveLength(1));
  await wait(400);
  expect(columnReloads(fetchMock)).toHaveLength(1);
  expect(headersOf(callsTo(fetchMock, columnKey(PLATFORM, "todo"))[0])[MARKER]).toBeUndefined();
  expect(cardOf("T-1").textContent).toBe(before);
  expect(cardOf("T-1").textContent).not.toMatch(/comment/i);
});
