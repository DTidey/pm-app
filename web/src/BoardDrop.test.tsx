// Packet 044 AC10 to AC13: a drag to another column with a drop position on the project board
// (KX-04, DEC-27), the sorted drop (KX-11, AT-139), the one-request queue and the restore after a
// refused move (KX-08).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import { CARD_DRAG_TYPE, STALE_DRAG } from "./boardDrag";
import type { TaskCard } from "./boardApi";
import {
  CONTRIBUTOR,
  PROJECT_ID,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const SORTED = `${BOARD}&sort=title&dir=asc`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
const [T1, T2] = [card(1, "todo"), card(2, "todo")];
const [P1, P2, P3] = [card(11, "in_progress"), card(12, "in_progress"), card(13, "in_progress")];
const MOVED = { ...T1, status: "in_progress" as const, workflow_revision: 2 };

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderBoard(me: Me = CONTRIBUTOR) {
  render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function answers<T>(...bodies: T[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function cardItem(displayId: string): HTMLElement {
  const item = screen.getByText(displayId).closest("li");
  if (item === null) {
    throw new Error(`no card ${displayId}`);
  }
  return item;
}

function region(name: RegExp): HTMLElement {
  return screen.getByRole("region", { name });
}

function titlesIn(name: RegExp): string[] {
  return within(region(name))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

// Packet 044 round 2: a card drag of this board carries its own data type
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

// A drag from the card `source` to `target`: a card, or a column region outside its cards.
function drag(source: string, target: HTMLElement) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
}

function posts(fetchMock: ReturnType<typeof stubApi>) {
  return fetchMock.mock.calls.filter(([, init]) => init?.method === "POST");
}

const MOVE_BODY = { status: "in_progress", expected_workflow_revision: 1, expected_scope_revision: 1 };

// AC10 (KX-04, DEC-27, AT-95 bullet 3): a drop on a card of another column sends one move with
// the neighbours that the column showed. The card goes directly above the card that took the
// drop. A drop on the column outside its cards goes below the last loaded card. The board then
// reloads without the marker and shows the server order.
test.each([
  ["T-1 onto T-11", () => cardItem("T-11"), { after_id: P1.id }],
  ["T-1 onto T-12", () => cardItem("T-12"), { before_id: P1.id, after_id: P2.id }],
  ["T-1 onto the column", () => region(/^In Progress/), { before_id: P3.id }],
])("a drop of %s sends the move with its drop position", async (_name, target, position) => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, P1, P2, P3]), board([P1, MOVED, P2, P3])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", target());
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to In Progress.");
  const [call] = callsTo(fetchMock, moveKey(T1));
  expect(bodyOf(call)).toEqual({ ...MOVE_BODY, drop: { board: "project", ...position } });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual({});
  await waitFor(() => expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1", "T-12", "T-13"]));
  expect(titlesIn(/^To Do/)).toEqual([]);
});

// AC10: a drop in an empty column sends no drop position, so the card goes to the bottom (KX-04)
test("a drop in an empty column sends the move without a drop position", async () => {
  const blocked = { ...T1, status: "blocked" as const, workflow_revision: 2 };
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2]), board([T2, blocked])),
    [moveKey(T1)]: () => json(blocked),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^Blocked/));
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to Blocked.");
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({ ...MOVE_BODY, status: "blocked" });
});

// AC11 (KX-04, KX-11, AT-139 bullet 2): while a sort is active, a drop in another column sends no
// drop position, so the server puts the card at the bottom on both boards. A drop in the same
// column sends nothing, because drag to reorder is off.
test("a sorted drop in another column sends no drop position", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=asc`);
  const fetchMock = stubApi({
    [SORTED]: answers(board([T1, T2, P1, P2]), board([T2, P1, P2, MOVED])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.getByText("Sorted by Title — drag to reorder is off.")).toBeTruthy();
  drag("T-2", cardItem("T-1"));
  expect(posts(fetchMock)).toHaveLength(0);
  drag("T-1", cardItem("T-12"));
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to In Progress.");
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual(MOVE_BODY);
  await waitFor(() => expect(callsTo(fetchMock, SORTED)).toHaveLength(2));
});

// AC12 (one-request queue): while the move runs, nothing moves on screen and no card is
// draggable. A second drop and Move to wait. The board reloads after the answer.
test("a pending drop keeps the board still and blocks other drops", async () => {
  const pending = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2, P1]), board([T2, P1, MOVED])),
    [moveKey(T1)]: () => pending.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", cardItem("T-11"));
  expect(titlesIn(/^To Do/)).toEqual(["T-1", "T-2"]);
  expect(cardItem("T-2").hasAttribute("draggable")).toBe(false);
  drag("T-2", region(/^In Progress/));
  const moveTo = within(screen.getByRole("group", { name: "Move T-2 to" }));
  expect((moveTo.getByRole("button", { name: "Done" }) as HTMLButtonElement).disabled).toBe(true);
  expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(true);
  expect(posts(fetchMock)).toHaveLength(1);
  await act(async () => {
    pending.resolve(json(MOVED));
  });
  await waitFor(() => expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]));
  await waitFor(() => expect(cardItem("T-2").getAttribute("draggable")).toBe("true"));
  expect(posts(fetchMock)).toHaveLength(1);
});

// AC13 (KX-08): a refused drop announces the reason and restores the server state with a board
// reload, as Move to does. An unknown conflict type gets the general conflict reason.
test.each([
  [409, "reorder_conflict", "The cards of that column changed. The board is reloaded."],
  [409, "revision_conflict", "This task changed. The board is reloaded."],
  [409, "constructor", "This task changed. The board is reloaded."],
  [403, "forbidden", "You cannot move this task. The board is reloaded."],
  [404, "not_found", "This task is no longer available. The board is reloaded."],
  [422, "invalid_reference", "The move failed. The board is reloaded."],
])("a drop answered with %i %s restores the board", async (status, type, message) => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, P1, P2]), board([T1, P2])),
    [moveKey(T1)]: () => json({ type, status, current: T1 }, status),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", cardItem("T-12"));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(titlesIn(/^To Do/)).toEqual(["T-1"]);
  expect(titlesIn(/^In Progress/)).toEqual(["T-12"]);
  expect(screen.getByRole("status").textContent).toBe("");
});

// AC12 adversarial: a drop with no drag, and a drop after the drag ended outside the board, send
// nothing
test("a drop without an ongoing drag sends nothing", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, P1])) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragOver(region(/^In Progress/), { dataTransfer: dataTransfer() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: dataTransfer() });
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.dragEnd(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-11"), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.queryByRole("alert")).toBeNull();
});

// AC12 adversarial: a card that a reload removed during the drag is not sent. The drop finds no
// dragged card on the current board.
test("a card that left the board during the drag is not moved", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, P1]), board([P1])) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(screen.queryByText("T-1")).toBeNull());
  fireEvent.dragOver(region(/^In Progress/), { dataTransfer: dataTransfer() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe(STALE_DRAG);
});

// AC12 (AC-02, KX-11): a Portfolio viewer gets no draggable card, and a column drop sends nothing
test("a Portfolio viewer cannot drag to another column", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, P1])) });
  renderBoard(VIEWER);
  await screen.findByText("T-1");
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false);
  drag("T-1", region(/^In Progress/));
  expect(posts(fetchMock)).toHaveLength(0);
});

// ---- Review round 2 (Codex round 1) ----

// Finding 2 (CON-01, KX-08): a focus reload during the drag keeps the card visible with a newer
// workflow revision. The drop sends no request, so a stale drag never sends the new revisions.
// The board says why.
test("a drop after a reload with a newer revision sends nothing", async () => {
  const newer = { ...T1, workflow_revision: 3 };
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, P1]), board([newer, P1])) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(cardItem("T-11").hasAttribute("draggable")).toBe(true));
  fireEvent.dragOver(cardItem("T-11"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-11"), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe(STALE_DRAG);
});

// Finding 2 adversarial: a newer scope revision cancels the drag too, also for a drop in the same
// column (a reorder)
test("a drop after a scope change sends nothing", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2]), board([{ ...T1, scope_revision: 2 }, T2])),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(cardItem("T-2").hasAttribute("draggable")).toBe(true));
  fireEvent.dragOver(cardItem("T-2"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-2"), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
});

const external = () => ({ setData: vi.fn(), effectAllowed: "", types: ["Files"] });

// Finding 3 (AC12): a drag cancelled during a pending reload ends cleanly. A later file or text
// dragged from outside the board and dropped on a column sends nothing.
test("an external drop after a drag cancelled during a reload sends nothing", async () => {
  const reload = deferred();
  let calls = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (calls++ === 0 ? json(board([T1, P1])) : reload.promise),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false); // busy
  fireEvent.dragEnd(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    reload.resolve(json(board([T1, P1])));
  });
  await waitFor(() => expect(cardItem("T-1").getAttribute("draggable")).toBe("true"));
  fireEvent.dragOver(region(/^In Progress/), { dataTransfer: external() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: external() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe("");
});

// Finding 3 adversarial: even with no drag end at all (the source left the page), an external
// drop on a card or a column is not a card drop of this board
test("an external drop during an unfinished drag sends nothing", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, P1])) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-11"), { dataTransfer: external() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: external() });
  expect(posts(fetchMock)).toHaveLength(0);
});

// Finding 4 (KX-08): a drop below the last loaded card of a paged column saves the card at a
// place that the reloaded first page does not show. The board says so and links to the task.
test("a drop outside the loaded page shows the saved message and a task link", async () => {
  const paged = board([T1, P1, P2], { in_progress: 80 }, { in_progress: "c1" });
  const after = board([P1, P2], { in_progress: 81 }, { in_progress: "c1" });
  const fetchMock = stubApi({
    [BOARD]: answers(paged, after),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toBe(
      "T-1 moved to In Progress. The board does not show it now.",
    ),
  );
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({
    ...MOVE_BODY,
    drop: { board: "project", before_id: P2.id },
  });
  const link = screen.getByRole("link", { name: "Open T-1" });
  expect(link.getAttribute("href")).toBe(`/tasks/${T1.id}`);
});

// Finding 4 (KX-08): Move to into a paged column puts the card at the bottom, outside the loaded
// page. The same message and link show. The next action clears them.
test("Move to into a paged column shows the saved message and a task link", async () => {
  const paged = board([T1, card(21, "done")], { done: 70 }, { done: "c1" });
  const after = board([card(21, "done")], { done: 71 }, { done: "c1" });
  const done = { ...T1, status: "done" as const, workflow_revision: 2 };
  stubApi({ [BOARD]: answers(paged, after, after), [moveKey(T1)]: () => json(done) });
  renderBoard();
  await screen.findByText("T-1");
  const moveTo = within(screen.getByRole("group", { name: "Move T-1 to" }));
  fireEvent.click(moveTo.getByRole("button", { name: "Done" }));
  await screen.findByRole("link", { name: "Open T-1" });
  expect(screen.getByRole("status").textContent).toBe(
    "T-1 moved to Done. The board does not show it now.",
  );
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull());
});

// Finding 4: a moved card that the reloaded board shows gets no link
test("a moved card that the board shows gets no task link", async () => {
  stubApi({
    [BOARD]: answers(board([T1, P1]), board([P1, MOVED])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to In Progress.");
  await waitFor(() => expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]));
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});
