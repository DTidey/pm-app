// Packet 024 AC11 to AC13: the board filter bar, the filters in the page address, the old-filter
// cancel in the board queue and the return from the task page (KX-03, KX-04, KX-07).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board, type TextMemory } from "./Board";
import type { ColumnPage, TaskCard } from "./boardApi";
import { boardReturn } from "./route";
import {
  CONTRIBUTOR,
  DATA,
  PLATFORM,
  PROJECT_ID,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  json,
  stubApi,
} from "./testSupport";

const BOARD_PATH = `/api/v1/projects/${PROJECT_ID}/board`;
const BOARD = `GET ${BOARD_PATH}?done=recent`;
const MINE = `${BOARD}&assignment=me`;
const PEOPLE = `GET ${BOARD_PATH}/people?limit=200`;
const TEAMS = "GET /api/v1/teams?limit=200";
const ADA = { id: "0190d000-0000-7000-8000-00000000000a", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-00000000000b", name: "Bea Builder" };
const [T1, T2, T3] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
const OPTIONS = {
  [PEOPLE]: () => json({ items: [ADA, BEA], total: 2, next_cursor: null }),
  [TEAMS]: () => json({ items: [{ ...PLATFORM, retired: false }, { ...DATA, retired: true }] }),
};

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderBoard(textMemory?: TextMemory) {
  const navigate = vi.fn();
  const onSignedOut = vi.fn<() => void>();
  const view = render(
    <Board
      projectId={PROJECT_ID}
      me={CONTRIBUTOR}
      navigate={navigate}
      onSignedOut={onSignedOut}
      textMemory={textMemory}
    />,
  );
  return { navigate, onSignedOut, unmount: view.unmount };
}

function todoIds(): string[] {
  const todo = screen.getByRole("region", { name: /^To Do/ });
  return within(todo)
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

async function openFilters() {
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
}

function summary(): string {
  return document.querySelector(".filter-summary")?.textContent ?? "";
}

// AC11 (KX-03, KX-07): the text applies with Apply. The API gets it, and the address and the
// history state never hold it.
test("the text filter goes to the API, never to the address", async () => {
  const query = `${BOARD}&q=50%25_off+now`;
  const fetchMock = stubApi({ [BOARD]: () => json(board([T1, T2])), [query]: () => json(board([T2])), ...OPTIONS });
  renderBoard();
  await openFilters();
  fireEvent.change(screen.getByLabelText("Title or ID"), { target: { value: " 50%_off now " } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-2"]));
  expect(callsTo(fetchMock, query)).toHaveLength(1);
  expect(window.location.search).toBe("");
  expect(JSON.stringify(window.history.state)).not.toContain("50");
  expect(summary()).toBe('Filters: title or ID contains "50%_off now".');
});

// AC11: Me, a team and Clear filters. The address keeps the keys and the sort.
test("Me and a team apply at once, and Clear filters keeps the sort", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=title&dir=desc`);
  const sorted = `${BOARD}&sort=title&dir=desc`;
  const mine = `${sorted}&assignment=me`;
  const mineInTeam = `${mine}&team=${PLATFORM.id}`;
  const fetchMock = stubApi({
    [sorted]: () => json(board([T1, T2, T3])),
    [mine]: () => json(board([T1, T2])),
    [mineInTeam]: () => json(board([T1])),
    ...OPTIONS,
  });
  renderBoard();
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await waitFor(() => expect(todoIds()).toEqual(["T-1", "T-2"]));
  fireEvent.click(await screen.findByRole("checkbox", { name: "Platform" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-1"]));
  expect(window.location.search).toBe(`?sort=title&dir=desc&assignment=me&team=${PLATFORM.id}`);
  expect(summary()).toBe("Filters: assigned to me, team Platform.");
  expect(screen.getByRole("checkbox", { name: "Data (retired)" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-1", "T-2", "T-3"]));
  expect(window.location.search).toBe("?sort=title&dir=desc");
  expect(summary()).toBe("No filters.");
  expect(screen.queryByRole("button", { name: "Clear filters" })).toBeNull();
  expect(callsTo(fetchMock, sorted)).toHaveLength(2);
});

// AC11 (KX-03): "Selected people" sends nothing until a person is checked. OR within people.
test("selected people apply with the first person", async () => {
  const one = `${BOARD}&assignment=people&assignee=${ADA.id}`;
  const two = `${one}&assignee=${BEA.id}`;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1, T2, T3])),
    [one]: () => json(board([T1])),
    [two]: () => json(board([T1, T3])),
    ...OPTIONS,
  });
  renderBoard();
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "people" } });
  fireEvent.click(await screen.findByRole("checkbox", { name: "Ada Lovelace" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-1"]));
  fireEvent.click(screen.getByRole("checkbox", { name: "Bea Builder" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-1", "T-3"]));
  expect(summary()).toBe("Filters: assigned to Ada Lovelace or Bea Builder.");
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
});

// AC11 (KX-09): a filtered empty column says that nothing matches
test("a filtered empty column says that no task matches", async () => {
  stubApi({ [BOARD]: () => json(board([T1])), [MINE]: () => json(board([])), ...OPTIONS });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.getAllByText("No tasks.")).toHaveLength(3);
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await waitFor(() => expect(screen.getAllByText("No tasks match the filters.")).toHaveLength(4));
});

// AC11 (AC4): a 422 invalid_reference names the cause and offers Clear filters
test("a filter value that is not available shows a message and Clear filters", async () => {
  const gone = "0190b000-0000-7000-8000-0000000000ff";
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?team=${gone}`);
  stubApi({
    [`${BOARD}&team=${gone}`]: () =>
      json({ type: "invalid_reference", title: "A referenced record is not available.", status: 422 }, 422),
    [BOARD]: () => json(board([T1])),
    ...OPTIONS,
  });
  renderBoard();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "A filter is not available. Clear filters to see the board.",
  );
  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await screen.findByText("T-1");
  expect(window.location.search).toBe("");
});

function page(items: TaskCard[], total: number, next: string | null): ColumnPage {
  return { status: "todo", items, total, next_cursor: next, done_window: null };
}

// AC12 (KX-04): Load more sends the filter of the shown answer with its cursor
test("Load more sends the filter of the shown answer", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  const more = `GET ${BOARD_PATH}/columns/todo?done=recent&assignment=me&cursor=c1`;
  const fetchMock = stubApi({
    [MINE]: () => json(board([T1], { todo: 2 }, { todo: "c1" })),
    [more]: () => json(page([T2], 2, null)),
  });
  renderBoard();
  fireEvent.click(await screen.findByRole("button", { name: "Load more in To Do" }));
  await waitFor(() => expect(todoIds()).toEqual(["T-1", "T-2"]));
  expect(callsTo(fetchMock, more)).toHaveLength(1);
});

// AC12: an old filter's board answer that arrives late changes nothing. The read is aborted.
test("a late board answer of an old filter changes nothing", async () => {
  const late = deferred();
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1, T2, T3])),
    [MINE]: () => late.promise,
    [`${BOARD}&assignment=unassigned`]: () => json(board([T3])),
    ...OPTIONS,
  });
  renderBoard();
  await screen.findByText("T-3");
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await waitFor(() => expect(callsTo(fetchMock, MINE)).toHaveLength(1));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "unassigned" } });
  const signal = callsTo(fetchMock, MINE)[0][1]?.signal;
  expect(signal?.aborted).toBe(true);
  await act(async () => {
    late.resolve(json(board([T1])));
  });
  await waitFor(() => expect(todoIds()).toEqual(["T-3"]));
  expect(summary()).toBe("Filters: unassigned.");
});

// AC12: a Load more of the old filter that is in flight changes nothing after a filter change
test("a late Load more answer of an old filter changes nothing", async () => {
  const more = deferred();
  const loadMore = `GET ${BOARD_PATH}/columns/todo?done=recent&cursor=c1`;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1], { todo: 3 }, { todo: "c1" })),
    [loadMore]: () => more.promise,
    [MINE]: () => json(board([T2])),
    ...OPTIONS,
  });
  renderBoard();
  fireEvent.click(await screen.findByRole("button", { name: "Load more in To Do" }));
  await waitFor(() => expect(callsTo(fetchMock, loadMore)).toHaveLength(1));
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  expect(callsTo(fetchMock, loadMore)[0][1]?.signal?.aborted).toBe(true);
  await act(async () => {
    more.resolve(json(page([T3], 3, null)));
  });
  await waitFor(() => expect(todoIds()).toEqual(["T-2"]));
  expect(screen.queryByText("T-3")).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});

// AC12 adversarial: a write is never aborted. Its message shows, and its reload uses the new filter
test("a move during a filter change is not aborted and reloads with the new filter", async () => {
  const moved = deferred();
  const MOVE = `POST /api/v1/tasks/${T1.id}/move`;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1, T2])),
    [MOVE]: () => moved.promise,
    [MINE]: () => json(board([{ ...T1, status: "done" }])),
    ...OPTIONS,
  });
  renderBoard();
  await screen.findByText("T-1");
  await openFilters();
  await screen.findByRole("checkbox", { name: "Platform" }); // the options left the queue
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Done" }));
  await waitFor(() => expect(callsTo(fetchMock, MOVE)).toHaveLength(1));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  expect(callsTo(fetchMock, MOVE)[0][1]?.signal).toBeUndefined();
  await act(async () => {
    moved.resolve(json({ ...T1, status: "done" }));
  });
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to Done.");
  await waitFor(() => expect(screen.queryByText("T-2")).toBeNull());
  expect(callsTo(fetchMock, MINE).length).toBeGreaterThanOrEqual(1);
});

// AC13 (KX-07): the card link marks the board entry, so the browser Back button is a return
test("opening a task marks the board entry with the sort and the filter keys", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  stubApi({ [MINE]: () => json(board([T1])) });
  const { navigate } = renderBoard();
  fireEvent.click(await screen.findByRole("link", { name: "Task 1" }));
  // Packet 079 (KX-07 usable position): the state also holds the random key of the board visit.
  const state = { projectId: PROJECT_ID, query: "assignment=me", position: expect.stringMatching(/^[a-z]{20}$/) };
  expect(boardReturn()).toEqual(state);
  expect(navigate).toHaveBeenCalledWith(`/tasks/${T1.id}`, state);
});

// AC13 (KX-07): a return restores the text from page memory. The query then has the text.
test("a return restores the text term from page memory", async () => {
  window.history.replaceState({ projectId: PROJECT_ID, query: "assignment=me" }, "", `/projects/${PROJECT_ID}?assignment=me`);
  const memory: TextMemory = new Map([[PROJECT_ID, "docs"]]);
  const fetchMock = stubApi({ [`${MINE}&q=docs`]: () => json(board([T2])) });
  renderBoard(memory);
  await screen.findByText("T-2");
  expect(callsTo(fetchMock, `${MINE}&q=docs`)).toHaveLength(1);
  expect(summary()).toBe('Filters: title or ID contains "docs", assigned to me.');
  expect(memory.get(PROJECT_ID)).toBe("docs");
});

// AC13: a board opened without a return (for example from the project list) has no text term,
// and the old term is dropped. Another project's state is no return either.
test.each([null, { projectId: "other", query: "" }])("no return with state %j drops the text", async (state) => {
  window.history.replaceState(state, "", `/projects/${PROJECT_ID}`);
  const memory: TextMemory = new Map([[PROJECT_ID, "docs"]]);
  const fetchMock = stubApi({ [BOARD]: () => json(board([T1])) });
  renderBoard(memory);
  await screen.findByText("T-1");
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
  expect(memory.has(PROJECT_ID)).toBe(false);
});

// AC11: an address with a team opens the controls, so the summary can name the team
test("an address with a team opens the controls and names the team", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?team=${PLATFORM.id}`);
  stubApi({ [`${BOARD}&team=${PLATFORM.id}`]: () => json(board([T1])), ...OPTIONS });
  renderBoard();
  await screen.findByText("T-1");
  await waitFor(() => expect(summary()).toBe("Filters: team Platform."));
  expect((screen.getByRole("checkbox", { name: "Platform" }) as HTMLInputElement).checked).toBe(true);
  expect(screen.getByRole("button", { name: "Hide filters" }).getAttribute("aria-expanded")).toBe("true");
});

// AC12: a board load of an old filter that waits in the queue never starts
test("a queued load of an old filter never starts", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1, T2])),
    [PEOPLE]: () => held.promise,
    [TEAMS]: OPTIONS[TEAMS],
    [MINE]: () => json(board([T1])),
    [`${BOARD}&assignment=unassigned`]: () => json(board([T2])),
  });
  renderBoard();
  await screen.findByText("T-2");
  await openFilters(); // the people request holds the queue
  await waitFor(() => expect(callsTo(fetchMock, PEOPLE)).toHaveLength(1));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "unassigned" } });
  await act(async () => {
    held.resolve(json({ items: [ADA], total: 1, next_cursor: null }));
  });
  await waitFor(() => expect(todoIds()).toEqual(["T-2"]));
  expect(callsTo(fetchMock, MINE)).toHaveLength(0);
});

// AC12 adversarial: a 401 of an old filter's read still ends the session
test("a late 401 of an old filter still ends the session", async () => {
  const late = deferred();
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1])),
    [MINE]: () => late.promise,
    [`${BOARD}&assignment=unassigned`]: () => json(board([])),
    ...OPTIONS,
  });
  const { onSignedOut } = renderBoard();
  await screen.findByText("T-1");
  await openFilters();
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await waitFor(() => expect(callsTo(fetchMock, MINE)).toHaveLength(1));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "unassigned" } });
  await act(async () => {
    late.resolve(json({ type: "unauthenticated" }, 401));
  });
  await waitFor(() => expect(onSignedOut).toHaveBeenCalled());
});

// Review round 2 (packet 019 session rule): a 401 on the team options ends the session at once.
// The loader does not wait for the people request first, and it does not send it.
test("a 401 on the team options ends the session at once", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1])),
    [TEAMS]: () => json({ type: "unauthenticated" }, 401),
    [PEOPLE]: () => held.promise,
  });
  const { onSignedOut } = renderBoard();
  await openFilters();
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
  expect(callsTo(fetchMock, PEOPLE)).toHaveLength(0);
});

// Review round 2: a 401 on a later people page ends the session, and no further page goes out
test("a 401 on a people page ends the session and stops the pages", async () => {
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1])),
    [TEAMS]: OPTIONS[TEAMS],
    [PEOPLE]: () => json({ items: [ADA], total: 3, next_cursor: "p2" }),
    [`${PEOPLE}&cursor=p2`]: () => json({ type: "unauthenticated" }, 401),
  });
  const { onSignedOut } = renderBoard();
  await openFilters();
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
  expect(callsTo(fetchMock, `${PEOPLE}&cursor=p2`)).toHaveLength(1);
  expect(screen.queryByRole("checkbox", { name: "Ada Lovelace" })).toBeNull();
});

// Final round (AC12): a filter change drops the follow-up column read of a reorder, but the write
// still reports its 403 or 409. The old-filter read never goes out, and the board shows the new
// filter.
test.each([
  [403, { type: "forbidden", title: "x", status: 403 }, "You cannot reorder this task."],
  [409, { type: "reorder_conflict", title: "x", status: 409, current: T2 }, "This card moved."],
])("a reorder %s during a filter change still shows its reason", async (status, body, reason) => {
  const written = deferred();
  const REORDER = `POST /api/v1/tasks/${T2.id}/reorder`;
  const oldReload = `GET ${BOARD_PATH}/columns/todo?done=recent&limit=50`;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([T1, T2])),
    [REORDER]: () => written.promise,
    [MINE]: () => json(board([T1])),
    ...OPTIONS,
  });
  renderBoard();
  await openFilters();
  await screen.findByRole("checkbox", { name: "Platform" }); // the options left the queue
  fireEvent.click(screen.getByRole("button", { name: "Move T-2 to top" }));
  await waitFor(() => expect(callsTo(fetchMock, REORDER)).toHaveLength(1));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await act(async () => {
    written.resolve(json(body, status));
  });
  expect((await screen.findByRole("alert")).textContent).toBe(reason);
  await waitFor(() => expect(todoIds()).toEqual(["T-1"]));
  expect(callsTo(fetchMock, oldReload)).toHaveLength(0);
  expect(screen.getByRole("alert").textContent).toBe(reason);
});

// Final round (AC12): the same rule on the move path. The filter changes while the follow-up board
// read waits. The move still reports its reason, without a reload claim, and the late old-filter
// answer changes nothing.
test.each([
  [403, { type: "forbidden", title: "x", status: 403 }, "You cannot move this task."],
  [409, { type: "write_conflict", title: "x", status: 409 }, "This task changed."],
])("a move %s with a dropped follow-up read still shows its reason", async (status, body, reason) => {
  const followUp = deferred();
  const MOVE = `POST /api/v1/tasks/${T1.id}/move`;
  let boardReads = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (boardReads++ === 0 ? json(board([T1, T2])) : followUp.promise),
    [MOVE]: () => json(body, status),
    [MINE]: () => json(board([T1])),
    ...OPTIONS,
  });
  renderBoard();
  await openFilters();
  await screen.findByRole("checkbox", { name: "Platform" });
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Done" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  fireEvent.change(screen.getByLabelText("Assigned to"), { target: { value: "me" } });
  await act(async () => {
    followUp.resolve(json(board([T1, T2, T3])));
  });
  expect((await screen.findByRole("alert")).textContent).toBe(reason);
  await waitFor(() => expect(todoIds()).toEqual(["T-1"]));
  expect(screen.queryByText("T-3")).toBeNull();
});

// Packet 049 AC4 (KX-10, DEC-44.5, AT-96): with a filter active, a reorder action names the
// visible neighbours, not the hidden cards between them. The column reload keeps the filter.
// The filter hides T-2 and T-4, so the board answer holds T-1, T-3 and T-5 only.
const T5 = card(5, "todo");
test.each([
  ["Move T-5 up", T5, { before_id: T1.id, after_id: T3.id }, ["T-1", "T-5", "T-3"]],
  ["Move T-1 down", T1, { before_id: T3.id, after_id: T5.id }, ["T-3", "T-1", "T-5"]],
])("%s under a filter sends the visible neighbours", async (name, moved, placement, shown) => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  const REORDER = `POST /api/v1/tasks/${moved.id}/reorder`;
  const RELOAD = `GET ${BOARD_PATH}/columns/todo?done=recent&assignment=me&limit=50`;
  const byId = new Map([T1, T3, T5].map((c) => [c.display_id, c]));
  const items = shown.map((id) => byId.get(id) as TaskCard);
  const fetchMock = stubApi({
    [MINE]: () => json(board([T1, T3, T5])),
    [REORDER]: () => json(moved),
    [RELOAD]: () => json(page(items, 3, null)),
    ...OPTIONS,
  });
  renderBoard();
  await screen.findByText("T-5");
  expect(todoIds()).toEqual(["T-1", "T-3", "T-5"]);
  fireEvent.click(screen.getByRole("button", { name }));
  await waitFor(() => expect(callsTo(fetchMock, REORDER)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, REORDER)[0])).toEqual({ board: "project", column: "todo", ...placement });
  await waitFor(() => expect(callsTo(fetchMock, RELOAD)).toHaveLength(1));
  await waitFor(() => expect(todoIds()).toEqual(shown));
});
