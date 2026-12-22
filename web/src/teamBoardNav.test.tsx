// Packet 076 AC1, AC2, AC5, AC7: the team board routes, the navigation, the team board filters in
// the page address and the return from the task page to the team board (KX-03, KX-07, AC-18).
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import {
  NO_FILTERS,
  apiFilterQuery,
  filterQuery,
  filterSummary,
  isFiltered,
  pageQuery,
  parseFilters,
} from "./boardFilters";
import { MANUAL_ORDER } from "./boardSort";
import { parseRoute, teamBoardPath, teamBoardReturn } from "./route";
import { TaskDetail } from "./TaskDetail";
import { TeamBoardList } from "./TeamBoardList";
import { ADMIN, CONTRIBUTOR, DATA, PLATFORM, PROJECT_ID, VIEWER, board, callsTo, card, deferred, json, peoplePage, stubApi } from "./testSupport";

const A = "0190d000-0000-7000-8000-00000000000a";
const B = "0190d000-0000-7000-8000-00000000000b";
const TEAM_BOARDS = "GET /api/v1/team-boards";
const TASK_ID = "0190c000-0000-7000-8000-000000000012";

beforeEach(() => {
  window.history.replaceState(null, "", "/");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("the team board addresses", () => {
  expect(parseRoute("/teams")).toEqual({ name: "team-boards" });
  expect(parseRoute("/teams/")).toEqual({ name: "team-boards" });
  expect(parseRoute(`/teams/${PLATFORM.id.toUpperCase()}`)).toEqual({ name: "team-board", teamId: PLATFORM.id });
  expect(teamBoardPath(PLATFORM.id)).toBe(`/teams/${PLATFORM.id}`);
});

// Adversarial: only a UUID opens a team board. The admin team page keeps its own address.
test.each(["/teams/not-a-uuid", "/teams/../admin", `/teams/${PLATFORM.id}/board`])("%s is not a team board", (path) => {
  expect(parseRoute(path)).toEqual({ name: "not-found" });
});

test("the admin team page is not a team board", () => {
  expect(parseRoute(`/admin/teams/${PLATFORM.id}`)).toEqual({ name: "admin-team", teamId: PLATFORM.id });
});

// KX-03: a team board reads the projects and the origin from the address, never a team.
test("a team board address gives the projects and the origin, unique, sorted and in lower case", () => {
  const search = `?project=${B}&project=${A.toUpperCase()}&project=${B}&origin=operational&team=${A}`;
  expect(parseFilters(search, "team")).toEqual({
    ...NO_FILTERS,
    projects: [A, B],
    origin: "operational",
  });
});

// Adversarial: a project board ignores the team board keys, so its filters stay as they were.
test("a project board address ignores the project and origin keys", () => {
  expect(parseFilters(`?project=${A}&origin=project`)).toEqual(NO_FILTERS);
});

test.each([
  ["?origin=everything", { ...NO_FILTERS, projects: [] }],
  ["?project=../../api&project=1", { ...NO_FILTERS, projects: [] }],
])("adversarial: the team board address %s drops the bad values", (search, expected) => {
  expect(parseFilters(search, "team")).toEqual(expected);
});

test("the team board filters go to the address and the API, the text to the API only", () => {
  const filters = { ...NO_FILTERS, text: " docs ", projects: [A], origin: "project" as const };
  expect(filterQuery(filters)).toBe(`project=${A}&origin=project`);
  expect(pageQuery({ sort: "title", dir: "asc" }, filters)).toBe(`sort=title&dir=asc&project=${A}&origin=project`);
  expect(apiFilterQuery(filters)).toBe(`project=${A}&origin=project&q=docs`);
  expect(isFiltered({ ...NO_FILTERS, origin: "operational" })).toBe(true);
  expect(pageQuery(MANUAL_ORDER, { ...NO_FILTERS, projects: [] })).toBe("");
});

test("the summary names the projects and the origin", () => {
  const filters = { ...NO_FILTERS, projects: [A, B], origin: "project" as const };
  expect(filterSummary(filters, null, null)).toBe("Filters: project 2 projects, project work only.");
  expect(filterSummary(filters, null, null, [{ id: A, name: "Kiosk rollout" }])).toBe(
    "Filters: project Kiosk rollout or a project with no task on this board, project work only.",
  );
});

test("the team board return state is read from the history entry", () => {
  window.history.replaceState({ teamId: PLATFORM.id, query: "origin=project" }, "", "/tasks/x");
  expect(teamBoardReturn()).toEqual({ teamId: PLATFORM.id, query: "origin=project" });
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", "/tasks/x");
  expect(teamBoardReturn()).toBeNull();
});

// KX-07: Back to board returns to the team board that opened the task, with cleaned keys.
test.each([
  [{ teamId: PLATFORM.id, query: `origin=operational&project=${A}&sort=title&q=secret` }, `sort=title&dir=asc&project=${A}&origin=operational`],
  [{ teamId: PLATFORM.id, query: "team=x&origin=bad" }, ""],
])("Back to board with the team board state %j", async (state, query) => {
  window.history.replaceState(state, "", `/tasks/${TASK_ID}`);
  stubTask();
  const navigate = vi.fn();
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={navigate} onSignedOut={vi.fn()} />);
  const link = await screen.findByRole("link", { name: "Back to board" });
  const href = query === "" ? `/teams/${PLATFORM.id}` : `/teams/${PLATFORM.id}?${query}`;
  expect(link.getAttribute("href")).toBe(href);
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(href, { teamId: PLATFORM.id, query });
});

// Adversarial: a team board state with a team ID that is not a UUID gives the project board link.
test("a team board state with a bad team ID gives the board of the task project", async () => {
  window.history.replaceState({ teamId: "../admin", query: "" }, "", `/tasks/${TASK_ID}`);
  stubTask();
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  const link = await screen.findByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}`);
});

function stubTask() {
  const task = {
    id: TASK_ID,
    display_id: "T-12",
    title: "Write docs",
    description: null,
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: null,
  };
  return stubApi({
    [`GET /api/v1/tasks/${TASK_ID}`]: () => json(task),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () =>
      json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ["GET /api/v1/teams?limit=200"]: () => json({ items: [], total: 0, next_cursor: null }),
  });
}

// AC-18: the list holds the team boards that the API names. Each one opens its board.
test("the team board list links each team board", async () => {
  const fetchMock = stubApi({ [TEAM_BOARDS]: () => json({ items: [DATA, PLATFORM] }) });
  const navigate = vi.fn();
  render(<TeamBoardList navigate={navigate} onSignedOut={vi.fn()} />);
  expect(await screen.findByRole("heading", { name: "Team boards" })).toBeTruthy();
  const links = await screen.findAllByRole("link");
  expect(links.map((link) => [link.textContent, link.getAttribute("href")])).toEqual([
    ["Data", `/teams/${DATA.id}`],
    ["Platform", `/teams/${PLATFORM.id}`],
  ]);
  fireEvent.click(links[1]);
  expect(navigate).toHaveBeenCalledWith(`/teams/${PLATFORM.id}`);
  expect(callsTo(fetchMock, TEAM_BOARDS)[0][1]?.headers).toMatchObject({ "X-PM-Interaction": "user" });
});

test("an empty team board list says so, and a failed list says to refresh", async () => {
  let fail = false;
  stubApi({ [TEAM_BOARDS]: () => (fail ? json({}, 500) : json({ items: [] })) });
  render(<TeamBoardList navigate={vi.fn()} onSignedOut={vi.fn()} />);
  expect(await screen.findByText("You have no team boards.")).toBeTruthy();
  fail = true;
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByRole("alert")).toHaveProperty(
    "textContent",
    "The team boards could not be loaded. Try Refresh.",
  );
});

// AC-18, AC-02: a Contributor gets the Team boards link and the board. A Portfolio viewer gets no
// link, and the board address shows the not-found message of the API answer.
test("a Contributor opens a team board from the Team boards link", async () => {
  window.history.replaceState(null, "", "/projects");
  const { columns, done_window } = board([]);
  stubApi({
    "GET /api/v1/me": () => json(CONTRIBUTOR),
    "GET /api/v1/projects?limit=200": () => json({ items: [], total: 0, next_cursor: null }),
    [TEAM_BOARDS]: () => json({ items: [PLATFORM] }),
    [`GET /api/v1/teams/${PLATFORM.id}/board?done=recent`]: () => json({ team: PLATFORM, columns, done_window }),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("link", { name: "Team boards" }));
  fireEvent.click(await screen.findByRole("link", { name: "Platform" }));
  expect(await screen.findByRole("heading", { level: 2, name: "Platform team board" })).toBeTruthy();
  expect(window.location.pathname).toBe(`/teams/${PLATFORM.id}`);
});

test("AT-41: a Portfolio viewer gets no Team boards link and a team board address is not found", async () => {
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}`);
  const fetchMock = stubApi({
    "GET /api/v1/me": () => json(VIEWER),
    [`GET /api/v1/teams/${PLATFORM.id}/board?done=recent`]: () => json({ type: "not_found" }, 404),
  });
  render(<App />);
  expect(await screen.findByText("This team board was not found.")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Team boards" })).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, TEAM_BOARDS)).toHaveLength(0));
});

// Round 2 (AC-02, AC-29, PM-50 A): the /me re-check confirms a downgrade to Portfolio viewer while a
// team board is open. The board, its cards and its filter choices go at once, before the board's
// own reload answers, and no team board request goes out after the answer.
test("a downgrade while a team board is open removes the team name, the cards and the choices", async () => {
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}`);
  const recheck = deferred();
  const reload = deferred();
  let meReads = 0;
  let boardReads = 0;
  const base = `/api/v1/teams/${PLATFORM.id}/board`;
  const { columns, done_window } = board([{ ...card(1, "todo"), project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" } }]);
  const fetchMock = stubApi({
    "GET /api/v1/me": () => (++meReads === 1 ? json(CONTRIBUTOR) : recheck.promise),
    [`GET ${base}?done=recent`]: () => (++boardReads === 1 ? json({ team: PLATFORM, columns, done_window }) : reload.promise),
    [`GET ${base}/projects`]: () => json({ items: [{ id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" }] }),
    [`GET ${base}/people?limit=200`]: () => peoplePage([]),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
  expect(await screen.findByRole("checkbox", { name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Platform team board" })).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(meReads).toBe(2));
  await act(async () => recheck.resolve(json(VIEWER)));
  expect(await screen.findByText("This team board was not found.")).toBeTruthy();
  expect(screen.queryByText(/Platform/)).toBeNull();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText(/Website relaunch/)).toBeNull();
  expect(screen.queryByRole("link", { name: "Team boards" })).toBeNull();
  const sent = fetchMock.mock.calls.length;
  await act(async () => reload.resolve(json({ team: PLATFORM, columns, done_window })));
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(screen.queryByText(/Platform/)).toBeNull();
  const later = fetchMock.mock.calls.slice(sent).map(([input]) => String(input));
  expect(later.filter((path) => path.startsWith(base))).toEqual([]);
});

test("a downgrade while the team board list is open removes the team names", async () => {
  window.history.replaceState(null, "", "/teams");
  const recheck = deferred();
  let meReads = 0;
  stubApi({
    "GET /api/v1/me": () => (++meReads === 1 ? json(CONTRIBUTOR) : recheck.promise),
    [TEAM_BOARDS]: () => json({ items: [DATA, PLATFORM] }),
  });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Platform" })).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(meReads).toBe(2));
  await act(async () => recheck.resolve(json(VIEWER)));
  expect(await screen.findByText("You have no team boards.")).toBeTruthy();
  expect(screen.queryByText("Platform")).toBeNull();
  expect(screen.queryByText("Data")).toBeNull();
});

// Round 3 (AC-18, AC-29): a confirmed downgrade from administrator to Contributor remounts the team
// board. The names, cards and choices of the administrator answers go, and the late answers of the
// old role change nothing. The new mount reads the board again as a Contributor.
test("an administrator-to-Contributor downgrade drops the old answers of an open team board", async () => {
  window.history.replaceState(null, "", `/teams/${DATA.id}`);
  const recheck = deferred();
  const lateBoard = deferred();
  const lateChoices = deferred();
  let meReads = 0;
  let boardReads = 0;
  let choiceReads = 0;
  const base = `/api/v1/teams/${DATA.id}/board`;
  const secret = { id: PROJECT_ID, display_id: "P-7", name: "Secret pipeline" };
  const adminBoard = () => {
    const { columns, done_window } = board([{ ...card(1, "todo"), project: secret }]);
    return json({ team: DATA, columns, done_window });
  };
  stubApi({
    "GET /api/v1/me": () => (++meReads === 1 ? json(ADMIN) : recheck.promise),
    [`GET ${base}?done=recent`]: () => {
      boardReads += 1;
      if (boardReads === 1) {
        return adminBoard();
      }
      return boardReads === 2 ? lateBoard.promise : json({ type: "not_found" }, 404);
    },
    [`GET ${base}/projects`]: () => (++choiceReads === 1 ? json({ items: [secret] }) : lateChoices.promise),
    [`GET ${base}/people?limit=200`]: () => peoplePage([]),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
  expect(await screen.findByRole("checkbox", { name: "Secret pipeline (P-7)" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Data team board" })).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(meReads).toBe(2));
  await waitFor(() => expect(boardReads).toBe(2));
  await act(async () => recheck.resolve(json(CONTRIBUTOR)));
  expect(await screen.findByText("This team board was not found.")).toBeTruthy();
  expect(boardReads).toBe(3);
  await act(async () => {
    lateBoard.resolve(adminBoard());
    lateChoices.resolve(json({ items: [secret] }));
  });
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(screen.getByText("This team board was not found.")).toBeTruthy();
  expect(screen.queryByText(/Secret pipeline/)).toBeNull();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByRole("heading", { name: "Data team board" })).toBeNull();
});

test("an administrator-to-Contributor downgrade reads the team board list again", async () => {
  window.history.replaceState(null, "", "/teams");
  const recheck = deferred();
  let meReads = 0;
  const lateList = deferred();
  let lists = 0;
  stubApi({
    "GET /api/v1/me": () => (++meReads === 1 ? json(ADMIN) : recheck.promise),
    [TEAM_BOARDS]: () => {
      lists += 1;
      if (lists === 2) {
        return lateList.promise; // the focus reload of the old role, still pending at the change
      }
      return json({ items: lists === 1 ? [DATA, PLATFORM] : [PLATFORM] });
    },
  });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Data" })).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(meReads).toBe(2));
  await act(async () => recheck.resolve(json(CONTRIBUTOR)));
  await waitFor(() => expect(screen.queryByRole("link", { name: "Data" })).toBeNull());
  expect(screen.getByRole("link", { name: "Platform" })).toBeTruthy();
  await act(async () => lateList.resolve(json({ items: [DATA, PLATFORM] })));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(screen.queryByRole("link", { name: "Data" })).toBeNull();
});

// Round 5 (AC-02, AT-41): after a same-session downgrade, the task read answers 404. The page then
// shows the neutral link, with no team ID and no filter ID of the history state.
test("a denied task read shows no team board link and no filter IDs", async () => {
  const state = { teamId: PLATFORM.id, query: `project=${A}&origin=project&assignment=people&assignee=${B}` };
  window.history.replaceState(state, "", `/tasks/${TASK_ID}`);
  stubApi({
    [`GET /api/v1/tasks/${TASK_ID}`]: () => json({ type: "not_found" }, 404),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ type: "not_found" }, 404),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ type: "not_found" }, 404),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json({ type: "not_found" }, 404),
    ["GET /api/v1/teams?limit=200"]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<TaskDetail taskId={TASK_ID} me={VIEWER} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  expect(await screen.findByText("This task was not found.")).toBeTruthy();
  const hrefs = screen.getAllByRole("link").map((link) => link.getAttribute("href") ?? "");
  expect(hrefs).toEqual(["/projects"]);
  expect(hrefs.some((href) => href.includes(PLATFORM.id) || href.includes(A) || href.includes(B))).toBe(false);
  expect(screen.queryByRole("link", { name: "Back to board" })).toBeNull();
});

// Round 6 (finding 2, AC-02): the team board link needs a role that opens team boards and an ok
// newest task answer. (b): an ok read, then a 403 reload that keeps the task on the page.
test("a 403 reload after an ok read shows no team board link and no filter IDs", async () => {
  const state = { teamId: PLATFORM.id, query: `project=${A}&assignment=people&assignee=${B}` };
  window.history.replaceState(state, "", `/tasks/${TASK_ID}`);
  let denied = false;
  const task = stubTaskBody();
  stubApi({
    [`GET /api/v1/tasks/${TASK_ID}`]: () => (denied ? json({ type: "forbidden" }, 403) : json(task)),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ["GET /api/v1/teams?limit=200"]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  const link = await screen.findByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toContain(`/teams/${PLATFORM.id}`);
  denied = true;
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(screen.queryByRole("link", { name: "Back to board" })).toBeNull());
  expect(screen.getByRole("heading", { level: 2, name: "Write docs (T-12)" })).toBeTruthy();
  const hrefs = screen.getAllByRole("link").map((item) => item.getAttribute("href") ?? "");
  expect(hrefs.some((href) => href.includes(PLATFORM.id) || href.includes(A) || href.includes(B))).toBe(false);
});

// (a): /me confirms a Portfolio viewer while the task reload is still pending. The earlier ok
// answer stays on the page, but the role cannot open team boards, so the link goes.
test("a downgrade to Portfolio viewer with the task reload pending shows no team board link", async () => {
  window.history.replaceState({ teamId: PLATFORM.id, query: `project=${A}` }, "", `/tasks/${TASK_ID}`);
  const recheck = deferred();
  const heldTask = deferred();
  let meReads = 0;
  let taskReads = 0;
  const task = stubTaskBody();
  stubApi({
    "GET /api/v1/me": () => (++meReads === 1 ? json(CONTRIBUTOR) : recheck.promise),
    [`GET /api/v1/tasks/${TASK_ID}`]: () => (++taskReads === 1 ? json(task) : heldTask.promise),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ["GET /api/v1/teams?limit=200"]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  const link = await screen.findByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toContain(`/teams/${PLATFORM.id}`);
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(meReads).toBe(2));
  await waitFor(() => expect(taskReads).toBe(2));
  await act(async () => recheck.resolve(json(VIEWER)));
  await waitFor(() => expect(screen.queryByRole("link", { name: "Back to board" })).toBeNull());
  const hrefs = screen.getAllByRole("link").map((item) => item.getAttribute("href") ?? "");
  expect(hrefs.some((href) => href.includes(`/teams/${PLATFORM.id}`) || href.includes(A))).toBe(false);
});

function stubTaskBody() {
  return {
    id: TASK_ID,
    display_id: "T-12",
    title: "Write docs",
    description: null,
    status: "todo",
    archived: false,
    project: null,
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: null,
  };
}

// Packet 073 round 6 (AC4, DEC-48): the team board list passes the reason of its own 401 answer to
// the App, as every other screen does, so a kept `session_changed` answer reads /me again.
test.each(["session_changed", "unauthenticated"])("a %s answer of the team board list gives its reason", async (reason) => {
  stubApi({ [TEAM_BOARDS]: () => json({ type: reason, status: 401 }, 401) });
  const onSignedOut = vi.fn();
  render(<TeamBoardList navigate={() => undefined} onSignedOut={onSignedOut} />);
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledWith(reason));
  expect(screen.queryByRole("alert")).toBeNull();
});
