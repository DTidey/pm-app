// Packet 013 AC6, AC7, AC10 to AC14: the board, the Done window, Move to and its failures.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import type { ProjectBoard, TaskCard } from "./boardApi";
import {
  CONTRIBUTOR,
  DATA,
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

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const BOARD_ALL = `GET /api/v1/projects/${PROJECT_ID}/board?done=all`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderBoard(me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn<() => void>();
  render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={onSignedOut} />);
  return { onSignedOut };
}

// Answers the board reads in order. The last answer repeats.
function boards(...answers: ProjectBoard[]) {
  let index = 0;
  return () => json(answers[Math.min(index++, answers.length - 1)]);
}

function moveButton(displayId: string, state: string) {
  return within(screen.getByRole("group", { name: `Move ${displayId} to` })).getByRole("button", {
    name: state,
  });
}

test("four labelled columns in the fixed order, cards with ID, title and team", async () => {
  const fetchMock = stubApi({ [BOARD]: boards(board([card(1, "todo"), card(2, "blocked")])) });
  renderBoard();
  expect(await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(screen.getByText("Work you can access")).toBeTruthy();
  const columns = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
  expect(columns).toEqual(["To Do (1)", "In Progress (0)", "Blocked (1)", "Done (0)"]);
  const todo = screen.getByRole("region", { name: "To Do (1)" });
  expect(within(todo).getByText("T-1")).toBeTruthy();
  expect(within(todo).getByText("Task 1")).toBeTruthy();
  expect(within(todo).getByText("Team: Platform")).toBeTruthy();
  expect(within(screen.getByRole("region", { name: "In Progress (0)" })).getByText("No tasks.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, BOARD)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

// Packet 123 (KB-01, KB-02): a project board shows the cards of every responsible team. Platform
// and Data cards share one column, and a Data card stands in a second column.
test("AT-04.10: the project board shows the cards of both teams", async () => {
  const platform = card(1, "todo");
  const dataTodo = { ...card(2, "todo"), team: DATA };
  const dataBlocked = { ...card(3, "blocked"), team: DATA };
  stubApi({ [BOARD]: boards(board([platform, dataTodo, dataBlocked])) });
  renderBoard();
  await screen.findByText("T-1");
  const todo = screen.getByRole("region", { name: "To Do (2)" });
  const cardOf = (id: string) => within(todo).getByText(id).closest("li") as HTMLElement;
  expect(within(cardOf("T-1")).getByText("Team: Platform")).toBeTruthy();
  expect(within(cardOf("T-2")).getByText("Team: Data")).toBeTruthy();
  const blocked = within(screen.getByRole("region", { name: "Blocked (1)" }));
  expect(within(blocked.getByText("T-3").closest("li") as HTMLElement).getByText("Team: Data")).toBeTruthy();
  expect(screen.getAllByText(/^Team: /).map((line) => line.textContent)).toEqual([
    "Team: Platform",
    "Team: Data",
    "Team: Data",
  ]);
});

test("a column with more cards than shown says so", async () => {
  const cards = Array.from({ length: 50 }, (_, i) => card(i + 1, "todo"));
  stubApi({ [BOARD]: boards(board(cards, { todo: 73 })) });
  renderBoard();
  expect(await screen.findByText("50 of 73 shown")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "To Do (73)" })).toBeTruthy();
});

test("the Done column shows the UTC cutoff and both counts. Show older Done reads done=all", async () => {
  const recent = board([card(5, "done")]);
  const all: ProjectBoard = {
    ...board([card(5, "done"), card(6, "done")]),
    done_window: { ...recent.done_window, scope: "all", all_total: 2 },
  };
  const fetchMock = stubApi({ [BOARD]: boards(recent), [BOARD_ALL]: boards(all) });
  renderBoard();
  expect(
    await screen.findByText("Entered Done since 2026-11-06 09:30:00.123456 UTC: 1 of 2 Done tasks."),
  ).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Show older Done" }));
  expect(await screen.findByText("All 2 Done tasks.")).toBeTruthy();
  expect(screen.getByText("T-6")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, BOARD_ALL)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  fireEvent.click(screen.getByRole("button", { name: "Show recent Done" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
});

test("Refresh reads the board again as a user action", async () => {
  const fetchMock = stubApi({ [BOARD]: boards(board([])) });
  renderBoard();
  fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

test("Move to sends the card's revisions with the CSRF token, then reloads without the marker", async () => {
  const task = card(1, "todo", 3);
  const fetchMock = stubApi({
    [BOARD]: boards(board([task]), board([{ ...task, status: "blocked", workflow_revision: 4 }])),
    [moveKey(task)]: () => json({ ...task, status: "blocked", workflow_revision: 4 }),
  });
  renderBoard();
  await screen.findByText("T-1");
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  expect(within(group).getAllByRole("button").map((b) => b.textContent)).toEqual([
    "In Progress",
    "Blocked",
    "Done",
  ]);
  fireEvent.click(moveButton("T-1", "Blocked"));
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to Blocked.");
  const [call] = callsTo(fetchMock, moveKey(task));
  expect(bodyOf(call)).toEqual({
    status: "blocked",
    expected_workflow_revision: 3,
    expected_scope_revision: 1,
  });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  await waitFor(() => expect(screen.getByRole("heading", { name: "Blocked (1)" })).toBeTruthy());
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
});

// Adversarial: after a 409, the second change uses the revision of the reloaded card.
test("409 shows the message, reloads, and the next move uses the new revision", async () => {
  const stale = card(1, "todo", 1);
  const current = { ...stale, status: "in_progress" as const, workflow_revision: 2 };
  const moves: unknown[] = [];
  stubApi({
    [BOARD]: boards(board([stale]), board([current])),
    [moveKey(stale)]: (init) => {
      moves.push(JSON.parse(String(init?.body)));
      return moves.length === 1
        ? json({ type: "revision_conflict", status: 409, current }, 409)
        : json({ ...current, status: "done", workflow_revision: 3 });
    },
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This task changed. The board is reloaded.",
  );
  await screen.findByRole("heading", { name: "In Progress (1)" });
  await waitFor(() => expect((moveButton("T-1", "Done") as HTMLButtonElement).disabled).toBe(false));
  fireEvent.click(moveButton("T-1", "Done"));
  await screen.findByText("T-1 moved to Done.");
  expect(moves).toEqual([
    { status: "blocked", expected_workflow_revision: 1, expected_scope_revision: 1 },
    { status: "done", expected_workflow_revision: 2, expected_scope_revision: 1 },
  ]);
  expect(screen.queryByRole("alert")).toBeNull();
});

test.each([
  [403, "You cannot move this task. The board is reloaded."],
  [404, "This task is no longer available. The board is reloaded."],
  [503, "The move failed. The board is reloaded."],
])("a move answered with %i shows its reason and reloads the board", async (status, message) => {
  const task = card(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: boards(board([task])),
    [moveKey(task)]: () => json({ status }, status),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Done"));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
});

// Packet 023 AC7 (DEC-43): a task of a retired team does not leave Done. The plain message
// shows, the board reloads through the queue, and the card stays in Done.
test("a move out of Done of a retired team's task shows the message and keeps the card", async () => {
  const task = card(1, "done");
  const fetchMock = stubApi({
    [BOARD]: boards(board([task])),
    [moveKey(task)]: () => json({ type: "team_retired", title: "The team is retired.", status: 409 }, 409),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "To Do"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The team of this task is retired, so the task stays in Done. The board is reloaded.",
  );
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(within(screen.getByRole("region", { name: "Done (1)" })).getByText("T-1")).toBeTruthy();
  expect(screen.getByRole("heading", { name: "To Do (0)" })).toBeTruthy();
  expect(screen.getByRole("status").textContent).toBe("");
  await waitFor(() => expect((moveButton("T-1", "Blocked") as HTMLButtonElement).disabled).toBe(false));
});

// Packet 023 AC7 adversarial: the reload after the refusal fails. The message stays, without the
// reload sentence, and the board shows its load error.
test("a team_retired refusal with a failed reload shows the reason only", async () => {
  const task = card(1, "done");
  let reads = 0;
  stubApi({
    [BOARD]: () => (++reads === 1 ? json(board([task])) : json({ status: 503 }, 503)),
    [moveKey(task)]: () => json({ type: "team_retired", status: 409 }, 409),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  await waitFor(() =>
    expect(screen.getAllByRole("alert").map((a) => a.textContent)).toContain(
      "The team of this task is retired, so the task stays in Done.",
    ),
  );
});

test("nothing moves on screen before the server answers, and the buttons wait", async () => {
  const task = card(1, "todo");
  const pending = deferred();
  stubApi({ [BOARD]: boards(board([task])), [moveKey(task)]: () => pending.promise });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  expect(screen.getByRole("heading", { name: "To Do (1)" })).toBeTruthy();
  // Packet 105: the buttons wait as inactive controls (aria-disabled), so a focused one keeps focus
  expect(moveButton("T-1", "Done").getAttribute("aria-disabled")).toBe("true");
  await act(async () => {
    pending.resolve(json({ type: "revision_conflict" }, 409));
  });
  await screen.findByText("This task changed. The board is reloaded.");
  expect(screen.getByRole("heading", { name: "To Do (1)" })).toBeTruthy();
});

test("a network error on a move reloads the board", async () => {
  const task = card(1, "todo");
  stubApi({
    [BOARD]: boards(board([task])),
    [moveKey(task)]: () => {
      throw new TypeError("Failed to fetch");
    },
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Done"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The move failed. The board is reloaded.",
  );
});

test("a Portfolio viewer sees no Create task and no Move to", async () => {
  stubApi({ [BOARD]: boards(board([card(1, "todo")])) });
  renderBoard(VIEWER);
  await screen.findByText("T-1");
  expect(screen.queryByRole("group")).toBeNull();
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
});

test.each([
  [403, "You do not have access to this board."],
  [404, "This project was not found."],
  [500, "The board could not be loaded. Try Refresh."],
])("a board answered with %i shows its own message", async (status, message) => {
  stubApi({ [BOARD]: () => json({ status }, status) });
  renderBoard(VIEWER);
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  expect(screen.queryByRole("region", { name: /^To Do/ })).toBeNull();
});

test("401 on the board signs the user out on screen", async () => {
  stubApi({ [BOARD]: () => json({ type: "unauthenticated" }, 401) });
  const { onSignedOut } = renderBoard();
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledOnce());
});

test("a focus refresh reloads the board without the marker", async () => {
  const fetchMock = stubApi({ [BOARD]: boards(board([card(1, "todo")])) });
  renderBoard();
  await screen.findByText("T-1");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
});

// Adversarial (CSP-01): user text with HTML renders as text and adds no element.
test("a title and a team name with HTML show as text", async () => {
  const evil = {
    ...card(1, "todo"),
    title: '<img src=x onerror="alert(1)"><b>bold</b>',
    team: { id: "t", name: "<script>alert(2)</script>" },
  };
  stubApi({ [BOARD]: boards(board([evil])) });
  const { container } = render(
    <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />,
  );
  expect(await screen.findByText(evil.title)).toBeTruthy();
  expect(screen.getByText("Team: <script>alert(2)</script>")).toBeTruthy();
  expect(container.querySelector("img, b, script")).toBeNull();
});

// Review round 1: a scope change during a pending move. Packet 017 review round 3: the board
// runs one request at a time, so the scope load waits for the move and its reload. Both use the
// all scope, so the board keeps showing all Done tasks.
test("Show older Done during a pending move loads the all scope after the move", async () => {
  const task = card(1, "todo");
  const pending = deferred();
  const all: ProjectBoard = {
    ...board([task, card(6, "done")]),
    done_window: { ...board([]).done_window, scope: "all", all_total: 1 },
  };
  const fetchMock = stubApi({
    [BOARD]: boards(board([task])),
    [BOARD_ALL]: boards(all),
    [moveKey(task)]: () => pending.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  fireEvent.click(screen.getByRole("button", { name: "Show older Done" }));
  expect(callsTo(fetchMock, BOARD_ALL)).toHaveLength(0);
  await act(async () => {
    pending.resolve(json({ ...task, status: "blocked", workflow_revision: 2 }));
  });
  await screen.findByText("All 1 Done tasks.");
  await waitFor(() => expect(callsTo(fetchMock, BOARD_ALL)).toHaveLength(2));
  expect(callsTo(fetchMock, BOARD)).toHaveLength(1);
});

// Review round 1: the move buttons wait for the newest board answer, also when a focus refresh
// starts during the reload after the move.
test("the move buttons stay disabled until the newest board answer arrives", async () => {
  const task = card(1, "todo");
  const reloadAfterMove = deferred();
  const focusRefresh = deferred();
  const answers = [() => json(board([task])), () => reloadAfterMove.promise, () => focusRefresh.promise];
  let index = 0;
  const fetchMock = stubApi({
    [BOARD]: () => answers[Math.min(index++, answers.length - 1)](),
    [moveKey(task)]: () => json({ ...task, status: "blocked", workflow_revision: 2 }),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  await screen.findByText("The move is saved."); // packet 044 round 5: no task ID before the reload
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await act(async () => {
    reloadAfterMove.resolve(json(board([{ ...task, status: "blocked", workflow_revision: 2 }])));
  });
  // Packet 029 round 2 (finding 7): during the background focus load the button keeps its focus
  // (not disabled), but it is inactive and a click sends nothing.
  const done = moveButton("T-1", "Done") as HTMLButtonElement;
  expect(done.disabled).toBe(false);
  expect(done.getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(done);
  await act(async () => {
    focusRefresh.resolve(json(board([{ ...task, status: "blocked", workflow_revision: 2 }])));
  });
  await waitFor(() => expect(moveButton("T-1", "Done").getAttribute("aria-disabled")).toBeNull());
  expect(callsTo(fetchMock, moveKey(task))).toHaveLength(1);
});

test("Refresh clears an old move message", async () => {
  const task = card(1, "todo");
  stubApi({
    [BOARD]: boards(board([task])),
    [moveKey(task)]: () => json({ type: "revision_conflict" }, 409),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Done"));
  await screen.findByRole("alert");
  await waitFor(() => expect((moveButton("T-1", "Done") as HTMLButtonElement).disabled).toBe(false));
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(screen.queryByRole("alert")).toBeNull();
});

test("the board region has its heading while it loads", () => {
  stubApi({ [BOARD]: () => deferred().promise });
  renderBoard();
  expect(screen.getByRole("region", { name: "Board" })).toBeTruthy();
});

// Round 3 of packet 013 covered a stalled reload that a focus refresh overtook. Packet 017 review
// round 3: the board runs one request at a time, so the focus refresh waits for the reload after
// the move. The move buttons stay disabled until both answered, and the newest answer shows.
test("a focus refresh waits for the reload after a move", async () => {
  const task = card(1, "todo");
  const moved = { ...task, status: "blocked" as const, workflow_revision: 2 };
  const stalled = deferred();
  const answers = [() => json(board([task])), () => stalled.promise, () => json(board([moved]))];
  let index = 0;
  const fetchMock = stubApi({
    [BOARD]: () => answers[Math.min(index++, answers.length - 1)](),
    [moveKey(task)]: () => json(moved),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Blocked"));
  await screen.findByText("The move is saved."); // packet 044 round 5: no task ID before the reload
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  expect(moveButton("T-1", "Done").getAttribute("aria-disabled")).toBe("true"); // packet 105
  await act(async () => {
    stalled.resolve(json(board([task])));
  });
  await screen.findByRole("heading", { name: "Blocked (1)" });
  await waitFor(() => expect(moveButton("T-1", "Done").getAttribute("aria-disabled")).toBeNull());
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
});

// Generalising check: a card ID that encodeURIComponent cannot encode fails the move cleanly.
test("a card ID that cannot be encoded gives a failed move, not a stuck board", async () => {
  const bad = { ...card(1, "todo"), id: "\ud800" };
  stubApi({ [BOARD]: boards(board([bad])) });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Done"));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The move failed. The board is reloaded.",
  );
  await waitFor(() => expect((moveButton("T-1", "Done") as HTMLButtonElement).disabled).toBe(false));
});

// Packet 017 review round 1, generalising check: a failed move with a failed board reload does
// not claim a reload. The board shows its own load message.
test("a failed move with a failed reload says only the reason", async () => {
  const task = card(1, "todo");
  let reads = 0;
  stubApi({
    [BOARD]: () => (++reads === 1 ? json(board([task])) : json({ status: 500 }, 500)),
    [moveKey(task)]: () => json({ type: "revision_conflict" }, 409),
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(moveButton("T-1", "Done"));
  await waitFor(() =>
    expect(screen.getAllByRole("alert").map((a) => a.textContent)).toEqual([
      "The board could not be loaded. Try Refresh.",
      "This task changed.",
    ]),
  );
  expect(screen.queryByText(/is reloaded/)).toBeNull();
});

// Packet 019 AC16 and AC18 (KX-02, KX-07): the card lists its assignees or "Unassigned", and the
// title opens the task page with the board sort in the history state
test("cards show assignees and open the task through the title", async () => {
  const shared = {
    ...card(1, "todo"),
    assignees: [
      { id: "u1", name: "Ada Lovelace" },
      { id: "u2", name: "" },
    ],
  };
  stubApi({ [BOARD]: boards(board([shared, card(2, "todo")])) });
  const navigate = vi.fn();
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={navigate} onSignedOut={vi.fn()} />);
  const todo = await screen.findByRole("region", { name: "To Do (2)" });
  expect(within(todo).getByText("Assignees: Ada Lovelace, Unnamed user")).toBeTruthy();
  expect(within(todo).getByText("Unassigned")).toBeTruthy();
  expect(within(todo).getAllByRole("listitem")).toHaveLength(2);
  const link = within(todo).getByRole("link", { name: "Task 1" });
  expect(link.getAttribute("href")).toBe(`/tasks/${shared.id}`);
  fireEvent.click(link);
  // Packet 079 (KX-07 usable position): the state also holds the random key of the board visit.
  expect(navigate).toHaveBeenCalledWith(`/tasks/${shared.id}`, { projectId: PROJECT_ID, query: "", position: expect.stringMatching(/^[a-z]{20}$/) });
});

// Packet 078, AT-98.5 (KX-02): every card of every column shows its own display ID, in the card
// with its title. Two cards in each of the four columns, with display numbers that are not in
// creation order.
test("AT-98.5: each card in each column shows its display ID", async () => {
  const numbers = { todo: [12, 3], in_progress: [40, 5], blocked: [7, 61], done: [9, 100] };
  const cards = Object.entries(numbers).flatMap(([status, ns]) =>
    ns.map((n) => card(n, status as TaskCard["status"])),
  );
  stubApi({ [BOARD]: boards(board(cards)) });
  renderBoard();
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  const regions = { todo: "To Do (2)", in_progress: "In Progress (2)", blocked: "Blocked (2)", done: "Done (2)" };
  for (const [status, ns] of Object.entries(numbers)) {
    const region = screen.getByRole("region", { name: regions[status as keyof typeof regions] });
    const shown = within(region)
      .getAllByRole("listitem")
      .map((item) => [item.querySelector(".card-id")?.textContent, within(item).getByRole("link").textContent]);
    expect(shown).toEqual(ns.map((n) => [`T-${n}`, `Task ${n}`]));
  }
});

// Packet 152 AC7 (spec 147 section a): the board header links to the project page.
test("the project board links to the project page", async () => {
  stubApi({ [BOARD]: boards(board([card(1, "todo")])) });
  renderBoard();
  const link = await screen.findByRole("link", { name: "Project overview" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}/overview`);
  expect(screen.getByRole("link", { name: "All projects" }).getAttribute("href")).toBe("/projects");
});
