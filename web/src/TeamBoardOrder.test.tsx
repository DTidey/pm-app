// Packet 079 (I3-03): drag, the drop position and the reorder controls on the team board, through
// the existing API paths with `board: team`. AT-95 (team board parts), AT-139 (team board) and
// AT-92 (team board, P part). KX-04, KX-10 and KX-11 as on the project board.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { TeamBoard } from "./Board";
import type { TaskCard } from "./boardApi";
import { CARD_DRAG_TYPE, STALE_DRAG } from "./boardDrag";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  json,
  pressEnter,
  stubApi,
} from "./testSupport";

const TEAM_ID = PLATFORM.id;
const BASE = `/api/v1/teams/${TEAM_ID}/board`;
const BOARD = `GET ${BASE}?done=recent`;
const SORTED = `${BOARD}&sort=title&dir=asc`;
const TODO_RELOAD = `GET ${BASE}/columns/todo?done=recent&limit=50`;
const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;

function teamCard(n: number, status: TaskCard["status"], project: typeof WEBSITE | null = WEBSITE): TaskCard {
  return { ...card(n, status), project };
}

function teamBoard(cards: TaskCard[]) {
  const { columns, done_window } = board(cards);
  return { team: PLATFORM, columns, done_window };
}

function column(cards: TaskCard[], status: TaskCard["status"] = "todo") {
  const items = cards.filter((item) => item.status === status);
  return { status, items, total: items.length, next_cursor: null, done_window: null };
}

// T-1 is a project card and T-2 an operational card in To Do. T-11 and T-12 are in In Progress.
const [T1, T2, T3] = [teamCard(1, "todo"), teamCard(2, "todo", null), teamCard(3, "todo")];
const [P1, P2] = [teamCard(11, "in_progress"), teamCard(12, "in_progress", null)];
const CARDS = [T1, T2, T3, P1, P2];

beforeEach(() => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderTeamBoard(me: Me = CONTRIBUTOR) {
  render(<TeamBoard teamId={TEAM_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function cardItem(displayId: string): HTMLElement {
  const item = screen.getByText(displayId).closest("li");
  if (item === null) {
    throw new Error(`no card ${displayId}`);
  }
  return item;
}

const dataTransfer = (types = [CARD_DRAG_TYPE]) => ({ setData: vi.fn(), effectAllowed: "", types });

function drag(source: string, target: HTMLElement, types?: string[]) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(target, { dataTransfer: dataTransfer(types) });
  fireEvent.drop(target, { dataTransfer: dataTransfer(types) });
}

function posts(fetchMock: ReturnType<typeof stubApi>) {
  return fetchMock.mock.calls.filter(([, init]) => init?.method === "POST");
}

const todoIds = () =>
  within(screen.getByRole("region", { name: /^To Do/ }))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent);

// AT-95 bullet 1 (team board), KX-10: a drag within a team board column sends one reorder with
// `board: team`, the column and the new neighbours. The column then reloads in the server order.
test("AT-95: a drag within a team board column reorders on the team board", async () => {
  const moved = [T2, T3, T1];
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [reorderKey(T1)]: () => json(T1),
    [TODO_RELOAD]: () => json(column(moved)),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  drag("T-1", cardItem("T-3"));
  await waitFor(() => expect(todoIds()).toEqual(["T-2", "T-3", "T-1"]));
  const [call] = callsTo(fetchMock, reorderKey(T1));
  expect(bodyOf(call)).toEqual({ board: "team", column: "todo", before_id: T3.id });
  expect(screen.getByRole("status").textContent).toBe("T-1 moved to a new place.");
  expect(posts(fetchMock)).toHaveLength(1);
});

// AT-95 bullet 3 (drag on a team board), KX-04, DEC-27: a drop on a card of another column sends
// the move with a drop position on the team board. The server puts the card at the bottom of the
// project board column.
test.each([
  ["onto T-12", () => cardItem("T-12"), { before_id: P1.id, after_id: P2.id }],
  ["onto the column", () => screen.getByRole("region", { name: /^In Progress/ }), { before_id: P2.id }],
])("AT-95: a drop %s of another team board column sends the team drop position", async (_name, target, position) => {
  const moved = { ...T2, status: "in_progress" as const, workflow_revision: 2 };
  let cards = CARDS;
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(cards)),
    [moveKey(T2)]: () => {
      cards = [T1, T3, P1, moved, P2];
      return json(moved);
    },
  });
  renderTeamBoard();
  await screen.findByText("T-2");
  drag("T-2", target());
  expect(await screen.findByText("T-2 moved to In Progress.")).toBeTruthy();
  const [call] = callsTo(fetchMock, moveKey(T2));
  expect(bodyOf(call)).toEqual({
    status: "in_progress",
    expected_workflow_revision: 1,
    expected_scope_revision: 1,
    drop: { board: "team", ...position },
  });
});

// KX-10 keyboard: the reorder controls of a team board card send `board: team`. Move to top uses
// the whole column (AC-08 note 13), so the request names the edge, not a neighbour.
test.each([
  ["Move T-3 up", T3, { after_id: T2.id, before_id: T1.id }, "T-3 moved up."],
  ["Move T-1 down", T1, { before_id: T2.id, after_id: T3.id }, "T-1 moved down."],
  ["Move T-3 to top", T3, { to: "top" }, "T-3 moved to the top."],
  ["Move T-1 to bottom", T1, { to: "bottom" }, "T-1 moved to the bottom."],
])("KX-10: %s by keyboard reorders on the team board", async (name, moved, placement, notice) => {
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [reorderKey(moved)]: () => json(moved),
    [TODO_RELOAD]: () => json(column(CARDS)),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  pressEnter(screen.getByRole("button", { name }));
  expect((await screen.findByRole("status")).textContent).toBe(notice);
  expect(bodyOf(callsTo(fetchMock, reorderKey(moved))[0])).toEqual({ board: "team", column: "todo", ...placement });
});

// AT-139 (team board), KX-11: with an active sort the reorder controls are off. A drag to another
// column sends no drop position, so the card goes to the bottom on both boards. A drop in the same
// column sends nothing.
test("AT-139: a sorted team board has no reorder controls and drops send no position", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?sort=title&dir=asc`);
  const moved = { ...T1, status: "in_progress" as const, workflow_revision: 2 };
  let cards = CARDS;
  const fetchMock = stubApi({
    [SORTED]: () => json(teamBoard(cards)),
    [moveKey(T1)]: () => {
      cards = [T2, T3, P1, P2, moved];
      return json(moved);
    },
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  expect(screen.queryByRole("group", { name: /^Reorder / })).toBeNull();
  drag("T-1", cardItem("T-2"));
  expect(posts(fetchMock)).toHaveLength(0);
  drag("T-1", cardItem("T-11"));
  expect(await screen.findByText("T-1 moved to In Progress.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({
    status: "in_progress",
    expected_workflow_revision: 1,
    expected_scope_revision: 1,
  });
  expect(callsTo(fetchMock, SORTED)).toHaveLength(2);
});

// AT-139 bullet 4 (team board): clearing the sort reads the manual order again, and the reorder
// controls come back.
test("AT-139: clearing the sort on the team board shows the manual order with the controls", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?sort=title&dir=asc`);
  const fetchMock = stubApi({
    [SORTED]: () => json(teamBoard(CARDS)),
    [BOARD]: () => json(teamBoard([T2, T3, T1, P1, P2])),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.change(screen.getByLabelText("Sort by"), { target: { value: "manual" } });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(1));
  await waitFor(() => expect(todoIds()).toEqual(["T-2", "T-3", "T-1"]));
  expect(screen.getByRole("group", { name: "Reorder T-1" })).toBeTruthy();
});

// AT-92 (team board, C part): a Portfolio viewer gets no drag and no reorder controls on a team
// board answer. The API denies the direct requests (test_team_board_order_api.py).
test("AT-92: a Portfolio viewer gets no drag and no reorder controls on a team board", async () => {
  stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard(VIEWER);
  await screen.findByText("T-1");
  for (const item of screen.getAllByRole("listitem")) {
    expect(item.getAttribute("draggable")).toBeNull();
  }
  expect(screen.queryByRole("group", { name: /^Reorder / })).toBeNull();
});

// AT-92 (team board, P part): a reorder that names a hidden neighbour gets the answer of a missing
// card (409 `reorder_conflict`). A denied reorder (403) and a missing task (404) give their
// reasons. Each reloads the column, and nothing names a hidden card.
test.each([
  [409, { type: "reorder_conflict", status: 409, current: T3 }, "This card moved. The column is reloaded."],
  [403, { type: "forbidden" }, "You cannot reorder this task. The column is reloaded."],
  [404, { type: "not_found" }, "This task is no longer available. The column is reloaded."],
])("AT-92: a team board reorder answered with %i shows its reason and reloads", async (status, body, message) => {
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [reorderKey(T3)]: () => json(body, status),
    [TODO_RELOAD]: () => json(column(CARDS)),
  });
  renderTeamBoard();
  await screen.findByText("T-3");
  fireEvent.click(screen.getByRole("button", { name: "Move T-3 to top" }));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  expect(callsTo(fetchMock, TODO_RELOAD)).toHaveLength(1);
  expect(todoIds()).toEqual(["T-1", "T-2", "T-3"]);
});

// Adversarial: a drop of foreign data (a file or text from elsewhere) sends nothing.
test("a drop of foreign data on the team board sends nothing", async () => {
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard();
  await screen.findByText("T-1");
  drag("T-1", cardItem("T-11"), ["Files"]);
  expect(posts(fetchMock)).toHaveLength(0);
});

// Adversarial: a card that changed during the drag (a focus reload) sends no stale revisions.
test("a team board card that changed during the drag sends nothing and says why", async () => {
  let cards = CARDS;
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(cards)) });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  cards = [{ ...T1, workflow_revision: 2 }, T2, T3, P1, P2];
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(screen.getByRole("button", { name: "Refresh" })).toHaveProperty("disabled", false));
  const target = cardItem("T-11");
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
  expect(await screen.findByText(STALE_DRAG)).toBeTruthy();
  expect(posts(fetchMock)).toHaveLength(0);
});

// Adversarial: a drop in an empty column of the team board sends no position. The card goes to
// the bottom on both boards (KX-04).
test("a drop in an empty team board column sends the move with no position", async () => {
  const moved = { ...T1, status: "blocked" as const, workflow_revision: 2 };
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(CARDS)), [moveKey(T1)]: () => json(moved) });
  renderTeamBoard();
  await screen.findByText("T-1");
  drag("T-1", screen.getByRole("region", { name: /^Blocked/ }));
  await waitFor(() => expect(callsTo(fetchMock, moveKey(T1))).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({
    status: "blocked",
    expected_workflow_revision: 1,
    expected_scope_revision: 1,
  });
});
