// Packet 076 AC1-AC8: the team board screen at /teams/<team_id> (KB-02, KX-01-KX-05, KX-09,
// KX-11) on the packet 075 API. AT-04, AT-06, AT-09 (status part) and AT-41 are named per test.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board, TeamBoard } from "./Board";
import type { TaskCard, TeamBoard as TeamBoardData } from "./boardApi";
import type { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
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
  headersOf,
  json,
  peoplePage,
  stubApi,
  stubViewport,
} from "./testSupport";

const TEAM_ID = PLATFORM.id;
const BASE = `/api/v1/teams/${TEAM_ID}/board`;
const BOARD = `GET ${BASE}?done=recent`;
const PROJECTS = `GET ${BASE}/projects`;
const PEOPLE = `GET ${BASE}/people?limit=200`;
const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };
const KIOSK = { id: "0190a000-0000-7000-8000-000000000002", display_id: "P-8", name: "Kiosk rollout" };
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };

beforeEach(() => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
});

// A project card of Website relaunch, or an operational card with `project: null`.
function teamCard(n: number, status: TaskCard["status"], project: typeof WEBSITE | null = WEBSITE): TaskCard {
  return { ...card(n, status), project };
}

function teamBoard(cards: TaskCard[]): TeamBoardData {
  const { columns, done_window } = board(cards);
  return { team: PLATFORM, columns, done_window };
}

function renderTeamBoard(me: Me = CONTRIBUTOR, navigate = vi.fn()) {
  render(<TeamBoard teamId={TEAM_ID} me={me} navigate={navigate} onSignedOut={vi.fn()} />);
  return { navigate };
}

const CARDS = [teamCard(1, "todo"), teamCard(2, "todo", null), teamCard(3, "blocked", KIOSK)];

test("AT-04, AT-06: the team board shows project and operational cards together in four columns", async () => {
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard();
  expect(await screen.findByRole("heading", { level: 2, name: "Platform team board" })).toBeTruthy();
  const columns = screen.getAllByRole("heading", { level: 3 }).map((h) => h.textContent);
  expect(columns).toEqual(["To Do (2)", "In Progress (0)", "Blocked (1)", "Done (0)"]);
  const todo = screen.getByRole("region", { name: "To Do (2)" });
  const items = within(todo).getAllByRole("listitem");
  // KX-02: ID, title, project or Operational, team and assignees on each card
  expect(within(items[0]).getByText("Project: Website relaunch (P-7)")).toBeTruthy();
  expect(within(items[1]).getByText("Operational")).toBeTruthy();
  expect(within(items[1]).getByText("Team: Platform")).toBeTruthy();
  expect(within(items[1]).getByText("Unassigned")).toBeTruthy();
  expect(screen.getByText("Project: Kiosk rollout (P-8)")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, BOARD)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(screen.getByRole("link", { name: "All team boards" }).getAttribute("href")).toBe("/teams");
});

// AC-02, AT-41: a missing team, a nonmember and a Portfolio viewer get the same 404 from the API.
test.each([
  ["a Contributor", CONTRIBUTOR],
  ["a Portfolio viewer", VIEWER],
])("AT-41: a 404 gives %s the not-found message and no board", async (_name, me) => {
  stubApi({ [BOARD]: () => json({ type: "not_found" }, 404) });
  renderTeamBoard(me);
  expect(await screen.findByRole("alert")).toHaveProperty("textContent", "This team board was not found.");
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
  expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
});

test("a Portfolio viewer gets no Create task and no Move to on a team board answer", async () => {
  stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard(VIEWER);
  await screen.findByText("T-1");
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
  expect(screen.queryByRole("group", { name: /^Move / })).toBeNull();
});

// AT-09 (status part, AC-08): Move to on the team board changes the one task, then reloads.
test("AT-09: Move to sends the revisions with no drop position and reloads the team board", async () => {
  const task = teamCard(1, "todo");
  let cards = [task];
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(cards)),
    [`POST /api/v1/tasks/${task.id}/move`]: () => {
      cards = [{ ...task, status: "done", workflow_revision: 2 }];
      return json(cards[0]);
    },
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  const group = screen.getByRole("group", { name: "Move T-1 to" });
  fireEvent.click(within(group).getByRole("button", { name: "Done" }));
  expect((await screen.findByRole("status")).textContent).toBe("T-1 moved to Done.");
  const [call] = callsTo(fetchMock, `POST /api/v1/tasks/${task.id}/move`);
  expect(bodyOf(call)).toEqual({ status: "done", expected_workflow_revision: 1, expected_scope_revision: 1 });
  expect(screen.getByRole("heading", { name: "Done (1)" })).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
});

// Packet 079 (I3-03) replaces the packet 076 rule "no drag and no reorder controls": a writer gets
// both on the team board (KX-10). TeamBoardOrder.test.tsx tests the requests.
test("a team board card is draggable and has the reorder controls", async () => {
  stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard();
  await screen.findByText("T-1");
  for (const item of screen.getAllByRole("listitem")) {
    expect(item.getAttribute("draggable")).toBe("true");
  }
  expect(screen.getByRole("group", { name: "Reorder T-1" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Move T-1 down" })).toBeTruthy();
});

// KX-11: Sort by reads the team route and stays in the page address.
test("Sort by reads the team board in the chosen order and keeps it in the address", async () => {
  const sorted = `GET ${BASE}?done=recent&sort=title&dir=asc`;
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(CARDS)), [sorted]: () => json(teamBoard(CARDS)) });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.change(screen.getByLabelText("Sort by"), { target: { value: "title" } });
  await waitFor(() => expect(callsTo(fetchMock, sorted)).toHaveLength(1));
  expect(window.location.search).toBe("?sort=title&dir=asc");
});

// KX-05: the Done window works as on the project board.
test("Show older Done reads the team board with done=all", async () => {
  const done = [teamCard(5, "done")];
  const all = `GET ${BASE}?done=all`;
  const fetchMock = stubApi({ [BOARD]: () => json(teamBoard(done)), [all]: () => json(teamBoard(done)) });
  renderTeamBoard();
  fireEvent.click(await screen.findByRole("button", { name: "Show older Done" }));
  await waitFor(() => expect(callsTo(fetchMock, all)).toHaveLength(1));
});

// KX-03, DEC-44.9: the project and origin filters, and the note on operational work.
test("the project filter reads the team project choices, explains that it excludes operational work", async () => {
  const filtered = `GET ${BASE}?done=recent&project=${KIOSK.id}`;
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [KIOSK, WEBSITE] }),
    [PEOPLE]: () => peoplePage([ADA]),
    [filtered]: () => json(teamBoard([CARDS[2]])),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  const projects = await screen.findByRole("group", { name: "Project" });
  expect(within(projects).getAllByRole("checkbox").map((box) => box.parentElement?.textContent?.trim())).toEqual([
    "Kiosk rollout (P-8)",
    "Website relaunch (P-7)",
  ]);
  expect(screen.queryByRole("group", { name: "Responsible team" })).toBeNull();
  fireEvent.click(within(projects).getByRole("checkbox", { name: "Kiosk rollout (P-8)" }));
  await waitFor(() => expect(callsTo(fetchMock, filtered)).toHaveLength(1));
  expect(window.location.search).toBe(`?project=${KIOSK.id}`);
  expect(screen.getByText("Filters: project Kiosk rollout.")).toBeTruthy();
  expect(screen.getByText(/A project filter shows project work only\. Operational work is not shown/)).toBeTruthy();
  expect(callsTo(fetchMock, `GET /api/v1/teams?limit=200`)).toHaveLength(0);
});

test("the origin filter goes to the request and the address, and the text only to the request", async () => {
  const operational = `GET ${BASE}?done=recent&origin=operational`;
  const withText = `GET ${BASE}?done=recent&origin=operational&q=docs`;
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [operational]: () => json(teamBoard([CARDS[1]])),
    [withText]: () => json(teamBoard([])),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  fireEvent.change(await screen.findByLabelText("Origin"), { target: { value: "operational" } });
  await waitFor(() => expect(callsTo(fetchMock, operational)).toHaveLength(1));
  expect(window.location.search).toBe("?origin=operational");
  expect(screen.getByText("Filters: operational work only.")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Title or ID"), { target: { value: "docs" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await waitFor(() => expect(callsTo(fetchMock, withText)).toHaveLength(1));
  expect(window.location.search).toBe("?origin=operational");
});

// KX-07: the page address gives the filters and the sort on the first load. Adversarial: a team
// key, a bad origin and a malformed project ID are dropped, and never reach the API.
test("the address gives the team board filters and sort, and bad values are dropped", async () => {
  window.history.replaceState(
    null,
    "",
    `/teams/${TEAM_ID}?sort=task_id&dir=desc&project=${WEBSITE.id}&project=bad&team=${PLATFORM.id}&origin=everything`,
  );
  const read = `GET ${BASE}?done=recent&sort=task_id&dir=desc&project=${WEBSITE.id}`;
  const fetchMock = stubApi({
    [read]: () => json(teamBoard([CARDS[0]])),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  expect(callsTo(fetchMock, read)).toHaveLength(1);
  // The controls open at once, so the summary names the project.
  expect(await screen.findByText("Filters: project Website relaunch.")).toBeTruthy();
});

// KX-07: a card opens the task with the team board return state. The board entry gets it too.
test("a card link carries the team board return state with the sort and filter keys", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?origin=project`);
  stubApi({ [`GET ${BASE}?done=recent&origin=project`]: () => json(teamBoard([CARDS[0]])) });
  const { navigate } = renderTeamBoard();
  fireEvent.click(await screen.findByRole("link", { name: "Task 1" }));
  // Packet 079 (KX-07 usable position): the state also holds the random key of the board visit.
  const state = { teamId: TEAM_ID, query: "origin=project", position: expect.stringMatching(/^[a-z]{20}$/) };
  expect(navigate).toHaveBeenCalledWith(`/tasks/${CARDS[0].id}`, state);
  expect(window.history.state).toEqual(state);
});

// KX-09: the phone layout of the project board, with the choice stored under the team key.
test("a narrow viewport shows the column selector and stores the choice for this team board", async () => {
  stubViewport(true);
  stubApi({ [BOARD]: () => json(teamBoard(CARDS)) });
  renderTeamBoard();
  fireEvent.change(await screen.findByLabelText("Column"), { target: { value: "blocked" } });
  expect(await screen.findByRole("region", { name: "Blocked (1)" })).toBeTruthy();
  expect(screen.queryByRole("region", { name: "To Do (2)" })).toBeNull();
  const stored = JSON.parse(window.sessionStorage.getItem(`pm.board-column.team:${TEAM_ID}`) ?? "null");
  expect(stored).toEqual({ account: CONTRIBUTOR.id, column: "blocked" });
  expect(window.sessionStorage.getItem(`pm.board-column.${TEAM_ID}`)).toBeNull();
});

// Packet 081 (I3-05, AT-83): the team board subscribes to its own team-board topic. The project
// board, as a control, still subscribes to its own topic.
test("the team board subscribes to its team-board topic, and the project board to its own", async () => {
  const subscribe = vi.fn(() => ({ confirmed: false, close: vi.fn(), renew: vi.fn() }));
  const client = { subscribe, onChange: () => () => undefined, state: "open" } as unknown as LiveClient;
  stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [`GET /api/v1/projects/${PROJECT_ID}/board?done=recent`]: () => json(board([card(1, "todo")])),
  });
  const { unmount } = render(
    <LiveContext.Provider value={client}>
      <TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByText("T-3");
  expect(subscribe).toHaveBeenCalledWith(`team-board:${TEAM_ID}`, expect.anything());
  expect(subscribe).toHaveBeenCalledTimes(1);
  unmount();
  render(
    <LiveContext.Provider value={client}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByText("T-1");
  expect(subscribe).toHaveBeenCalledWith(`project-board:${PROJECT_ID}`, expect.anything());
});

// Round 2 (AC-29, KX-03): a revoked project leaves the cards, the choices and the summary. A
// chosen project that the reloaded choices do not hold leaves the filter.
test("a revoke, then Refresh: the project name goes from the cards, the choices and the summary", async () => {
  let revoked = false;
  const filtered = `GET ${BASE}?done=recent&project=${KIOSK.id}`;
  const fetchMock = stubApi({
    [BOARD]: () => json(teamBoard(revoked ? CARDS.slice(0, 2) : CARDS)),
    [PROJECTS]: () => json({ items: revoked ? [WEBSITE] : [KIOSK, WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [filtered]: () => (revoked ? json({ type: "invalid_reference" }, 422) : json(teamBoard([CARDS[2]]))),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  fireEvent.click(await screen.findByRole("checkbox", { name: "Kiosk rollout (P-8)" }));
  expect(await screen.findByText("Filters: project Kiosk rollout.")).toBeTruthy();
  revoked = true;
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByText("No filters.")).toBeTruthy();
  await screen.findByText("T-1");
  expect(screen.queryByText(/Kiosk rollout/)).toBeNull();
  expect(screen.getByRole("checkbox", { name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(window.location.search).toBe("");
  expect(callsTo(fetchMock, PROJECTS).length).toBeGreaterThanOrEqual(2);
});

test("a revoke, then Refresh with no project chosen: the project leaves the choices", async () => {
  let revoked = false;
  stubApi({
    [BOARD]: () => json(teamBoard(revoked ? CARDS.slice(0, 2) : CARDS)),
    [PROJECTS]: () => json({ items: revoked ? [WEBSITE] : [KIOSK, WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  await screen.findByText("T-3");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await screen.findByRole("checkbox", { name: "Kiosk rollout (P-8)" });
  revoked = true;
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(screen.queryByRole("checkbox", { name: "Kiosk rollout (P-8)" })).toBeNull());
  expect(screen.queryByText(/Kiosk rollout/)).toBeNull();
});

// Round 2 (generalising check): a chosen person who is no people choice leaves the filter.
test("a chosen person that the people choices do not hold leaves the filter", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?assignment=people&assignee=${ADA.id}`);
  stubApi({
    [`GET ${BASE}?done=recent&assignment=people&assignee=${ADA.id}`]: () => json({ type: "invalid_reference" }, 422),
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  expect(await screen.findByText("No filters.")).toBeTruthy();
  await screen.findByText("T-1");
  expect(window.location.search).toBe("");
});

// Round 2 (AT-41): a team board filter read that answers 404 clears the board.
test.each([
  ["project choices", PROJECTS],
  ["people choices", PEOPLE],
])("AT-41: a 404 on the %s clears the board with the not-found message", async (_name, route) => {
  stubApi({
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [route]: () => json({ type: "not_found" }, 404),
  });
  renderTeamBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  expect(await screen.findByText("This team board was not found.")).toBeTruthy();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
  expect(screen.queryByText(/Website relaunch/)).toBeNull();
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
});

// Round 3 (finding 2): a window focus reloads the choices with the cards. A revoked project
// leaves the choices, also with no project chosen.
test("a revoke, then a window focus: the project name goes from the choices", async () => {
  let revoked = false;
  stubApi({
    [BOARD]: () => json(teamBoard(revoked ? CARDS.slice(0, 2) : CARDS)),
    [PROJECTS]: () => json({ items: revoked ? [WEBSITE] : [KIOSK, WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  await screen.findByText("T-3");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  await screen.findByRole("checkbox", { name: "Kiosk rollout (P-8)" });
  revoked = true;
  fireEvent.focus(window);
  await waitFor(() => expect(screen.queryByRole("checkbox", { name: "Kiosk rollout (P-8)" })).toBeNull());
  expect(screen.queryByText(/Kiosk rollout/)).toBeNull();
  expect(screen.getByText("No filters.")).toBeTruthy();
});

// Round 3 (finding 3): Load more with a revoked project filter. The refusal is not retried with
// the same filter. The board drops the old cards, the choice and the filter, and loads again.
test("Load more with a revoked project filter drops the cards, the choice and the filter", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?project=${KIOSK.id}`);
  let revoked = false;
  const first = board([teamCard(3, "todo", KIOSK)], { todo: 60 }, { todo: "c1" });
  const more = `GET ${BASE}/columns/todo?done=recent&project=${KIOSK.id}&cursor=c1`;
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&project=${KIOSK.id}`]: () =>
      revoked ? json({ type: "invalid_reference" }, 422) : json({ team: PLATFORM, columns: first.columns, done_window: first.done_window }),
    [more]: () => json({ type: "invalid_reference" }, 422),
    [BOARD]: () => json(teamBoard(CARDS.slice(0, 2))),
    [PROJECTS]: () => json({ items: revoked ? [WEBSITE] : [KIOSK, WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  expect(await screen.findByText("Filters: project Kiosk rollout.")).toBeTruthy();
  revoked = true;
  fireEvent.click(screen.getByRole("button", { name: "Load more in To Do" }));
  expect(await screen.findByText("No filters.")).toBeTruthy();
  await screen.findByText("T-1");
  expect(screen.queryByText(/Kiosk rollout/)).toBeNull();
  expect(screen.queryByText("T-3")).toBeNull();
  expect(window.location.search).toBe("");
  expect(callsTo(fetchMock, more)).toHaveLength(1);
});

// Round 3 (finding 4): the API accepts a readable project with no task on this team board. The
// first choices answer does not list it, and that alone removes nothing.
test("a readable project with no team card stays in the filter, the address and the summary", async () => {
  const PILOT = "0190a000-0000-7000-8000-000000000009";
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?project=${PILOT}`);
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&project=${PILOT}`]: () => json(teamBoard([])),
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  expect(await screen.findByText("Filters: project a project with no task on this board.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, PROJECTS)).toHaveLength(1));
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, PROJECTS)).toHaveLength(2));
  expect(window.location.search).toBe(`?project=${PILOT}`);
  expect(screen.queryByText("T-1")).toBeNull();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(0);
});

test("an accepted person filter stays when the first people answer does not list the person", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?assignment=people&assignee=${ADA.id}`);
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&assignment=people&assignee=${ADA.id}`]: () => json(teamBoard([])),
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
  });
  renderTeamBoard();
  await waitFor(() => expect(callsTo(fetchMock, PEOPLE)).toHaveLength(1));
  await screen.findByText("Filters: assigned to Unknown person.");
  expect(window.location.search).toBe(`?assignment=people&assignee=${ADA.id}`);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(0);
});

// Round 4 (finding 3, AC5, AC15): a refusal names no value. The person, who is no people choice,
// leaves. The project, which no answer listed, is checked with the project read: a readable project
// with no task on this board stays.
test.each([
  ["readable", () => json({ ...WEBSITE, id: "0190a000-0000-7000-8000-000000000009" }), true],
  ["denied", () => json({ type: "not_found" }, 404), false],
])("a refusal with a person and a %s project with no card here", async (_name, read, stays) => {
  const PILOT = "0190a000-0000-7000-8000-000000000009";
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?assignment=people&assignee=${ADA.id}&project=${PILOT}`);
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&assignment=people&assignee=${ADA.id}&project=${PILOT}`]: () =>
      json({ type: "invalid_reference" }, 422),
    [`GET ${BASE}?done=recent&project=${PILOT}`]: () =>
      stays ? json(teamBoard([])) : json({ type: "invalid_reference" }, 422),
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [`GET /api/v1/projects/${PILOT}`]: read,
  });
  renderTeamBoard();
  if (stays) {
    expect(await screen.findByText("Filters: project a project with no task on this board.")).toBeTruthy();
    await waitFor(() => expect(window.location.search).toBe(`?project=${PILOT}`));
    expect(screen.queryByText("T-1")).toBeNull();
    expect(callsTo(fetchMock, BOARD)).toHaveLength(0);
  } else {
    expect(await screen.findByText("No filters.")).toBeTruthy();
    await screen.findByText("T-1");
    expect(window.location.search).toBe("");
  }
  expect(callsTo(fetchMock, `GET /api/v1/projects/${PILOT}`)).toHaveLength(1);
});

// Round 5 (finding 4, AC15): a project read that fails with 503 says nothing about the project.
// The filter stays, the read runs once, and Refresh stays available. Refresh allows one more read.
test("a failed project check runs once, keeps the filter, and runs again only after Refresh", async () => {
  const PILOT = "0190a000-0000-7000-8000-000000000009";
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?project=${PILOT}`);
  const read = `GET /api/v1/projects/${PILOT}`;
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&project=${PILOT}`]: () => json({ type: "invalid_reference" }, 422),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [read]: () => json({}, 503),
  });
  renderTeamBoard();
  await waitFor(() => expect(callsTo(fetchMock, read)).toHaveLength(1));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(callsTo(fetchMock, read)).toHaveLength(1);
  expect(window.location.search).toBe(`?project=${PILOT}`);
  expect(screen.getByText("Filters: project a project with no task on this board.")).toBeTruthy();
  const refresh = screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement;
  await waitFor(() => expect(refresh.disabled).toBe(false));
  expect(refresh.getAttribute("aria-disabled")).toBeNull();
  fireEvent.click(refresh);
  await waitFor(() => expect(callsTo(fetchMock, read)).toHaveLength(2));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(callsTo(fetchMock, read)).toHaveLength(2);
  expect(window.location.search).toBe(`?project=${PILOT}`);
});

// Round 6 (finding 3, AC15): each refusal checks the unlisted project again. The first refusal
// finds it readable. After a grant loss, the second refusal finds it gone, and the board recovers.
test("a second refusal checks a readable project again, and a lost project leaves the filter", async () => {
  const PILOT = "0190a000-0000-7000-8000-000000000009";
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?project=${PILOT}`);
  const read = `GET /api/v1/projects/${PILOT}`;
  let reads = 0;
  const fetchMock = stubApi({
    [`GET ${BASE}?done=recent&project=${PILOT}`]: () => json({ type: "invalid_reference" }, 422),
    [BOARD]: () => json(teamBoard(CARDS)),
    [PROJECTS]: () => json({ items: [WEBSITE] }),
    [PEOPLE]: () => peoplePage([]),
    [read]: () => (++reads === 1 ? json({ ...WEBSITE, id: PILOT }) : json({ type: "not_found" }, 404)),
  });
  renderTeamBoard();
  await waitFor(() => expect(callsTo(fetchMock, read)).toHaveLength(1));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(window.location.search).toBe(`?project=${PILOT}`);
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByText("No filters.")).toBeTruthy();
  await screen.findByText("T-1");
  expect(window.location.search).toBe("");
  expect(callsTo(fetchMock, read)).toHaveLength(2);
});
