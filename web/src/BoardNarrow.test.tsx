// Packet 047 (KX-09): the narrow board. A labelled column selector with counts chooses the one
// column that the board shows. The choice survives a reload and a board load.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import { CARD_DRAG_TYPE, LOST_DRAG } from "./boardDrag";
import type { ProjectBoard, TaskCard } from "./boardApi";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  json,
  pressEnter,
  settle,
  stubApi,
  stubViewport,
  taskFormRoutes,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const MINE = `${BOARD}&assignment=me`;
const TEAMS = "GET /api/v1/teams?limit=200";
const STORED = `pm.board-column.${PROJECT_ID}`;
// Round 2 (AT-108): the stored entry names the account that wrote it.
const choiceOf = (column: string) => JSON.stringify({ account: CONTRIBUTOR.id, column });
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  window.sessionStorage.clear();
});

function renderBoard(me: Me = CONTRIBUTOR) {
  return render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

// Answers the board reads in order. The last answer repeats.
function boards(...answers: ProjectBoard[]) {
  let index = 0;
  return () => json(answers[Math.min(index++, answers.length - 1)]);
}

function selector(): HTMLSelectElement {
  return screen.getByRole("combobox", { name: "Column" });
}

function optionLabels(): string[] {
  return within(selector())
    .getAllByRole("option")
    .map((option) => option.textContent ?? "");
}

function columnHeadings(): string[] {
  return screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent ?? "");
}

const CARDS = [card(1, "todo"), card(2, "in_progress"), card(3, "in_progress"), card(4, "done")];

// AC1, AC2: one column and a labelled selector with each column name and its count.
test("a narrow viewport shows the column selector with counts and only the chosen column", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board(CARDS, { done: 9 })) });
  renderBoard();
  await screen.findByText("T-1");
  expect(optionLabels()).toEqual(["To Do (1)", "In Progress (2)", "Blocked (0)", "Done (9)"]);
  expect(selector().value).toBe("todo");
  expect(columnHeadings()).toEqual(["To Do (1)"]);
  expect(screen.queryByText("T-2")).toBeNull();
  expect(document.querySelector(".board")?.className).toBe("board board-narrow");
});

// AC2: a wide viewport keeps the four columns and has no selector.
test("a wide viewport shows the four columns and no selector", async () => {
  stubViewport(false);
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.queryByRole("combobox", { name: "Column" })).toBeNull();
  expect(columnHeadings()).toEqual(["To Do (1)", "In Progress (2)", "Blocked (0)", "Done (1)"]);
});

// AC3: the choice changes the column and survives a reload of the page.
test("the chosen column shows its cards and survives a reload", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board(CARDS)) });
  const first = renderBoard();
  await screen.findByText("T-1");
  fireEvent.change(selector(), { target: { value: "in_progress" } });
  expect(columnHeadings()).toEqual(["In Progress (2)"]);
  expect(screen.getByText("T-2")).toBeTruthy();
  expect(screen.queryByText("T-1")).toBeNull();
  first.unmount();
  renderBoard();
  await screen.findByText("T-3");
  expect(selector().value).toBe("in_progress");
  expect(columnHeadings()).toEqual(["In Progress (2)"]);
});

// AC3 (DEC-29.5): the storage holds the project ID and the column key only.
test("the stored choice is the column key under the project ID", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.change(selector(), { target: { value: "blocked" } });
  expect(Object.keys(window.sessionStorage)).toEqual([STORED]);
  expect(window.sessionStorage.getItem(STORED)).toBe(choiceOf("blocked"));
  expect(window.history.state).toBeNull();
  expect(window.location.search).toBe("");
});

// AC4: the counts are the totals of the filtered board answer.
test("the counts follow the active filters", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  stubViewport(true);
  stubApi({ [MINE]: boards(board([card(2, "in_progress")], { in_progress: 4 })) });
  renderBoard();
  await screen.findByText("No tasks match the filters.");
  expect(optionLabels()).toEqual(["To Do (0)", "In Progress (4)", "Blocked (0)", "Done (0)"]);
});

// AC5: a board load with new totals changes the counts and keeps the chosen column.
test("a later board load changes a count and keeps the choice", async () => {
  stubViewport(true);
  window.sessionStorage.setItem(STORED, choiceOf("blocked"));
  const fetchMock = stubApi({
    [BOARD]: boards(board(CARDS), board([...CARDS, card(5, "blocked")])),
  });
  renderBoard();
  await screen.findByText("No tasks.");
  expect(optionLabels()[2]).toBe("Blocked (0)");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText("T-5");
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  expect(optionLabels()[2]).toBe("Blocked (1)");
  expect(selector().value).toBe("blocked");
  expect(columnHeadings()).toEqual(["Blocked (1)"]);
});

// AC6: Move to on the narrow view moves the card out of the column, announces the move and
// updates the count of the destination.
test("Move to on the narrow view announces the move and updates the counts", async () => {
  stubViewport(true);
  const task = card(1, "todo");
  const moved = { ...task, status: "blocked" as const, workflow_revision: 2 };
  stubApi({
    [BOARD]: boards(board([task]), board([moved])),
    [moveKey(task)]: () => json(moved),
  });
  renderBoard();
  await screen.findByText("T-1");
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Blocked" }));
  await waitFor(() => expect(screen.getByRole("status").textContent).toBe("T-1 moved to Blocked."));
  await waitFor(() => expect(optionLabels()).toContain("Blocked (1)"));
  expect(columnHeadings()).toEqual(["To Do (0)"]);
  expect(screen.getByText("No tasks.")).toBeTruthy();
});

// AC6: a failed move on the narrow view gives an alert.
test("a failed move on the narrow view gives an alert", async () => {
  stubViewport(true);
  const task = card(1, "todo");
  stubApi({
    [BOARD]: boards(board([task])),
    [moveKey(task)]: () => json({ type: "forbidden", status: 403 }, 403),
  });
  renderBoard();
  await screen.findByText("T-1");
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Done" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "You cannot move this task. The board is reloaded.",
  );
});

// AC6, AC8: every control of the narrow view is a native control in the tab order.
test("the narrow view keeps Create, filters, the task link, Move to and reorder by keyboard", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board([card(1, "todo"), card(2, "todo")])) });
  renderBoard();
  await screen.findByText("T-1");
  const controls = [
    selector(),
    screen.getByRole("button", { name: "Create task" }),
    screen.getByRole("button", { name: "Show filters" }),
    screen.getByRole("link", { name: "Task 1" }),
    within(screen.getByRole("group", { name: "Move T-1 to" })).getByRole("button", { name: "Done" }),
    screen.getAllByRole("button", { name: /Move T-1 down/ })[0],
  ];
  for (const control of controls) {
    expect(control.hasAttribute("disabled"), control.outerHTML).toBe(false);
    expect(control.getAttribute("tabindex"), control.outerHTML).toBeNull();
    control.focus();
    expect(document.activeElement).toBe(control);
  }
});

// AC7: the create form takes focus when it opens, and Create task gets it back after Cancel.
test("focus goes into the create form and back to Create task", async () => {
  stubViewport(true);
  stubApi({
    [BOARD]: boards(board([card(1, "todo")])),
    ...taskFormRoutes(),
    [TEAMS]: () => json({ items: [] }),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await waitFor(() => expect(document.activeElement).toBe(screen.getByLabelText("Title")));
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create task" })),
  );
  // The selector does not move.
  expect(selector().value).toBe("todo");
});

// AC7: after a create, focus goes back to Create task, and the reload updates the count.
test("after a create, focus goes back to Create task and the count grows", async () => {
  stubViewport(true);
  stubApi({
    ...taskFormRoutes(),
    [BOARD]: boards(board([card(1, "todo")]), board([card(1, "todo"), card(3, "todo")])),
    [TEAMS]: () => json({ items: [{ ...PLATFORM, retired: false, description: null }] }),
    "POST /api/v1/tasks": () => json({ display_id: "T-3", status: "todo" }, 201),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  fireEvent.change(await screen.findByLabelText("Title"), { target: { value: "New" } });
  await waitFor(() =>
    expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(
      PLATFORM.id,
    ),
  );
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  expect((await screen.findByRole("status")).textContent).toBe("Task T-3 created.");
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create task" })),
  );
  await screen.findByText("T-3");
  expect(optionLabels()[0]).toBe("To Do (2)");
});

// AC9: the four empty states stay distinct on the narrow view.
test.each([
  [403, "You do not have access to this board."],
  [500, "The board could not be loaded. Try Refresh."],
])("a board answered with %i on the narrow view has its message and no selector", async (status, message) => {
  stubViewport(true);
  stubApi({ [BOARD]: () => json({ status }, status) });
  renderBoard(VIEWER);
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  expect(screen.queryByRole("combobox", { name: "Column" })).toBeNull();
});

test("an empty column and a filtered empty column have different text on the narrow view", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board([])) });
  const first = renderBoard();
  expect(await screen.findByText("No tasks.")).toBeTruthy();
  first.unmount();
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  stubApi({ [MINE]: boards(board([])) });
  renderBoard();
  expect(await screen.findByText("No tasks match the filters.")).toBeTruthy();
  expect(screen.queryByText("No tasks.")).toBeNull();
});

test("the narrow view says Loading before the first answer", () => {
  stubViewport(true);
  stubApi({ [BOARD]: () => new Promise<Response>(() => undefined) });
  renderBoard();
  expect(screen.getByText("Loading.")).toBeTruthy();
  expect(screen.queryByRole("combobox", { name: "Column" })).toBeNull();
});

// AC2: a viewport change switches between the views without a reload.
test("a viewport change switches between four columns and the selector", async () => {
  const viewport = stubViewport(false);
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  expect(columnHeadings()).toHaveLength(4);
  viewport.resize(true);
  expect(columnHeadings()).toEqual(["To Do (1)"]);
  viewport.resize(false);
  expect(columnHeadings()).toHaveLength(4);
});

// Adversarial: an unknown stored value gives To Do, and no value of the storage reaches the page.
test("an unknown stored column gives To Do", async () => {
  stubViewport(true);
  window.sessionStorage.setItem(STORED, choiceOf("<b>archived</b>"));
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  expect(selector().value).toBe("todo");
  // Packet 167: the header now links to "Archived tasks", so the check names the stored markup.
  expect(document.body.innerHTML).not.toContain("<b>archived</b>");
  expect(document.body.innerHTML).not.toContain("&lt;b&gt;archived");
});

// Adversarial: the choice of one project does not apply to another project.
test("a stored column of another project does not apply", async () => {
  stubViewport(true);
  window.sessionStorage.setItem("pm.board-column.0190a000-0000-7000-8000-000000000099", choiceOf("done"));
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  expect(selector().value).toBe("todo");
});

// Adversarial: blocked storage does not break the selector. The choice lasts for the page.
test("blocked session storage keeps the choice in page memory", async () => {
  stubViewport(true);
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
    throw new DOMException("blocked", "SecurityError");
  });
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new DOMException("blocked", "SecurityError");
  });
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.change(selector(), { target: { value: "done" } });
  expect(columnHeadings()).toEqual(["Done (1)"]);
  expect(screen.getByText("T-4")).toBeTruthy();
});

// Adversarial: a value that is not a column (a forged option) changes nothing.
test("a value that is not a column changes nothing", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  const forged = document.createElement("option");
  forged.value = "archived";
  selector().append(forged);
  fireEvent.change(selector(), { target: { value: "archived" } });
  expect(columnHeadings()).toEqual(["To Do (1)"]);
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
});

// ---- Review round 2 ----

const COLUMN_TODO = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=50`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;
const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

function startDrag(displayId: string) {
  const item = screen.getByText(displayId).closest("li");
  if (item === null) {
    throw new Error(`no card ${displayId}`);
  }
  fireEvent.dragStart(item, { dataTransfer: dataTransfer() });
}

function focusWindow() {
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
}

// Finding 4 (AC2, AC3): a non-default choice survives narrow, wide and narrow again, and a
// resize reads nothing.
test("a chosen column survives a round trip through the wide view with no board request", async () => {
  const viewport = stubViewport(true);
  const fetchMock = stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.change(selector(), { target: { value: "blocked" } });
  viewport.resize(false);
  expect(columnHeadings()).toHaveLength(4);
  viewport.resize(true);
  expect(selector().value).toBe("blocked");
  expect(columnHeadings()).toEqual(["Blocked (0)"]);
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
});

// Finding 2 (AC2, AC5, RT-02): a viewport change during a drag ends the drag. The source card can
// leave the page, and its dragend then never reaches the board. The deferred load runs once.
test.each([
  ["T-2", "leaves the view"],
  ["T-1", "stays in the view"],
])("a viewport change during a drag of %s (source %s) ends the drag", async (source) => {
  const viewport = stubViewport(false);
  const fetchMock = stubApi({
    [BOARD]: boards(board(CARDS), board([...CARDS, card(5, "blocked")])),
  });
  renderBoard();
  await screen.findByText("T-2");
  startDrag(source);
  focusWindow();
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1); // deferred while the drag runs
  viewport.resize(true);
  expect(screen.getByRole("status").textContent).toBe(LOST_DRAG);
  await waitFor(() => expect(optionLabels()[2]).toBe("Blocked (1)"));
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  // The drag gate is free: the next focus load runs at once.
  focusWindow();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
});

// Finding 2, generalising check: a choice of another column during a drag removes the source.
test("a column choice during a drag ends the drag", async () => {
  stubViewport(true);
  const fetchMock = stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  startDrag("T-1");
  focusWindow();
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
  fireEvent.change(selector(), { target: { value: "done" } });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
});

// Finding 2, generalising check: a user load that removes the dragged card ends the drag.
test("a Refresh that removes the dragged card ends the drag", async () => {
  stubViewport(false);
  const fetchMock = stubApi({ [BOARD]: boards(board(CARDS), board([card(1, "todo")])) });
  renderBoard();
  await screen.findByText("T-2");
  startDrag("T-2");
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(screen.queryByText("T-2")).toBeNull());
  focusWindow();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
});

// Finding 3 (AC7): after a failed refresh, Create task is gone. Cancel gives focus to Refresh.
test("Cancel after a failed refresh gives focus to Refresh", async () => {
  stubViewport(true);
  let reads = 0;
  stubApi({
    [BOARD]: () => (++reads === 1 ? json(board([card(1, "todo")])) : json({ status: 500 }, 500)),
    ...taskFormRoutes(),
    [TEAMS]: () => json({ items: [] }),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  focusWindow();
  await screen.findByText("The board could not be loaded. Try Refresh.");
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Refresh" })),
  );
});

// Finding 3, adversarial: with Create task gone and Refresh disabled by a pending load, focus
// goes to the board heading, never to the page body.
test("Cancel during a pending background load after a failure gives focus to Refresh", async () => {
  stubViewport(true);
  const held = deferred();
  let reads = 0;
  stubApi({
    [BOARD]: () => {
      reads += 1;
      if (reads === 1) {
        return json(board([card(1, "todo")]));
      }
      return reads === 2 ? json({ status: 500 }, 500) : held.promise;
    },
    ...taskFormRoutes(),
    [TEAMS]: () => json({ items: [] }),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  focusWindow();
  await screen.findByText("The board could not be loaded. Try Refresh.");
  focusWindow();
  // Packet 029 round 2 (finding 7): the background load leaves Refresh focusable but inactive, so
  // the focus goes to Refresh, never to the page body.
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Refresh" }).getAttribute("aria-disabled")).toBe("true"),
  );
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Refresh" })));
  held.resolve(json(board([card(1, "todo")])));
  await screen.findByText("T-1");
});

// Finding 5 (AC6, AT-31): Enter on the focused reorder action sends the reorder. Enter on the
// focused task link opens the task page.
test("Enter on a reorder action and on the task link works on the narrow view", async () => {
  stubViewport(true);
  const [first, second] = [card(1, "todo"), card(2, "todo")];
  const navigate = vi.fn();
  const fetchMock = stubApi({
    [BOARD]: boards(board([first, second])),
    [reorderKey(first)]: () => json(first),
    [COLUMN_TODO]: () =>
      json({ status: "todo", items: [second, first], total: 2, next_cursor: null, done_window: null }),
  });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={navigate} onSignedOut={vi.fn()} />);
  await screen.findByText("T-1");
  pressEnter(screen.getByRole("button", { name: "Move T-1 down" }));
  await waitFor(() => expect(callsTo(fetchMock, reorderKey(first))).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, reorderKey(first))[0])).toMatchObject({ column: "todo" });
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved down.");
  pressEnter(screen.getByRole("link", { name: "Task 2" }));
  expect(navigate).toHaveBeenCalledWith(`/tasks/${second.id}`, {
    projectId: PROJECT_ID,
    query: "",
    // Packet 079 (KX-07 usable position): the random key of the board visit.
    position: expect.stringMatching(/^[a-z]{20}$/),
  });
});

// ---- Review round 3 ----

// Item 2 (AC7): after a create, the reload fails and Create task goes away. Focus then goes to
// Refresh, not to the page body.
async function createWithHeldReload(held: ReturnType<typeof deferred>) {
  let reads = 0;
  stubApi({
    ...taskFormRoutes(),
    [BOARD]: () => (++reads === 1 ? json(board([card(1, "todo")])) : held.promise),
    [TEAMS]: () => json({ items: [{ ...PLATFORM, retired: false, description: null }] }),
    "POST /api/v1/tasks": () => json({ display_id: "T-3", status: "todo" }, 201),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  fireEvent.change(await screen.findByLabelText("Title"), { target: { value: "New" } });
  await waitFor(() =>
    expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(
      PLATFORM.id,
    ),
  );
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create task" })),
  );
}

test("a failed reload after a create moves focus from Create task to Refresh", async () => {
  stubViewport(true);
  const held = deferred();
  await createWithHeldReload(held);
  await act(async () => {
    held.resolve(json({ status: 500 }, 500));
    await held.promise;
  });
  await screen.findByText("The board could not be loaded. Try Refresh.");
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Refresh" })),
  );
});

test("a failed reload after a create keeps focus that the user moved", async () => {
  stubViewport(true);
  const held = deferred();
  await createWithHeldReload(held);
  const toggle = screen.getByRole("button", { name: "Show filters" });
  toggle.focus();
  await act(async () => {
    held.resolve(json({ status: 500 }, 500));
    await held.promise;
  });
  await screen.findByText("The board could not be loaded. Try Refresh.");
  await settle();
  expect(document.activeElement).toBe(toggle);
});

// Item 3 (AC10): a failed Refresh during a drag removes the columns. The board shows the
// lost-drag notice and keeps the failure alert. The deferred load runs exactly once.
test("a failed Refresh during a drag shows the lost-drag notice and keeps the alert", async () => {
  stubViewport(false);
  const held = deferred();
  let reads = 0;
  const fetchMock = stubApi({
    [BOARD]: () => {
      reads += 1;
      if (reads === 1) {
        return json(board(CARDS));
      }
      return reads === 2 ? json({ status: 500 }, 500) : held.promise;
    },
  });
  renderBoard();
  await screen.findByText("T-2");
  startDrag("T-2");
  focusWindow();
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1); // deferred while the drag runs
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await screen.findByText("The board could not be loaded. Try Refresh.");
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  expect(screen.getByRole("status").textContent).toBe(LOST_DRAG);
  expect(screen.getByRole("alert").textContent).toBe("The board could not be loaded. Try Refresh.");
  await act(async () => {
    held.resolve(json(board(CARDS)));
    await held.promise;
  });
  await screen.findByText("T-2");
  await settle();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
});

// Item 3: a denied Refresh during a drag keeps its own rule (packet 044 round 3). The denial
// clears the notice and drops the deferred load.
test("a denied Refresh during a drag shows the denial and no lost-drag notice", async () => {
  stubViewport(false);
  let reads = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++reads === 1 ? json(board(CARDS)) : json({ status: 403 }, 403)),
  });
  renderBoard();
  await screen.findByText("T-2");
  startDrag("T-2");
  focusWindow();
  await settle();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await screen.findByText("You do not have access to this board.");
  await settle();
  expect(screen.getByRole("status").textContent).toBe("");
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
});

// ---- Review round 4 ----

// B2 (AC7): the user moves focus during the save. The finished create leaves it there.
test("a finished create keeps focus that the user moved during the save", async () => {
  stubViewport(true);
  const save = deferred();
  stubApi({
    ...taskFormRoutes(),
    [BOARD]: boards(board([card(1, "todo")]), board([card(1, "todo"), card(3, "todo")])),
    [TEAMS]: () => json({ items: [{ ...PLATFORM, retired: false, description: null }] }),
    "POST /api/v1/tasks": () => save.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  fireEvent.change(await screen.findByLabelText("Title"), { target: { value: "New" } });
  await waitFor(() =>
    expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(
      PLATFORM.id,
    ),
  );
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  const toggle = screen.getByRole("button", { name: "Show filters" });
  toggle.focus();
  await act(async () => {
    save.resolve(json({ display_id: "T-3", status: "todo" }, 201));
    await save.promise;
  });
  expect((await screen.findByRole("status")).textContent).toBe("Task T-3 created.");
  await screen.findByText("T-3");
  await settle();
  expect(document.activeElement).toBe(toggle);
});

// NB3: a sorted narrow board starts no native drag. Move to stays.
test("a sorted narrow board has no draggable card and keeps Move to", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=asc`);
  stubViewport(true);
  stubApi({ [`${BOARD}&sort=title&dir=asc`]: boards(board([card(1, "todo"), card(2, "todo")])) });
  renderBoard();
  await screen.findByText("T-1");
  const item = screen.getByText("T-1").closest("li");
  expect(item?.getAttribute("draggable")).toBeNull();
  expect(screen.getByRole("group", { name: "Move T-1 to" })).toBeTruthy();
});

// NB3 guard: a sorted wide board keeps the drag to another column (packet 044, KX-11).
test("a sorted wide board keeps draggable cards", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=asc`);
  stubViewport(false);
  stubApi({ [`${BOARD}&sort=title&dir=asc`]: boards(board([card(1, "todo")])) });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.getByText("T-1").closest("li")?.getAttribute("draggable")).toBe("true");
});
