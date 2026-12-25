// Packet 044 AC10 to AC13: a drag to another column with a drop position on the project board
// (KX-04, DEC-27), the sorted drop (KX-11, AT-139), the one-request queue and the restore after a
// refused move (KX-08).
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import { CARD_DRAG_TYPE, STALE_DRAG } from "./boardDrag";
import { MOVE_SAVED, REORDER_HIDDEN, SAVED_HIDDEN } from "./useBoard";
import type { TaskCard } from "./boardApi";
import { PROJECT_ACTIVE, fieldList, fieldOf } from "./fieldTestSupport";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  READ_TOKEN,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  settle,
  stubApi,
  taskFormRoutes,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const SORTED = `${BOARD}&sort=title&dir=asc`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
// Round 4: the task read before the saved link of a card that the board does not show
const TASK_READ = `GET /api/v1/tasks/${card(1, "todo").id}`;
const [T1, T2] = [card(1, "todo"), card(2, "todo")];
const [P1, P2, P3] = [
  card(11, "in_progress"),
  card(12, "in_progress"),
  card(13, "in_progress"),
];
const MOVED = { ...T1, status: "in_progress" as const, workflow_revision: 2 };

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderBoard(me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn<() => void>();
  render(
    <Board
      projectId={PROJECT_ID}
      me={me}
      navigate={vi.fn()}
      onSignedOut={onSignedOut}
    />,
  );
  return { onSignedOut };
}

function answers<T>(...bodies: T[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

// Round 3: answers with their own status, in order. The last one repeats.
function sequence(...responses: (() => Response)[]) {
  let index = 0;
  return () => responses[Math.min(index++, responses.length - 1)]();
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
const dataTransfer = () => ({
  setData: vi.fn(),
  effectAllowed: "",
  types: [CARD_DRAG_TYPE],
});

// A drag from the card `source` to `target`: a card, or a column region outside its cards.
function drag(source: string, target: HTMLElement) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
}

function posts(fetchMock: ReturnType<typeof stubApi>) {
  return fetchMock.mock.calls.filter(([, init]) => init?.method === "POST");
}

const MOVE_BODY = {
  status: "in_progress",
  expected_workflow_revision: 1,
  expected_scope_revision: 1,
};

// AC10 (KX-04, DEC-27, AT-95 bullet 3): a drop on a card of another column sends one move with
// the neighbours that the column showed. The card goes directly above the card that took the
// drop. A drop on the column outside its cards goes below the last loaded card. The board then
// reloads without the marker and shows the server order.
test.each([
  ["T-1 onto T-11", () => cardItem("T-11"), { after_id: P1.id }],
  [
    "T-1 onto T-12",
    () => cardItem("T-12"),
    { before_id: P1.id, after_id: P2.id },
  ],
  ["T-1 onto the column", () => region(/^In Progress/), { before_id: P3.id }],
])(
  "a drop of %s sends the move with its drop position",
  async (_name, target, position) => {
    const fetchMock = stubApi({
      [BOARD]: answers(board([T1, P1, P2, P3]), board([P1, MOVED, P2, P3])),
      [moveKey(T1)]: () => json(MOVED),
    });
    renderBoard();
    await screen.findByText("T-1");
    drag("T-1", target());
    expect((await screen.findByRole("status")).textContent).toBe(
      "T-1 moved to In Progress.",
    );
    const [call] = callsTo(fetchMock, moveKey(T1));
    expect(bodyOf(call)).toEqual({
      ...MOVE_BODY,
      drop: { board: "project", ...position },
    });
    expect(headersOf(call)).toEqual({
      "X-PM-Interaction": "user",
      "X-PM-CSRF-Token": "csrf-abc",
      "Content-Type": "application/json",
    });
    await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
    expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
    await waitFor(() =>
      expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1", "T-12", "T-13"]),
    );
    expect(titlesIn(/^To Do/)).toEqual([]);
  },
);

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
  expect((await screen.findByRole("status")).textContent).toBe(
    "T-1 moved to Blocked.",
  );
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({
    ...MOVE_BODY,
    status: "blocked",
  });
});

// AC11 (KX-04, KX-11, AT-139 bullet 2): while a sort is active, a drop in another column sends no
// drop position, so the server puts the card at the bottom on both boards. A drop in the same
// column sends nothing, because drag to reorder is off.
test("a sorted drop in another column sends no drop position", async () => {
  window.history.replaceState(
    null,
    "",
    `/projects/${PROJECT_ID}?sort=title&dir=asc`,
  );
  const fetchMock = stubApi({
    [SORTED]: answers(board([T1, T2, P1, P2]), board([T2, P1, P2, MOVED])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(
    screen.getByText("Sorted by Title — drag to reorder is off."),
  ).toBeTruthy();
  drag("T-2", cardItem("T-1"));
  expect(posts(fetchMock)).toHaveLength(0);
  drag("T-1", cardItem("T-12"));
  expect((await screen.findByRole("status")).textContent).toBe(
    "T-1 moved to In Progress.",
  );
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual(MOVE_BODY);
  await waitFor(() => expect(callsTo(fetchMock, SORTED)).toHaveLength(2));
});

// Packet 123 (KX-11, R-024): a custom field sort turns drag-to-reorder in a column off. A drop on
// a card of the same column sends nothing, and no card has the reorder controls. A drop in another
// column still sends the move with no drop position, as the control.
test("AT-97.36: a custom field sort turns drag-to-reorder in a column off", async () => {
  const points = fieldOf({ key: "f_aaaa05", label: "Points", type: "number" });
  const sorted = `${BOARD}&sort=cf.f_aaaa05&dir=asc`;
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_aaaa05&dir=asc`);
  const fetchMock = stubApi({
    [PROJECT_ACTIVE]: fieldList([points]),
    [sorted]: answers(board([T1, T2, P1, P2]), board([T2, P1, P2, MOVED])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(
    await screen.findByText("Sorted by Points — drag to reorder is off. Cards with no value come last."),
  ).toBeTruthy();
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(true);
  expect(screen.queryAllByRole("group", { name: /^Reorder T-/ })).toHaveLength(0);
  drag("T-2", cardItem("T-1"));
  drag("T-12", cardItem("T-11"));
  drag("T-1", region(/^To Do/));
  await settle();
  expect(posts(fetchMock)).toHaveLength(0);
  expect(titlesIn(/^To Do/)).toEqual(["T-1", "T-2"]);
  drag("T-1", cardItem("T-12"));
  expect(await screen.findByText("T-1 moved to In Progress.")).toBeTruthy();
  expect(posts(fetchMock)).toHaveLength(1);
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual(MOVE_BODY);
  await waitFor(() => expect(callsTo(fetchMock, sorted)).toHaveLength(2));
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
  // Packet 105: inactive (aria-disabled), not disabled, so a focused button keeps the focus
  expect(moveTo.getByRole("button", { name: "Done" }).getAttribute("aria-disabled")).toBe("true");
  expect(
    (screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  expect(posts(fetchMock)).toHaveLength(1);
  await act(async () => {
    pending.resolve(json(MOVED));
  });
  await waitFor(() =>
    expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]),
  );
  await waitFor(() =>
    expect(cardItem("T-2").getAttribute("draggable")).toBe("true"),
  );
  expect(posts(fetchMock)).toHaveLength(1);
});

// AC13 (KX-08): a refused drop announces the reason and restores the server state with a board
// reload, as Move to does. An unknown conflict type gets the general conflict reason.
test.each([
  [
    409,
    "reorder_conflict",
    "The cards of that column changed. The board is reloaded.",
  ],
  [409, "revision_conflict", "This task changed. The board is reloaded."],
  [409, "constructor", "This task changed. The board is reloaded."],
  [403, "forbidden", "You cannot move this task. The board is reloaded."],
  [
    404,
    "not_found",
    "This task is no longer available. The board is reloaded.",
  ],
  [422, "invalid_reference", "The move failed. The board is reloaded."],
])(
  "a drop answered with %i %s restores the board",
  async (status, type, message) => {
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
  },
);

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

// Round 3 (Codex finding 1, RT-02): a focus reload during a drag waits. The card stays where it
// is, and the drop sends the move with the revisions of the drag start. Two focus events give one
// deferred load. It runs once after the drag ends, after the move and its own reload.
test("a focus reload during a drag waits until the drag ends", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, P1]), board([P1, MOVED]), board([P1, MOVED])),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
    window.dispatchEvent(new Event("focus"));
  });
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
  expect(cardItem("T-1").getAttribute("draggable")).toBe("true");
  fireEvent.dragOver(region(/^In Progress/), { dataTransfer: dataTransfer() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  expect(bodyOf(callsTo(fetchMock, moveKey(T1))[0])).toEqual({
    ...MOVE_BODY,
    drop: { board: "project", before_id: P1.id },
  });
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3); // the move reload and one deferred load
});

// Round 3 (finding 1): a drag that ends without a drop runs the deferred load once
test("a deferred focus reload runs once after the drag ends", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, P1]), board([P1, { ...T1, title: "New" }])),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
  fireEvent.dragEnd(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  expect(posts(fetchMock)).toHaveLength(0);
});

// Round 3 (finding 1, AC-29): a board read that denies access during a drag applies at once. The
// cards and the drag go, and a later focus reload runs at once (no drag holds it any more).
test("a denial during a drag clears the board and the drag", async () => {
  const fetchMock = stubApi({
    [BOARD]: sequence(
      () => json(board([T1, P1])),
      () => json({ type: "forbidden", status: 403 }, 403),
    ),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "You do not have access to this board.",
  );
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText("T-11")).toBeNull();
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  expect(posts(fetchMock)).toHaveLength(0);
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

// Finding 2 (CON-01, KX-08), second guard: a read during the drag that is not deferred (here
// Refresh) keeps the card visible with a newer workflow revision. The drop sends no request, so
// a stale drag never sends the new revisions. The board says why.
test("a drop after a reload with a newer revision sends nothing", async () => {
  const newer = { ...T1, workflow_revision: 3 };
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, P1]), board([newer, P1])),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() =>
    expect(cardItem("T-11").hasAttribute("draggable")).toBe(true),
  );
  fireEvent.dragOver(cardItem("T-11"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-11"), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe(STALE_DRAG);
});

// Finding 2 adversarial: a newer scope revision cancels the drag too, also for a drop in the same
// column (a reorder)
test("a drop after a scope change sends nothing", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(
      board([T1, T2]),
      board([{ ...T1, scope_revision: 2 }, T2]),
    ),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() =>
    expect(cardItem("T-2").hasAttribute("draggable")).toBe(true),
  );
  fireEvent.dragOver(cardItem("T-2"), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem("T-2"), { dataTransfer: dataTransfer() });
  expect(posts(fetchMock)).toHaveLength(0);
  expect(screen.getByRole("status").textContent).toBe(STALE_DRAG);
});

const external = () => ({
  setData: vi.fn(),
  effectAllowed: "",
  types: ["Files"],
});

// Finding 3 (AC12), round 3 (finding 7): a drag cancelled during a pending reload ends at once,
// while the board is busy. Then a drop that carries the card data type, with no new drag start,
// sends nothing. So the cleanup itself works, not only the data type check. A file dropped from
// outside sends nothing too.
test("a drag cancelled during a reload leaves no drag behind", async () => {
  const reload = deferred();
  let calls = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (calls++ === 0 ? json(board([T1, P1])) : reload.promise),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  expect(cardItem("T-1").className).toBe("card dragging");
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false); // busy
  fireEvent.dragEnd(cardItem("T-1"), { dataTransfer: dataTransfer() });
  expect(cardItem("T-1").className).toBe("card"); // cleared while busy
  await act(async () => {
    reload.resolve(json(board([T1, P1])));
  });
  await waitFor(() =>
    expect(cardItem("T-1").getAttribute("draggable")).toBe("true"),
  );
  fireEvent.dragOver(region(/^In Progress/), { dataTransfer: dataTransfer() });
  fireEvent.drop(region(/^In Progress/), { dataTransfer: dataTransfer() });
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
    [TASK_READ]: () => json({ id: T1.id }),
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
  stubApi({
    [TASK_READ]: () => json({ id: T1.id }),
    [BOARD]: answers(paged, after, after),
    [moveKey(T1)]: () => json(done),
  });
  renderBoard();
  await screen.findByText("T-1");
  const moveTo = within(screen.getByRole("group", { name: "Move T-1 to" }));
  fireEvent.click(moveTo.getByRole("button", { name: "Done" }));
  await screen.findByRole("link", { name: "Open T-1" });
  expect(screen.getByRole("status").textContent).toBe(
    "T-1 moved to Done. The board does not show it now.",
  );
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() =>
    expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull(),
  );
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
  expect((await screen.findByRole("status")).textContent).toBe(
    "T-1 moved to In Progress.",
  );
  await waitFor(() =>
    expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]),
  );
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});

// ---- Review round 3 (Codex round 2) ----

const PEOPLE = `GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`;
const TEAMS = "GET /api/v1/teams?limit=200";

// Finding 2 (AC17, AC-29): the saved link shows after a hidden-card move. Then access goes on the
// next reload. The denial page shows neither the task ID nor the link.
test("a denial after a hidden-card move clears the saved notice and link", async () => {
  const paged = board([T1, P1], { in_progress: 80 }, { in_progress: "c1" });
  const after = board([P1], { in_progress: 81 }, { in_progress: "c1" });
  stubApi({
    [TASK_READ]: () => json({ id: T1.id }),
    [BOARD]: sequence(
      () => json(paged),
      () => json(after),
      () => json({ type: "not_found", status: 404 }, 404),
    ),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await screen.findByRole("link", { name: "Open T-1" });
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This project was not found.",
  );
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
  expect(screen.queryByText(/T-1/)).toBeNull();
});

// Finding 2: a denial from a background reload (the deferred focus load) clears them too
test("a background denial clears the saved notice and link", async () => {
  const paged = board([T1, P1], { in_progress: 80 }, { in_progress: "c1" });
  const after = board([P1], { in_progress: 81 }, { in_progress: "c1" });
  stubApi({
    [TASK_READ]: () => json({ id: T1.id }),
    [BOARD]: sequence(
      () => json(paged),
      () => json(after),
      () => json({ type: "forbidden", status: 403 }, 403),
    ),
    [moveKey(T1)]: () => json(MOVED),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await screen.findByRole("link", { name: "Open T-1" });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  expect((await screen.findByRole("alert")).textContent).toBe(
    "You do not have access to this board.",
  );
  expect(screen.queryByText(/T-1/)).toBeNull();
});

// Finding 3 (AC17, KX-08): a filter change while the follow-up read of a move is in flight drops
// that read. The move stays pending. The read of the new filter does not show the card, so the
// saved message and the link show against that view.
test("a filter change during the follow-up read keeps the saved message", async () => {
  const followUp = deferred();
  const filtered = `${BOARD}&q=docs`;
  let calls = 0;
  const fetchMock = stubApi({
    [TASK_READ]: () => json({ id: T1.id }),
    [BOARD]: () => (calls++ === 0 ? json(board([T1, P1])) : followUp.promise),
    [moveKey(T1)]: () => json(MOVED),
    [filtered]: () => json(board([P1])),
    [PEOPLE]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: () => json({ items: [] }),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2)); // the follow-up read
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  fireEvent.change(screen.getByLabelText("Title or ID"), {
    target: { value: "docs" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await act(async () => {
    followUp.resolve(json(board([P1, MOVED])));
  });
  await waitFor(() => expect(callsTo(fetchMock, filtered)).toHaveLength(1));
  await screen.findByRole("link", { name: "Open T-1" });
  expect(screen.getByRole("status").textContent).toBe(
    "T-1 moved to In Progress. The board does not show it now.",
  );
});

// Finding 3: when the new filter shows the card, no saved link appears
test("a filter change that still shows the moved card gives no link", async () => {
  const followUp = deferred();
  const filtered = `${BOARD}&q=task`;
  let calls = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (calls++ === 0 ? json(board([T1, P1])) : followUp.promise),
    [moveKey(T1)]: () => json(MOVED),
    [filtered]: () => json(board([P1, MOVED])),
    [PEOPLE]: () => json({ items: [], total: 0, next_cursor: null }),
    [TEAMS]: () => json({ items: [] }),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  fireEvent.change(screen.getByLabelText("Title or ID"), {
    target: { value: "task" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await act(async () => {
    followUp.resolve(json(board([P1])));
  });
  await waitFor(() =>
    expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]),
  );
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});

// Generalising check (round 3): a task create that finishes during a drag refreshes the board in
// the background. That refresh waits for the drag end too, so no card moves under the drag.
test("the refresh after a create waits for the drag end", async () => {
  const fetchMock = stubApi({
    ...taskFormRoutes(), // packet 045: the form reads the project and the eligible people
    [BOARD]: answers(board([T1, P1]), board([T1, P1, card(3, "todo")])),
    [TEAMS]: () =>
      json({
        items: [{ ...PLATFORM, retired: false, description: null }],
        total: 1,
        next_cursor: null,
      }),
    "POST /api/v1/tasks": () =>
      json({ display_id: "T-3", status: "todo" }, 201),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  fireEvent.change(await screen.findByLabelText("Title"), {
    target: { value: "New" },
  });
  await waitFor(() =>
    expect(
      (screen.getByLabelText("Responsible team") as HTMLSelectElement).value,
    ).toBe(PLATFORM.id),
  );
  fireEvent.dragStart(cardItem("T-1"), { dataTransfer: dataTransfer() });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  expect((await screen.findByRole("status")).textContent).toBe(
    "Task T-3 created.",
  );
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
  fireEvent.dragEnd(cardItem("T-1"), { dataTransfer: dataTransfer() });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("T-3");
});

// ---- Review round 4 (Codex round 3) ----

const PAGED = board([T1, P1], { in_progress: 80 }, { in_progress: "c1" });
const HIDES = board([P1], { in_progress: 81 }, { in_progress: "c1" });

// Finding 1 (KX-08 "permitted task link"): the link shows only after the task read answers 200.
// The read runs after the board reload, in the same queue, as a refetch without the marker.
test("the saved link follows a task read that answers 200", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(PAGED, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: () => json({ id: T1.id }),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await screen.findByRole("link", { name: "Open T-1" });
  // Packet 099 round 2: the owner read of the "Project fields" control is outside the board queue.
  const keys = fetchMock.mock.calls
    .map(([url, init]) => `${init?.method ?? "GET"} ${String(url)}`)
    .filter((key) => key !== `GET /api/v1/projects/${PROJECT_ID}`)
    .filter((key) => !key.startsWith("GET /api/v1/fields?")); // packet 109: outside the queue too
  expect(keys.map((key) => key.split("?")[0])).toEqual([
    `GET /api/v1/projects/${PROJECT_ID}/board`,
    `POST /api/v1/tasks/${T1.id}/move`,
    `GET /api/v1/projects/${PROJECT_ID}/board`,
    TASK_READ,
  ]);
  expect(headersOf(callsTo(fetchMock, TASK_READ)[0])).toEqual(READ_TOKEN);
});

// Finding 1: a task that the user cannot read any more (403 or 404, for example after a move to a
// restricted project) gives the saved notice without the task ID and without the link
test.each([
  [404, "not_found"],
  [403, "forbidden"],
])(
  "a task read answered with %i gives the notice without the ID",
  async (status, type) => {
    stubApi({
      [BOARD]: answers(PAGED, HIDES),
      [moveKey(T1)]: () => json(MOVED),
      [TASK_READ]: () => json({ type, status }, status),
    });
    renderBoard();
    await screen.findByText("T-1");
    drag("T-1", region(/^In Progress/));
    await waitFor(() =>
      expect(screen.getByRole("status").textContent).toBe(SAVED_HIDDEN),
    );
    expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
    expect(screen.queryByText(/T-1\b/)).toBeNull();
  },
);

// Finding 1: a 401 on the task read follows the normal sign-in path
test("a task read answered with 401 ends the session", async () => {
  stubApi({
    [BOARD]: answers(PAGED, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: () => json({ type: "unauthenticated", status: 401 }, 401),
  });
  const { onSignedOut } = renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(onSignedOut).toHaveBeenCalled());
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});

// Finding 1: the task read goes through the one-request board queue. While it is in flight, a
// focus reload waits, Refresh is disabled and no second request starts.
test("the task read runs in the board queue", async () => {
  const task = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(PAGED, HIDES, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: () => task.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1));
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2); // the focus load waits for the task read
  expect(
    (screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement)
      .disabled,
  ).toBe(true);
  await act(async () => {
    task.resolve(json({ id: T1.id }));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  expect(screen.getByRole("link", { name: "Open T-1" })).toBeTruthy();
});

// Finding 2 (AC19): a sort change while the follow-up read of a move is in flight starts a new
// view. The old answer hides the card, but it does not decide. The sorted view shows the card, so
// no task read and no link follow.
test("a sort change during the follow-up read drops the old answer", async () => {
  const followUp = deferred();
  let calls = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (calls++ === 0 ? json(PAGED) : followUp.promise),
    [moveKey(T1)]: () => json(MOVED),
    [SORTED]: () => json(board([P1, MOVED])),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "title" },
  });
  await act(async () => {
    followUp.resolve(json(HIDES));
  });
  await waitFor(() => expect(callsTo(fetchMock, SORTED)).toHaveLength(1));
  await waitFor(() =>
    expect(titlesIn(/^In Progress/)).toEqual(["T-11", "T-1"]),
  );
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});

// Finding 2 (AC19): a Done scope change follows the same rule. The old answer shows the card,
// but it does not decide. The new view hides the card, so the task read and the link follow from
// the new view.
test("a Done scope change during the follow-up read drops the old answer", async () => {
  const followUp = deferred();
  const allDone = `GET /api/v1/projects/${PROJECT_ID}/board?done=all`;
  let calls = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (calls++ === 0 ? json(PAGED) : followUp.promise),
    [moveKey(T1)]: () => json(MOVED),
    [allDone]: () =>
      json({ ...HIDES, done_window: { ...HIDES.done_window, scope: "all" } }),
    [TASK_READ]: () => json({ id: T1.id }),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  fireEvent.click(screen.getByRole("button", { name: "Show older Done" }));
  await act(async () => {
    followUp.resolve(json(board([P1, MOVED]))); // the old view shows the card
  });
  await waitFor(() => expect(callsTo(fetchMock, allDone)).toHaveLength(1));
  await screen.findByRole("link", { name: "Open T-1" });
  expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1);
});

// Generalising check (round 4): a reorder whose column reload no longer shows the card (for
// example after an access change) keeps no task ID in the notice
test("a reorder whose card leaves the column names no task", async () => {
  const reload = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=50`;
  stubApi({
    [BOARD]: answers(board([T1, T2])),
    [`POST /api/v1/tasks/${T2.id}/reorder`]: () => json(T2),
    [reload]: () =>
      json({
        status: "todo",
        items: [T1],
        total: 1,
        next_cursor: null,
        done_window: null,
      }),
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(screen.getByRole("button", { name: "Move T-2 up" }));
  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toBe(REORDER_HIDDEN),
  );
  expect(screen.queryByText(/T-2\b/)).toBeNull();
});

// ---- Review round 5 (Codex round 4) ----

// Finding 1 (AC20): the notice names no task while the task read is pending. After a 200 it shows
// the ID and the link.
test("the task ID stays hidden until the task read answers 200", async () => {
  const task = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(PAGED, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: () => task.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1));
  expect(screen.getByRole("status").textContent).toBe(MOVE_SAVED);
  expect(screen.queryByText(/T-1\b/)).toBeNull();
  await act(async () => {
    task.resolve(json({ id: T1.id }));
  });
  await screen.findByRole("link", { name: "Open T-1" });
  expect(screen.getByRole("status").textContent).toBe(
    "T-1 moved to In Progress. The board does not show it now.",
  );
});

// Finding 1: after a 403 or 404 the ID never shows, also not while the read was pending
test.each([
  [404, "not_found"],
  [403, "forbidden"],
])(
  "the task ID never shows when the task read answers %i",
  async (status, type) => {
    const task = deferred();
    const fetchMock = stubApi({
      [BOARD]: answers(PAGED, HIDES),
      [moveKey(T1)]: () => json(MOVED),
      [TASK_READ]: () => task.promise,
    });
    renderBoard();
    await screen.findByText("T-1");
    drag("T-1", region(/^In Progress/));
    await waitFor(() => expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1));
    expect(screen.queryByText(/T-1\b/)).toBeNull();
    await act(async () => {
      task.resolve(json({ type, status }, status));
    });
    await waitFor(() =>
      expect(screen.getByRole("status").textContent).toBe(SAVED_HIDDEN),
    );
    expect(screen.queryByText(/T-1\b/)).toBeNull();
  },
);

// A pending answer that rejects when its abort signal fires, as fetch does
function abortable(init: RequestInit | undefined): Promise<Response> {
  return new Promise((_resolve, reject) => {
    init?.signal?.addEventListener("abort", () => {
      reject(new DOMException("Aborted", "AbortError"));
    });
  });
}

// Finding 2 (AC19, AC20): a view change aborts a pending task read and frees the board queue. The
// read of the new view runs next and decides. Here it shows the card, so the ID shows without a
// link.
test("a view change cancels the task read and the queue moves on", async () => {
  let taskSignal: AbortSignal | undefined;
  const fetchMock = stubApi({
    [BOARD]: answers(PAGED, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: (init) => {
      taskSignal = init?.signal ?? undefined;
      return abortable(init);
    },
    [SORTED]: () => json(board([P1, MOVED])),
  });
  renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "title" },
  });
  await waitFor(() => expect(callsTo(fetchMock, SORTED)).toHaveLength(1));
  expect(taskSignal?.aborted).toBe(true);
  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toBe(
      "T-1 moved to In Progress.",
    ),
  );
  expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1);
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});

// Finding 2: a 401 that arrives after a view change still ends the session at once
test("a late 401 on the task read after a view change ends the session", async () => {
  const task = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(PAGED, HIDES),
    [moveKey(T1)]: () => json(MOVED),
    [TASK_READ]: () => task.promise, // ignores the abort signal, so its answer comes late
    [SORTED]: () => json(board([P1, MOVED])),
  });
  const { onSignedOut } = renderBoard();
  await screen.findByText("T-1");
  drag("T-1", region(/^In Progress/));
  await waitFor(() => expect(callsTo(fetchMock, TASK_READ)).toHaveLength(1));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "title" },
  });
  expect(onSignedOut).not.toHaveBeenCalled();
  await act(async () => {
    task.resolve(json({ type: "unauthenticated", status: 401 }, 401));
  });
  await waitFor(() => expect(onSignedOut).toHaveBeenCalled());
  expect(screen.queryByRole("link", { name: "Open T-1" })).toBeNull();
});
