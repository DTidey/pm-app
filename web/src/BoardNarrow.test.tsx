// Packet 047 (KX-09): the narrow board. A labelled column selector with counts chooses the one
// column that the board shows. The choice survives a reload and a board load.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import type { ProjectBoard, TaskCard } from "./boardApi";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  board,
  callsTo,
  card,
  json,
  stubApi,
  taskFormRoutes,
} from "./testSupport";
import { NARROW_QUERY } from "./useNarrowView";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const MINE = `${BOARD}&assignment=me`;
const TEAMS = "GET /api/v1/teams?limit=200";
const STORED = `pm.board-column.${PROJECT_ID}`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;

// A matchMedia stub for the board breakpoint. `resize` changes the answer and tells listeners.
function stubViewport(narrow: boolean) {
  let matches = narrow;
  const listeners = new Set<() => void>();
  const list = {
    get matches() {
      return matches;
    },
    media: NARROW_QUERY,
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  };
  const matchMedia = vi.fn((query: string) => {
    expect(query).toBe(NARROW_QUERY);
    return list;
  });
  vi.stubGlobal("matchMedia", matchMedia);
  return {
    resize(next: boolean) {
      matches = next;
      act(() => listeners.forEach((listener) => listener()));
    },
  };
}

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
  expect(window.sessionStorage.getItem(STORED)).toBe("blocked");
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
  window.sessionStorage.setItem(STORED, "blocked");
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
  window.sessionStorage.setItem(STORED, "<b>archived</b>");
  stubApi({ [BOARD]: boards(board(CARDS)) });
  renderBoard();
  await screen.findByText("T-1");
  expect(selector().value).toBe("todo");
  expect(document.body.innerHTML).not.toContain("archived");
});

// Adversarial: the choice of one project does not apply to another project.
test("a stored column of another project does not apply", async () => {
  stubViewport(true);
  window.sessionStorage.setItem("pm.board-column.0190a000-0000-7000-8000-000000000099", "done");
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
