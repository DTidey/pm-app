// Packet 017 AC12 to AC16: drag reorder, the non-drag reorder actions, their failures, Sort by
// in the page address and Load more.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import { CARD_DRAG_TYPE } from "./boardDrag";
import type { ColumnPage, ProjectBoard, TaskCard } from "./boardApi";
import {
  type Handler,
  CONTRIBUTOR,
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
  stubApi,
} from "./testSupport";

const BOARD_PATH = `/api/v1/projects/${PROJECT_ID}/board`;
const BOARD = `GET ${BOARD_PATH}?done=recent`;
const COLUMN = `GET ${BOARD_PATH}/columns/todo?done=recent`;
const RELOAD_TODO = `${COLUMN}&limit=50`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;
const [T1, T2, T3] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
const BLOCKED = card(9, "blocked");

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderBoard(me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn<() => void>();
  render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={onSignedOut} />);
  return { onSignedOut };
}

function page(items: TaskCard[], total = items.length, next: string | null = null): ColumnPage {
  return { status: "todo", items, total, next_cursor: next, done_window: null };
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

function reorderButton(name: string): HTMLButtonElement {
  return screen.getByRole("button", { name }) as HTMLButtonElement;
}

// Packet 029 round 3 (finding 8): a position that the card cannot take keeps the button focusable
// and inactive (aria-disabled). Packet 105: a running request makes it inactive the same way.
function positional(name: string): boolean {
  const button = reorderButton(name);
  return button.getAttribute("aria-disabled") === "true" && !button.disabled;
}

function todoTitles(): string[] {
  const todo = screen.getByRole("region", { name: /^To Do/ });
  return within(todo)
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

// Packet 044 round 2: a card drag of this board carries its own data type
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

async function drag(source: string, target: string) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(cardItem(target), { dataTransfer: dataTransfer() });
  fireEvent.drop(cardItem(target), { dataTransfer: dataTransfer() });
}

// AC12 (KX-10): a drag onto another card of the same column sends the neighbours that the column
// showed, with the CSRF token and the marker. The column then reloads without the marker.
test.each([
  ["T-3", "T-1", { after_id: T1.id }],
  ["T-1", "T-2", { before_id: T2.id, after_id: T3.id }],
  ["T-1", "T-3", { before_id: T3.id }],
])("a drag of %s onto %s sends the right body", async (source, target, placement) => {
  const moved = [T1, T2, T3].find((c) => c.display_id === source) as TaskCard;
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2, T3])),
    [reorderKey(moved)]: () => json(moved),
    [RELOAD_TODO]: answers(page([T3, T1, T2])),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(cardItem("T-1").getAttribute("draggable")).toBe("true");
  await drag(source, target);
  expect((await screen.findByRole("status")).textContent).toBe(`${source} moved to a new place.`);
  const [call] = callsTo(fetchMock, reorderKey(moved));
  expect(bodyOf(call)).toEqual({ board: "project", column: "todo", ...placement });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  await waitFor(() => expect(callsTo(fetchMock, RELOAD_TODO)).toHaveLength(1));
  expect(headersOf(callsTo(fetchMock, RELOAD_TODO)[0])).toEqual(READ_TOKEN);
  await waitFor(() => expect(todoTitles()).toEqual(["T-3", "T-1", "T-2"]));
});

// AC12 adversarial: a drop on the card itself sends nothing. Packet 044: a drop in another column
// is a move with a drop position (BoardDrop.test.tsx).
test("a drop on the same card sends no reorder", async () => {
  const fetchMock = stubApi({ [BOARD]: answers(board([T1, T2, BLOCKED])) });
  renderBoard();
  await screen.findByText("T-9");
  await drag("T-2", "T-2");
  expect(fetchMock.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(0);
  expect(screen.queryByRole("alert")).toBeNull();
});

// AC12, AC13 (AC-02): a viewer gets no draggable card and no reorder controls
test("a Portfolio viewer sees no drag and no reorder controls", async () => {
  stubApi({ [BOARD]: answers(board([T1, T2])) });
  renderBoard(VIEWER);
  await screen.findByText("T-1");
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false);
  expect(screen.queryByRole("group", { name: /^Reorder/ })).toBeNull();
  expect(screen.queryByRole("button", { name: /^Move T-1 / })).toBeNull();
});

// AC13 (KX-10, WCAG 2.5.7): each action is a focusable, labelled button that sends its body. The
// keyboard path: focus the button, then activate it. Browsers fire click for Enter and Space on a
// button. jsdom does not, so the test fires the click on the focused button.
test.each([
  ["Move T-2 up", T2, { after_id: T1.id }, "T-2 moved up."],
  ["Move T-3 up", T3, { before_id: T1.id, after_id: T2.id }, "T-3 moved up."],
  ["Move T-1 down", T1, { before_id: T2.id, after_id: T3.id }, "T-1 moved down."],
  ["Move T-2 down", T2, { before_id: T3.id }, "T-2 moved down."],
  ["Move T-3 to top", T3, { to: "top" }, "T-3 moved to the top."],
  ["Move T-1 to bottom", T1, { to: "bottom" }, "T-1 moved to the bottom."],
])("%s by keyboard sends the right body", async (name, moved, placement, announced) => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2, T3])),
    [reorderKey(moved)]: () => json(moved),
    [RELOAD_TODO]: answers(page([T1, T2, T3])),
  });
  renderBoard();
  await screen.findByText("T-1");
  const button = reorderButton(name);
  expect(button.type).toBe("button");
  expect(button.disabled).toBe(false);
  button.focus();
  expect(document.activeElement).toBe(button);
  fireEvent.keyDown(button, { key: "Enter" });
  fireEvent.click(button);
  expect((await screen.findByRole("status")).textContent).toBe(announced);
  expect(bodyOf(callsTo(fetchMock, reorderKey(moved))[0])).toEqual({
    board: "project",
    column: "todo",
    ...placement,
  });
});

// AC13: the reorder group is labelled, and the buttons that cannot act are disabled. The last
// loaded card of a column with more cards can still go to the bottom of the whole column.
test("the first and last cards disable the actions that cannot act", async () => {
  stubApi({ [BOARD]: answers(board([T1, T2, T3])) });
  renderBoard();
  await screen.findByText("T-1");
  const group = screen.getByRole("group", { name: "Reorder T-1" });
  expect(within(group).getAllByRole("button").map((b) => b.textContent)).toEqual([
    "Up",
    "Down",
    "Top",
    "Bottom",
  ]);
  expect(positional("Move T-1 up")).toBe(true);
  expect(positional("Move T-1 to top")).toBe(true);
  expect(positional("Move T-3 down")).toBe(true);
  expect(positional("Move T-3 to bottom")).toBe(true);
  expect(reorderButton("Move T-2 up").disabled).toBe(false);
  expect(reorderButton("Move T-2 up").getAttribute("aria-disabled")).toBeNull();
});

test("the last loaded card of an incomplete column can move to the bottom", async () => {
  stubApi({ [BOARD]: answers(board([T1, T2], { todo: 5 }, { todo: "c1" })) });
  renderBoard();
  await screen.findByText("T-2");
  expect(positional("Move T-2 down")).toBe(true);
  expect(positional("Move T-2 to bottom")).toBe(false);
});

// AC14 (KX-10, AT-96): a 409 shows the reload notice and reloads the column from the server
test("a 409 shows the reload notice and reloads the column", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2, T3])),
    [reorderKey(T3)]: () => json({ type: "reorder_conflict", status: 409, current: T3 }, 409),
    [RELOAD_TODO]: answers(page([T1, T2])),
  });
  renderBoard();
  await screen.findByText("T-3");
  fireEvent.click(reorderButton("Move T-3 to top"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This card moved. The column is reloaded.",
  );
  await waitFor(() => expect(todoTitles()).toEqual(["T-1", "T-2"]));
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
});

test.each([
  [403, "You cannot reorder this task. The column is reloaded."],
  [404, "This task is no longer available. The column is reloaded."],
  [503, "The reorder failed. The column is reloaded."],
])("a reorder answered with %i shows its reason and reloads the column", async (status, message) => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2])),
    [reorderKey(T2)]: () => json({ status }, status),
    [RELOAD_TODO]: answers(page([T1, T2])),
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  await waitFor(() => expect(callsTo(fetchMock, RELOAD_TODO)).toHaveLength(1));
});

// AC14: one write at a time. Nothing moves before the answer, and every reorder and Move to
// button waits.
test("a pending reorder disables the other reorder and Move to buttons", async () => {
  const pending = deferred();
  stubApi({
    [BOARD]: answers(board([T1, T2, T3])),
    [reorderKey(T3)]: () => pending.promise,
    [RELOAD_TODO]: answers(page([T3, T1, T2])),
  });
  renderBoard();
  await screen.findByText("T-3");
  fireEvent.click(reorderButton("Move T-3 to top"));
  expect(todoTitles()).toEqual(["T-1", "T-2", "T-3"]);
  // Packet 105: the buttons wait as inactive controls (aria-disabled), so the focus stays
  expect(positional("Move T-2 up")).toBe(true);
  const moveTo = within(screen.getByRole("group", { name: "Move T-1 to" }));
  expect(moveTo.getByRole("button", { name: "Done" }).getAttribute("aria-disabled")).toBe("true");
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false);
  await act(async () => {
    pending.resolve(json(T3));
  });
  await waitFor(() => expect(todoTitles()).toEqual(["T-3", "T-1", "T-2"]));
  await waitFor(() => expect(reorderButton("Move T-2 up").getAttribute("aria-disabled")).toBeNull());
});

// AC15 (KX-11): Sort by changes the page address and reloads the board with sort and dir. While
// sorted, drag and the four reorder actions are off and the notice shows. Move to stays.
test("Sort by updates the address, reloads, and turns reordering off", async () => {
  const sorted = `${BOARD}&sort=title&dir=asc`;
  const sortedDesc = `${BOARD}&sort=title&dir=desc`;
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2])),
    [sorted]: answers(board([T1, T2])),
    [sortedDesc]: answers(board([T2, T1])),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.queryByText(/drag to reorder is off/)).toBeNull();
  expect((screen.getByRole("combobox", { name: "Direction" }) as HTMLSelectElement).disabled).toBe(
    true,
  );
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "title" },
  });
  await waitFor(() => expect(callsTo(fetchMock, sorted)).toHaveLength(1));
  expect(headersOf(callsTo(fetchMock, sorted)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(window.location.pathname + window.location.search).toBe(
    `/projects/${PROJECT_ID}?sort=title&dir=asc`,
  );
  expect(screen.getByText("Sorted by Title — drag to reorder is off.")).toBeTruthy();
  expect(screen.queryByRole("group", { name: /^Reorder/ })).toBeNull();
  // Packet 044 (KX-04, KX-11, AT-139): a card can still be dragged to another column
  expect(cardItem("T-1").getAttribute("draggable")).toBe("true");
  expect(screen.getByRole("group", { name: "Move T-1 to" })).toBeTruthy();
  fireEvent.change(screen.getByRole("combobox", { name: "Direction" }), {
    target: { value: "desc" },
  });
  await waitFor(() => expect(callsTo(fetchMock, sortedDesc)).toHaveLength(1));
  expect(window.location.search).toBe("?sort=title&dir=desc");
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "manual" },
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(window.location.search).toBe("");
  expect(screen.queryByText(/drag to reorder is off/)).toBeNull();
  expect(screen.getByRole("group", { name: "Reorder T-1" })).toBeTruthy();
});

// AC15 (KX-11): a page reload keeps the sort, because it is in the address
test("a board address with a sort loads the sorted board", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=updated_at&dir=desc`);
  const key = `${BOARD}&sort=updated_at&dir=desc`;
  const fetchMock = stubApi({ [key]: answers(board([T2, T1])) });
  renderBoard();
  await screen.findByText("T-1");
  expect(callsTo(fetchMock, key)).toHaveLength(1);
  expect((screen.getByRole("combobox", { name: "Sort by" }) as HTMLSelectElement).value).toBe(
    "updated_at",
  );
  expect(screen.getByText("Sorted by Last updated — drag to reorder is off.")).toBeTruthy();
});

// AC15 adversarial: an unknown sort in the address gives manual order, not a server error
test.each(["?sort=evil", "?sort=manual&dir=desc", "?sort=__proto__", "?dir=desc"])(
  "the address %s gives manual order",
  async (search) => {
    window.history.replaceState(null, "", `/projects/${PROJECT_ID}${search}`);
    const fetchMock = stubApi({ [BOARD]: answers(board([T1])) });
    renderBoard();
    await screen.findByText("T-1");
    expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
    expect(screen.queryByText(/drag to reorder is off/)).toBeNull();
  },
);

// AC16 (KX-04): Load more appends the next page and updates "N of M shown". The button goes away
// on the last page.
test("Load more appends pages and updates the count", async () => {
  const [T4, T5] = [card(4, "todo"), card(5, "todo")];
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2], { todo: 5 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: answers(page([T3, T4], 5, "c2")),
    [`${COLUMN}&cursor=c2`]: answers(page([T5], 5, null)),
  });
  renderBoard();
  expect(await screen.findByText("2 of 5 shown")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  expect(await screen.findByText("4 of 5 shown")).toBeTruthy();
  expect(todoTitles()).toEqual(["T-1", "T-2", "T-3", "T-4"]);
  expect(headersOf(callsTo(fetchMock, `${COLUMN}&cursor=c1`)[0])).toEqual({
    "X-PM-Interaction": "user",
    ...READ_TOKEN,
  });
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  await waitFor(() => expect(todoTitles()).toEqual(["T-1", "T-2", "T-3", "T-4", "T-5"]));
  expect(screen.queryByText(/of 5 shown/)).toBeNull();
  expect(screen.queryByRole("button", { name: "Load more in To Do" })).toBeNull();
});

// AC16 (KX-04 paging guarantees): a changed column (409) reloads the loaded range of the column
test("Load more answered with 409 reloads the column with a message", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2], { todo: 4 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: () => json({ type: "column_changed", status: 409 }, 409),
    [RELOAD_TODO]: answers(page([T2, T1, T3], 4, "c9")),
  });
  renderBoard();
  await screen.findByText("2 of 4 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This column changed. The column is reloaded.",
  );
  await waitFor(() => expect(todoTitles()).toEqual(["T-2", "T-1", "T-3"]));
  expect(screen.getByText("3 of 4 shown")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, RELOAD_TODO)[0])).toEqual(READ_TOKEN);
});

test("Load more answered with 400 reloads the column with a message", async () => {
  stubApi({
    [BOARD]: answers(board([T1], { todo: 2 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: () => json({ type: "invalid_cursor", status: 400 }, 400),
    [RELOAD_TODO]: answers(page([T1, T2], 2, null)),
  });
  renderBoard();
  await screen.findByText("1 of 2 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "More cards did not load. The column is reloaded.",
  );
  await waitFor(() => expect(todoTitles()).toEqual(["T-1", "T-2"]));
});

// AC16 (KX-11): Load more under a sort sends the sort, and a new sort drops the loaded pages
test("Load more keeps the sort, and a new board answer drops the loaded pages", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=task_id&dir=desc`);
  const sortedBoard = `${BOARD}&sort=task_id&dir=desc`;
  const more = `GET ${BOARD_PATH}/columns/todo?done=recent&sort=task_id&dir=desc&cursor=c1`;
  stubApi({
    [sortedBoard]: answers(board([T3], { todo: 3 }, { todo: "c1" })),
    [more]: answers(page([T2, T1], 3, null)),
    [BOARD]: answers(board([T1], { todo: 3 }, { todo: "m1" })),
  });
  renderBoard();
  await screen.findByText("1 of 3 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  await waitFor(() => expect(todoTitles()).toEqual(["T-3", "T-2", "T-1"]));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "manual" },
  });
  await waitFor(() => expect(todoTitles()).toEqual(["T-1"]));
  expect(screen.getByText("1 of 3 shown")).toBeTruthy();
});

// AC14 adversarial: the column reload after a reorder keeps the loaded range (up to 200 cards)
test("the reload after a reorder asks for every loaded card", async () => {
  const cards = Array.from({ length: 60 }, (_, i) => card(i + 1, "todo"));
  const reload = `${COLUMN}&limit=60`;
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards.slice(0, 50), { todo: 70 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: answers(page(cards.slice(50), 70, "c2")),
    [reorderKey(cards[59])]: () => json(cards[59]),
    [reload]: answers(page(cards, 70, "c3")),
  });
  renderBoard();
  await screen.findByText("50 of 70 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  await screen.findByText("60 of 70 shown");
  fireEvent.click(reorderButton("Move T-60 to top"));
  await waitFor(() => expect(callsTo(fetchMock, reload)).toHaveLength(1));
});

// Generalising check: the reorder needs no rank, so the board answer and the request bodies
// hold none
test("no request body holds a rank", async () => {
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2]) as ProjectBoard),
    [reorderKey(T2)]: () => json(T2),
    [RELOAD_TODO]: answers(page([T2, T1])),
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  await screen.findByText("T-2 moved up.");
  for (const [, init] of fetchMock.mock.calls) {
    expect(String(init?.body ?? "")).not.toMatch(/rank/);
  }
});

// ---- Review round 1 ----

// Finding 2 (KX-04): a reload of a column with more than 200 loaded cards follows the cursors,
// so every loaded card comes back (the server gives at most 200 cards per request)
test("a reload keeps every loaded card of a column with more than 200 cards", async () => {
  const cards = Array.from({ length: 300 }, (_, i) => card(i + 1, "todo"));
  const pageAt = (start: number, count: number, next: string | null) =>
    answers(page(cards.slice(start, start + count), 300, next));
  const reloaded = [cards[249], ...cards.slice(0, 249), ...cards.slice(250)];
  const fetchMock = stubApi({
    [BOARD]: answers(board(cards.slice(0, 50), { todo: 300 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: pageAt(50, 50, "c2"),
    [`${COLUMN}&cursor=c2`]: pageAt(100, 50, "c3"),
    [`${COLUMN}&cursor=c3`]: pageAt(150, 50, "c4"),
    [`${COLUMN}&cursor=c4`]: pageAt(200, 50, "c5"),
    [reorderKey(cards[249])]: () => json(cards[249]),
    [`${COLUMN}&limit=200`]: answers(page(reloaded.slice(0, 200), 300, "r1")),
    [`${COLUMN}&limit=50&cursor=r1`]: answers(page(reloaded.slice(200, 250), 300, "r2")),
  });
  renderBoard();
  await screen.findByText("50 of 300 shown");
  for (const shown of [100, 150, 200, 250]) {
    fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
    await screen.findByText(`${shown} of 300 shown`);
  }
  fireEvent.click(reorderButton("Move T-250 to top"));
  await screen.findByText("T-250 moved to the top.");
  expect(screen.getByText("250 of 300 shown")).toBeTruthy();
  expect(todoTitles()).toEqual(reloaded.slice(0, 250).map((c) => c.display_id));
  expect(callsTo(fetchMock, `${COLUMN}&limit=50&cursor=r1`)).toHaveLength(1);
  // 300 cards render slowly on a loaded machine, so this test gets more than the 5 s default.
}, 20_000);

// Finding 2: the column changes between two pages of a long reload (409). The reload starts again
// from the first page, once.
test("a column that changes during a long reload is reloaded again", async () => {
  const cards = Array.from({ length: 210 }, (_, i) => card(i + 1, "todo"));
  let firstPages = 0;
  let nextPages = 0;
  stubApi({
    [BOARD]: answers(board(cards.slice(0, 200), { todo: 210 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: answers(page(cards.slice(200), 210, null)),
    [reorderKey(cards[0])]: () => json(cards[0]),
    [`${COLUMN}&limit=200`]: () => {
      firstPages += 1;
      return json(page(cards.slice(0, 200), 210, "r1"));
    },
    [`${COLUMN}&limit=10&cursor=r1`]: () => {
      nextPages += 1;
      return nextPages === 1
        ? json({ type: "column_changed", status: 409 }, 409)
        : json(page(cards.slice(200), 210, null));
    },
  });
  renderBoard();
  await screen.findByText("200 of 210 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  await waitFor(() => expect(screen.queryByText(/of 210 shown/)).toBeNull());
  fireEvent.click(reorderButton("Move T-1 to bottom"));
  await screen.findByText("T-1 moved to the bottom.");
  expect([firstPages, nextPages]).toEqual([2, 2]);
  expect(todoTitles()).toHaveLength(210);
  expect(screen.queryByRole("alert")).toBeNull();
});

// Finding 3: a failed reload after a reorder shows an alert. No message claims a reload that did
// not happen. Packet 029 round 9: a 403 or 404 is a board denial (below).
test.each([[503, "The column did not reload. Reload the page."]])(
  "a reload answered with %i after a reorder shows an alert",
  async (status, message) => {
  stubApi({
    [BOARD]: answers(board([T1, T2])),
    [reorderKey(T2)]: () => json(T2),
    [RELOAD_TODO]: () => json({ status }, status),
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  expect(screen.getByRole("status").textContent).toBe("T-2 moved up.");
  expect(screen.queryByText(/is reloaded/)).toBeNull();
  await waitFor(() => expect(reorderButton("Move T-2 up").disabled).toBe(false));
  },
);

// Packet 029 round 9 (wider check, AC8, AC-29): the column read checks the project access, as the
// board read does. A 403 or 404 of the reload after a reorder, or of a Load more page, applies the
// board denial: the cards go and the denial message shows.
test.each([
  ["reorder", 403, "You do not have access to this board."],
  ["reorder", 404, "This project was not found."],
  ["Load more", 403, "You do not have access to this board."],
  ["Load more", 404, "This project was not found."],
])("a column read answered with %s %i applies the board denial", async (action, status, message) => {
  stubApi({
    [BOARD]: answers(board([T1, T2], { todo: 3 }, { todo: "c1" })),
    [reorderKey(T2)]: () => json(T2),
    [RELOAD_TODO]: () => json({ status }, status),
    [`${COLUMN}&cursor=c1`]: () => json({ status }, status),
  });
  renderBoard();
  await screen.findByText("T-2");
  if (action === "reorder") {
    fireEvent.click(reorderButton("Move T-2 up"));
  } else {
    fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  }
  await screen.findByText(message);
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText("T-2")).toBeNull();
  // The denial message, and no column reload message
  expect(screen.getByRole("alert").textContent).toBe(message);
});

test("a 409 reorder with a failed reload says that the column did not reload", async () => {
  stubApi({
    [BOARD]: answers(board([T1, T2])),
    [reorderKey(T2)]: () => json({ type: "reorder_conflict", status: 409, current: T2 }, 409),
    [RELOAD_TODO]: () => {
      throw new TypeError("Failed to fetch");
    },
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This card moved. The column did not reload. Reload the page.",
  );
});

// Generalising check (pattern b): a Load more failure with a failed reload says so too
test("a Load more failure with a failed reload says that the column did not reload", async () => {
  stubApi({
    [BOARD]: answers(board([T1], { todo: 2 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: () => json({ type: "column_changed", status: 409 }, 409),
    [RELOAD_TODO]: () => json({ status: 500 }, 500),
  });
  renderBoard();
  await screen.findByText("1 of 2 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This column changed. The column did not reload. Reload the page.",
  );
  expect(screen.getByText("1 of 2 shown")).toBeTruthy();
});

// Finding 4 (KX-05): a reload of the Done column shows the Done window of that answer
test("a Done column reload updates the Done window note", async () => {
  const [D5, D6] = [card(5, "done"), card(6, "done")];
  const reloadDone = `GET ${BOARD_PATH}/columns/done?done=recent&limit=50`;
  const fresh = { scope: "recent" as const, cutoff: "2026-11-07T10:00:00Z", recent_total: 3, all_total: 7 };
  stubApi({
    [BOARD]: answers(board([D5, D6])),
    [reorderKey(D6)]: () => json(D6),
    [reloadDone]: answers({ status: "done", items: [D6, D5, card(7, "done")], total: 3,
                           next_cursor: null, done_window: fresh }),  // prettier-ignore
  });
  renderBoard();
  expect(
    await screen.findByText("Entered Done since 2026-11-06 09:30:00.123456 UTC: 2 of 3 Done tasks."),
  ).toBeTruthy();
  fireEvent.click(reorderButton("Move T-6 up"));
  expect(
    await screen.findByText("Entered Done since 2026-11-07 10:00:00 UTC: 3 of 7 Done tasks."),
  ).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Done (3)" })).toBeTruthy();
});

// Generalising check (pattern c): a Load more page of the Done column also keeps its Done window
test("a Done column Load more keeps the Done window of its answer", async () => {
  const [D5, D6] = [card(5, "done"), card(6, "done")];
  const more = `GET ${BOARD_PATH}/columns/done?done=recent&cursor=d1`;
  const fresh = { scope: "recent" as const, cutoff: "2026-11-06T09:30:00.123456Z", recent_total: 4, all_total: 9 };
  stubApi({
    [BOARD]: answers(board([D5], { done: 2 }, { done: "d1" })),
    [more]: answers({ status: "done", items: [D6], total: 4, next_cursor: "d2", done_window: fresh }),
  });
  renderBoard();
  await screen.findByText("T-5");
  fireEvent.click(screen.getByRole("button", { name: "Load more in Done" }));
  expect(
    await screen.findByText("Entered Done since 2026-11-06 09:30:00.123456 UTC: 4 of 9 Done tasks."),
  ).toBeTruthy();
});

// ---- Review round 2 ----

// Finding 3 (KX-11): after Sort by is cleared, the sorted cards stay on screen until the
// manual-order answer arrives. Drag and the reorder actions stay off until then.
test("reordering waits for the manual-order answer after the sort is cleared", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=desc`);
  const manual = deferred();
  stubApi({
    [`${BOARD}&sort=title&dir=desc`]: answers(board([T2, T1])),
    [BOARD]: () => manual.promise,
  });
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "manual" },
  });
  expect(screen.queryByText(/drag to reorder is off/)).toBeNull();
  expect(screen.queryByRole("group", { name: /^Reorder/ })).toBeNull();
  expect(cardItem("T-1").hasAttribute("draggable")).toBe(false);
  await act(async () => {
    manual.resolve(json(board([T1, T2])));
  });
  expect(screen.getByRole("group", { name: "Reorder T-1" })).toBeTruthy();
  expect(cardItem("T-1").getAttribute("draggable")).toBe("true");
});


// ---- Review round 3: one board request at a time ----

// Wraps the handlers so the test sees how many requests are in flight at once. A request is in
// flight until its handler's answer resolves.
function tracked(handlers: Record<string, Handler>) {
  const flight = { now: 0, max: 0, order: [] as string[] };
  const wrapped: Record<string, Handler> = {};
  for (const [key, handler] of Object.entries(handlers)) {
    wrapped[key] = async (init) => {
      flight.now += 1;
      flight.max = Math.max(flight.max, flight.now);
      flight.order.push(key);
      try {
        return await handler(init);
      } finally {
        flight.now -= 1;
      }
    };
  }
  return { flight, handlers: wrapped };
}

function refreshButton(): HTMLButtonElement {
  return screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement;
}

// Finding 1: Refresh is disabled while a reorder runs. The reload after the reorder reads the
// current board answer, and the screen ends with the moved order.
test("Refresh waits for a pending reorder, and the moved order stays", async () => {
  const pendingReorder = deferred();
  const { flight, handlers } = tracked({
    [BOARD]: answers(board([T1, T2]), board([T2, T1])),
    [reorderKey(T2)]: () => pendingReorder.promise,
    [RELOAD_TODO]: answers(page([T2, T1])),
  });
  stubApi(handlers);
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  expect(refreshButton().disabled).toBe(true);
  fireEvent.click(refreshButton());
  await act(async () => {
    pendingReorder.resolve(json(T2));
  });
  await screen.findByText("T-2 moved up.");
  expect(todoTitles()).toEqual(["T-2", "T-1"]);
  await waitFor(() => expect(refreshButton().disabled).toBe(false));
  expect(flight.max).toBe(1);
  expect(flight.order.filter((key) => key === BOARD)).toHaveLength(1);
});

// Finding 2: the reorder actions and drag are disabled while a Refresh runs. After the Refresh
// answer, the reorder runs on the new cards, and the screen ends with the moved order.
test("a reorder waits for a pending Refresh, and the moved order stays", async () => {
  const pendingRefresh = deferred();
  let reads = 0;
  const { flight, handlers } = tracked({
    [BOARD]: () => (++reads === 1 ? json(board([T1, T2])) : pendingRefresh.promise),
    [reorderKey(T2)]: () => json(T2),
    [RELOAD_TODO]: answers(page([T2, T1])),
  });
  stubApi(handlers);
  renderBoard();
  await screen.findByText("T-2");
  fireEvent.click(refreshButton());
  expect(positional("Move T-2 up")).toBe(true); // packet 105: aria-disabled
  expect(cardItem("T-2").hasAttribute("draggable")).toBe(false);
  await act(async () => {
    pendingRefresh.resolve(json(board([T1, T2])));
  });
  await waitFor(() => expect(reorderButton("Move T-2 up").getAttribute("aria-disabled")).toBeNull());
  fireEvent.click(reorderButton("Move T-2 up"));
  await screen.findByText("T-2 moved up.");
  expect(todoTitles()).toEqual(["T-2", "T-1"]);
  expect(flight.max).toBe(1);
});

// Load more is disabled while a reorder or a Refresh runs, and works after it
test.each(["reorder", "refresh"])("Load more waits for a pending %s", async (first) => {
  const pending = deferred();
  let reads = 0;
  const { flight, handlers } = tracked({
    [BOARD]: () =>
      ++reads === 1 || first === "reorder"
        ? json(board([T1, T2], { todo: 3 }, { todo: "c1" }))
        : pending.promise,
    [reorderKey(T2)]: () => pending.promise,
    [RELOAD_TODO]: answers(page([T2, T1], 3, "c9")),
    [`${COLUMN}&cursor=c1`]: answers(page([T3], 3, null)),
    [`${COLUMN}&cursor=c9`]: answers(page([T3], 3, null)),
  });
  stubApi(handlers);
  renderBoard();
  await screen.findByText("2 of 3 shown");
  fireEvent.click(first === "reorder" ? reorderButton("Move T-2 up") : refreshButton());
  const loadMore = () => screen.getByRole("button", { name: "Load more in To Do" }) as HTMLButtonElement;
  expect(loadMore().disabled).toBe(true);
  await act(async () => {
    pending.resolve(first === "reorder" ? json(T2) : json(board([T1, T2], { todo: 3 }, { todo: "c1" })));
  });
  await waitFor(() => expect(loadMore().disabled).toBe(false));
  fireEvent.click(loadMore());
  await waitFor(() => expect(todoTitles()).toHaveLength(3));
  expect(flight.max).toBe(1);
});

// The one rule, for each request type: while one board request is pending, a focus refresh, a
// sort change and a Done scope change wait in the queue. At most one request is in flight.
const STARTS: [string, () => void][] = [
  ["Refresh", () => fireEvent.click(refreshButton())],
  ["Load more", () => fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }))],
  ["Move to", () => fireEvent.click(within(screen.getByRole("group", { name: "Move T-1 to" })).getByRole("button", { name: "Done" }))],
  ["reorder", () => fireEvent.click(reorderButton("Move T-2 up"))],
  ["drag", () => void drag("T-2", "T-1")],
  ["focus", () => act(() => void window.dispatchEvent(new Event("focus")))],
  ["sort change", () => fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), { target: { value: "title" } })],
  ["Done scope change", () => fireEvent.click(screen.getByRole("button", { name: "Show older Done" }))],
];

test.each(STARTS)("%s: at most one board request is in flight", async (_name, start) => {
  const held = deferred();
  let holding = true;
  const hold = (answer: () => Response) => () => {
    if (holding) {
      holding = false;
      return held.promise.then(answer);
    }
    return answer();
  };
  let reads = 0;
  const first = board([T1, T2], { todo: 3 }, { todo: "c1" });
  const { flight, handlers } = tracked({
    [BOARD]: () => (++reads === 1 ? json(first) : hold(() => json(first))()),
    [`${BOARD}&sort=title&dir=asc`]: hold(() => json(first)),
    [`GET ${BOARD_PATH}?done=all`]: hold(() => json(first)),
    [`GET ${BOARD_PATH}?done=all&sort=title&dir=asc`]: () => json(first),
    [`${COLUMN}&cursor=c1`]: hold(() => json(page([T3], 3, null))),
    [`POST /api/v1/tasks/${T1.id}/move`]: hold(() => json({ ...T1, status: "done", workflow_revision: 2 })),
    [reorderKey(T2)]: hold(() => json(T2)),
    [RELOAD_TODO]: () => json(page([T2, T1], 3, "c1")),
  });
  stubApi(handlers);
  renderBoard();
  await screen.findByText("2 of 3 shown");
  start();
  // Every other kind of request starts while the first one is held.
  act(() => void window.dispatchEvent(new Event("focus")));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), { target: { value: "title" } });
  fireEvent.click(screen.getByRole("button", { name: "Show older Done" }));
  expect(flight.now).toBe(1);
  await act(async () => {
    held.resolve(new Response());
  });
  await waitFor(() => expect(refreshButton().disabled).toBe(false));
  expect(flight.max).toBe(1);
  expect(flight.order.length).toBeGreaterThanOrEqual(4);
});

// ---- Review round 5: a closed board sends nothing more ----

function renderClosable() {
  return render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

// Finding 2 (packet 013 rule): a reorder that answers after the board closed sends no column
// reload
test("a reorder that answers after the board closed sends no column reload", async () => {
  const pendingReorder = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1, T2])),
    [reorderKey(T2)]: () => pendingReorder.promise,
    [RELOAD_TODO]: answers(page([T2, T1])),
  });
  const { unmount } = renderClosable();
  await screen.findByText("T-2");
  fireEvent.click(reorderButton("Move T-2 up"));
  unmount();
  await act(async () => {
    pendingReorder.resolve(json(T2));
  });
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(callsTo(fetchMock, RELOAD_TODO)).toHaveLength(0);
});

// Finding 2: a Load more that answers after the board closed sends no column reload and no next
// page
test("a Load more that answers after the board closed sends no reload", async () => {
  const pendingMore = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board([T1], { todo: 2 }, { todo: "c1" })),
    [`${COLUMN}&cursor=c1`]: () => pendingMore.promise,
    [RELOAD_TODO]: answers(page([T1, T2], 2, null)),
  });
  const { unmount } = renderClosable();
  await screen.findByText("1 of 2 shown");
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  unmount();
  await act(async () => {
    pendingMore.resolve(json({ type: "column_changed", status: 409 }, 409));
  });
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(callsTo(fetchMock, RELOAD_TODO)).toHaveLength(0);
  expect(callsTo(fetchMock, `${COLUMN}&cursor=c1`)).toHaveLength(1);
});

// ---- Packet 049 (DEC-47.6): tests for built behaviour ----

function blockedIds(): string[] {
  const blocked = screen.getByRole("region", { name: /^Blocked/ });
  return within(blocked)
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

// Packet 049 AC6 (KX-10, KX-11, AT-139): Move to while sorted sends no position, so the server
// puts the card at the bottom of the column. The sorted board shows it in title order. A cleared
// sort shows the manual order, with the moved card at the bottom of Blocked.
test("Move to while sorted, then a cleared sort shows the card at the bottom", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=asc`);
  const SORTED = `${BOARD}&sort=title&dir=asc`;
  const MOVE = `POST /api/v1/tasks/${T1.id}/move`;
  const B8 = card(8, "blocked");
  const moved: TaskCard = { ...T1, status: "blocked", workflow_revision: 2 };
  // The manual Blocked order is T-9, T-8. The title order is T-8, T-9.
  const fetchMock = stubApi({
    [SORTED]: answers(board([T1, T2, B8, BLOCKED]), board([T2, moved, B8, BLOCKED])),
    [MOVE]: () => json(moved),
    [BOARD]: answers(board([T2, BLOCKED, B8, moved])),
  });
  renderBoard();
  await screen.findByText("T-1");
  expect(blockedIds()).toEqual(["T-8", "T-9"]);
  expect(screen.queryByRole("group", { name: /^Reorder/ })).toBeNull();
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Blocked" }));
  await waitFor(() =>
    expect(screen.getByRole("status").textContent).toBe("T-1 moved to Blocked."),
  );
  expect(bodyOf(callsTo(fetchMock, MOVE)[0])).toEqual({
    status: "blocked",
    expected_workflow_revision: 1,
    expected_scope_revision: 1,
  });
  await waitFor(() => expect(blockedIds()).toEqual(["T-1", "T-8", "T-9"]));
  fireEvent.change(screen.getByRole("combobox", { name: "Sort by" }), {
    target: { value: "manual" },
  });
  await waitFor(() => expect(blockedIds()).toEqual(["T-9", "T-8", "T-1"]));
  expect(window.location.search).toBe("");
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
});

// Packet 078, AT-97.1 (KX-11, DEC-24): the Sort by control lists exactly the standard options,
// in this order, with manual order selected by default. Direction offers ascending and
// descending, and is off for manual order.
test("AT-97.1: Sort by lists manual order (default), task ID, title, time in column and last updated", async () => {
  stubApi({ [BOARD]: answers(board([T1, T2])) });
  renderBoard();
  await screen.findByText("T-1");
  const sortBy = screen.getByRole("combobox", { name: "Sort by" }) as HTMLSelectElement;
  const options = within(sortBy).getAllByRole("option") as HTMLOptionElement[];
  expect(options.map((option) => [option.value, option.textContent])).toEqual([
    ["manual", "Manual order"],
    ["task_id", "Task ID"],
    ["title", "Title"],
    ["state_entered_at", "Time entered the column"],
    ["updated_at", "Last updated"],
  ]);
  expect(sortBy.value).toBe("manual");
  const direction = screen.getByRole("combobox", { name: "Direction" }) as HTMLSelectElement;
  expect(Array.from(direction.options).map((option) => option.value)).toEqual(["asc", "desc"]);
  expect(direction.disabled).toBe(true);
});
