// Packet 081 (I3-05): the live team board, with a real LiveClient on a fake socket. The team board
// uses the rules of the live project board (packet 029) on `team-board:{team_id}`: AT-62 (team),
// AT-65 and AT-66 (regression on a team board), AT-86 (departure), AT-107 (team board part).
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
  type Handler,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  card,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TEAM_ID = PLATFORM.id;
const BASE = `/api/v1/teams/${TEAM_ID}/board`;
const BOARD = `GET ${BASE}?done=recent`;
const TOPIC = `team-board:${TEAM_ID}`;
const column = (status: string) => `GET ${BASE}/columns/${status}?done=recent&limit=50`;
const MARKER = "X-PM-Interaction";
const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };

let clients: LiveClient[] = [];

beforeEach(() => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function teamCard(n: number, status: TaskCard["status"], project: typeof WEBSITE | null = WEBSITE): TaskCard {
  return { ...card(n, status), project };
}

function teamBoard(cards: TaskCard[]): TeamBoardData {
  const { columns, done_window } = board(cards);
  return { team: PLATFORM, columns, done_window };
}

function page(cards: TaskCard[], status: string) {
  return { status, items: cards, total: cards.length, next_cursor: null, done_window: null };
}

function titles(name: RegExp): string[] {
  return within(screen.getByRole("region", { name }))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));

const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });
const item = (displayId: string) => screen.getByText(displayId).closest("li") as HTMLElement;

// Packet 095 (AT-101, watcher 3): To Do counts 3 cards and the board loaded its first page only.
function withNextPage(loaded: TeamBoardData): TeamBoardData {
  const columns = loaded.columns.map((each) =>
    each.status === "todo" ? { ...each, total: 3, next_cursor: "next" } : each,
  );
  return { ...loaded, columns };
}

// The team board shows its first answer, the connection opens and the server confirms the
// team board subscription. The board then loads again (RT-07).
async function liveTeamBoard(fetchMock: ReturnType<typeof stubApi>) {
  const server = new FakeServer();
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
  render(
    <LiveContext.Provider value={client}>
      <TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(TOPIC) };
}

// AT-62 (team), AT-66 (RT-05): a column.changed frame reloads the team board column once after
// the 300 ms window. The background reload sends no activity marker
test("a team board frame reloads the column once, without the activity marker", async () => {
  const [one, two] = [teamCard(1, "todo"), teamCard(2, "todo", null)];
  const fetchMock = stubApi({
    [BOARD]: answers(teamBoard([one, two])),
    [column("todo")]: answers(page([two, one], "todo")),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  expect(titles(/^To Do/)).toEqual(["T-1", "T-2"]);
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2", "T-1"]));
  await wait(400);
  const calls = callsTo(fetchMock, column("todo"));
  expect(calls).toHaveLength(1);
  expect(headersOf(calls[0])[MARKER]).toBeUndefined();
});

// AT-86 (team board departure): task.left_board removes the card and reloads its column
test("task.left_board removes the card from the team board", async () => {
  const [one, two] = [teamCard(1, "todo"), teamCard(2, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(teamBoard([one, two])),
    [column("todo")]: answers(page([two], "todo")),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  server.last.frame({ type: "task.left_board", sub, task_id: one.id });
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2"]));
  expect(screen.queryByText("T-1")).toBeNull();
});

// Packet 095 (AT-101, watcher 3): the departed card is on a page that the board did not load.
// The column with a next page reloads, so its total no longer counts the card
test("AT-101: task.left_board of an unloaded card reloads the column with a next page", async () => {
  const one = teamCard(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: answers(withNextPage(teamBoard([one]))),
    [column("todo")]: answers({ ...page([one], "todo"), total: 2, next_cursor: "next" }),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  expect(screen.getByRole("region", { name: /^To Do \(3\)$/ })).toBeTruthy();
  server.last.frame({ type: "task.left_board", sub, task_id: "unloaded-task" });
  await screen.findByRole("region", { name: /^To Do \(2\)$/ });
  expect(titles(/^To Do/)).toEqual(["T-1"]);
  expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(0);
});

// Packet 095 round 3: the same departure during a drag waits in `heldLeft`. The drop gives it to
// the column reloads, and only then the column with a next page reloads
test("AT-101: a held task.left_board of an unloaded card reloads the column with a next page after the drop", async () => {
  const one = teamCard(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: answers(withNextPage(teamBoard([one]))),
    [column("todo")]: answers({ ...page([one], "todo"), total: 2, next_cursor: "next" }),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  fireEvent.dragStart(item("T-1"), { dataTransfer: dataTransfer() });
  server.last.frame({ type: "task.left_board", sub, task_id: "unloaded-task" });
  await wait(400);
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(0); // held during the drag
  expect(screen.getByRole("region", { name: /^To Do \(3\)$/ })).toBeTruthy();
  fireEvent.dragEnd(item("T-1"), { dataTransfer: dataTransfer() });
  await screen.findByRole("region", { name: /^To Do \(2\)$/ });
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(0);
});

// Packet 095 round 3: every column shows all its cards, so an unloaded card is in none of them.
// No column reloads. A later column frame reloads its column, so the frames reach the board
test("AT-101: task.left_board of an unknown card reloads no column when no column has a next page", async () => {
  const one = teamCard(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: answers(teamBoard([one])),
    [column("todo")]: answers(page([one], "todo")),
    [column("in_progress")]: answers(page([], "in_progress")),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  server.last.frame({ type: "task.left_board", sub, task_id: "unloaded-task" });
  server.last.frame({ type: "column.changed", sub, column: "in_progress", change: "order" });
  await waitFor(() => expect(callsTo(fetchMock, column("in_progress"))).toHaveLength(1));
  await wait(400);
  const reloads = fetchMock.mock.calls.filter(([input]) => String(input).startsWith(`${BASE}/columns/`));
  expect(reloads).toHaveLength(1);
  expect(titles(/^To Do/)).toEqual(["T-1"]);
});

// AT-107 (team board part), AC-29 rules 2 and 3: view.refetch purges the team board at once and
// keeps only what the reload returns
test("view.refetch purges the team board and keeps only what the reload returns", async () => {
  const [one, two] = [teamCard(1, "todo"), teamCard(2, "todo", null)];
  const fetchMock = stubApi({
    [BOARD]: answers(teamBoard([one, two]), teamBoard([one, two]), teamBoard([two])),
  });
  const { server, sub } = await liveTeamBoard(fetchMock);
  server.last.frame({ type: "view.refetch", sub });
  expect(screen.queryByText("T-1")).toBeNull();
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-2"]));
  expect(screen.queryByText("T-1")).toBeNull();
});

// AT-65 (regression on a team board): after a reconnect, the team board subscribes again and
// loads once more, without the activity marker. Nothing is replayed
test("a reconnect subscribes to the team board again and loads it without the marker", async () => {
  const one = teamCard(1, "todo");
  const saved = teamBoard([{ ...one, status: "done" }]);
  const fetchMock = stubApi({ [BOARD]: answers(teamBoard([one]), teamBoard([one]), saved) });
  const { server } = await liveTeamBoard(fetchMock);
  server.last.serverClose(1012);
  await wait(1100);
  server.accept();
  await waitFor(() => expect(titles(/^Done/)).toEqual(["T-1"]));
  expect(server.last.subOf(TOPIC)).toBeTruthy();
  const loads = callsTo(fetchMock, BOARD);
  expect(loads).toHaveLength(3);
  expect(headersOf(loads[2])[MARKER]).toBeUndefined();
  await screen.findByText("Live");
});
