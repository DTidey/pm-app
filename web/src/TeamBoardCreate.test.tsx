// Packet 076 AC9-AC11: Create task on a team board (KX-06, AC-06, AC-17, DEC-52.11). The form
// preselects the team and requires a Project or Operational choice. The created task shows on the
// team board of its responsible team.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board, TeamBoard } from "./Board";
import type { TaskCard, TeamBoard as TeamBoardData } from "./boardApi";
import {
  CONTRIBUTOR,
  DATA,
  type Handler,
  PEOPLE_READ,
  PLATFORM,
  PROJECT_ID,
  PROJECT_READ,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  json,
  peoplePage,
  projectSummary,
  stubApi,
} from "./testSupport";

const TEAM_ID = PLATFORM.id;
const BOARD = `GET /api/v1/teams/${TEAM_ID}/board?done=recent`;
const TEAMS = "GET /api/v1/teams?limit=200";
const PROJECT_LIST = "GET /api/v1/projects?limit=200";
const TEAM_BOARDS = "GET /api/v1/team-boards";
const TEAM_PEOPLE = `GET /api/v1/teams/${TEAM_ID}/board/people?limit=200`;
const CREATE = "POST /api/v1/tasks";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch", lifecycle_status: "active" };
const KIOSK = {
  id: "0190a000-0000-7000-8000-000000000002",
  display_id: "P-8",
  name: "Kiosk rollout",
  lifecycle_status: "completed",
};
const LEGACY = { id: "0190b000-0000-7000-8000-000000000003", name: "Legacy" };
const PILOT = {
  id: "0190a000-0000-7000-8000-000000000003",
  display_id: "P-9",
  name: "Pilot",
  lifecycle_status: "on_hold",
};

beforeEach(() => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function teamBoard(cards: TaskCard[]): TeamBoardData {
  const { columns, done_window } = board(cards);
  return { team: PLATFORM, columns, done_window };
}

function projectPage(items: unknown[], next_cursor: string | null = null) {
  const counts = { todo: 0, in_progress: 0, blocked: 0, done: 0 };
  return json({ items: items.map((item) => ({ task_counts: counts, ...(item as object) })), total: items.length, next_cursor });
}

function teamPage(...teams: { id: string; name: string }[]) {
  return json({ items: teams.map((team) => ({ retired: false, ...team })), total: teams.length, next_cursor: null });
}

// The reads of the team board form: the usable teams, the creatable projects and the team boards.
function routes(extra: Record<string, Handler> = {}): Record<string, Handler> {
  return {
    [BOARD]: () => json(teamBoard([])),
    [TEAMS]: () => teamPage(DATA, PLATFORM),
    [PROJECT_LIST]: () => projectPage([WEBSITE, KIOSK, PILOT]),
    [TEAM_BOARDS]: () => json({ items: [PLATFORM] }),
    [TEAM_PEOPLE]: () => peoplePage([ADA]),
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => peoplePage([]),
    ...extra,
  };
}

async function openForm() {
  render(<TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
  await waitFor(() => expect(optionsOf("Project or Operational")).toContain("Operational (no project)"));
}

function optionsOf(label: string) {
  return within(screen.getByLabelText(label)).getAllByRole("option").map((o) => o.textContent);
}

const choose = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
const submit = () => fireEvent.click(screen.getByRole("button", { name: "Create" }));

test("KX-06: the form preselects the board team and offers Operational and the open projects", async () => {
  stubApi(routes());
  await openForm();
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(TEAM_ID);
  // AC-06, LIF-01, LIF-02: a Completed project takes no new task, so it is no choice.
  expect(optionsOf("Project or Operational")).toEqual([
    "Choose a project or Operational",
    "Operational (no project)",
    "Website relaunch (P-7)",
    "Pilot (P-9)",
  ]);
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
  // DEC-52.11: the required inputs are the title, the team and this choice. No custom field.
  expect(screen.getByLabelText("Title")).toBeTruthy();
});

// Adversarial: without a project_id the server saves an operational task, so the form must stop.
test("KX-06: Create without a Project or Operational choice shows the error and sends nothing", async () => {
  const fetchMock = stubApi(routes());
  await openForm();
  choose("Title", "Draft");
  submit();
  expect(await screen.findByText("Choose a project or Operational.")).toBeTruthy();
  expect(screen.getByLabelText("Project or Operational").getAttribute("aria-invalid")).toBe("true");
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
});

test("AC-17: Operational creates a task of the board team with no project, and the board reloads", async () => {
  let cards: TaskCard[] = [];
  const created = { ...card(9, "todo"), project: null };
  const fetchMock = stubApi(
    routes({
      [BOARD]: () => json(teamBoard(cards)),
      [CREATE]: () => {
        cards = [created];
        return json({ ...created, id: created.id }, 201);
      },
    }),
  );
  await openForm();
  choose("Title", "Rota");
  choose("Project or Operational", "operational");
  expect(await screen.findByText("Origin: Operational. The task belongs to no project.")).toBeTruthy();
  expect(screen.getByText(/Only Contributor members of Platform and service administrators/)).toBeTruthy();
  // The candidates are the eligible members of the team (AC-17), from the team board route.
  await waitFor(() => expect(optionsOf("Add assignee")).toEqual(["Choose a person", "Ada Lovelace"]));
  choose("Add assignee", ADA.id);
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  submit();
  expect(await screen.findByText("Task T-9 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    title: "Rota",
    team_id: TEAM_ID,
    assignee_ids: [ADA.id],
  });
  const todo = await screen.findByRole("region", { name: "To Do (1)" });
  expect(within(todo).getByText("Operational")).toBeTruthy();
  expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(0);
});

test("AC-06: a project choice sends project_id, with the project notes and the project people", async () => {
  const fetchMock = stubApi(routes({ [CREATE]: () => json({ display_id: "T-10" }, 201) }));
  await openForm();
  choose("Title", "Banner");
  choose("Project or Operational", PROJECT_ID);
  expect(await screen.findByText(/Project: Website relaunch\. Project owner: Olive Owner\./)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, PEOPLE_READ)).toHaveLength(1));
  submit();
  expect(await screen.findByText("Task T-10 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({ title: "Banner", team_id: TEAM_ID, project_id: PROJECT_ID });
});

// Adversarial (AC-17): a team whose board the actor cannot open takes no operational work. The
// chosen Operational value drops, so nothing goes out.
test("AC-17: Operational is no choice for a team whose board the actor cannot open", async () => {
  const fetchMock = stubApi(routes());
  await openForm();
  choose("Project or Operational", "operational");
  choose("Responsible team", DATA.id);
  expect(optionsOf("Project or Operational")).not.toContain("Operational (no project)");
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
  choose("Title", "Rota");
  submit();
  expect(await screen.findByText("Choose a project or Operational.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  // Round 2: a switch back to the board team does not bring Operational back silently.
  choose("Responsible team", TEAM_ID);
  expect(optionsOf("Project or Operational")).toContain("Operational (no project)");
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
});

// Adversarial (TK-03.P, AC-17): a person chosen for operational work is not sent after a switch to
// a project whose eligible people do not hold that person.
test("a person chosen for operational work is not sent after a switch to a project without them", async () => {
  const fetchMock = stubApi(routes({ [CREATE]: () => json({ display_id: "T-11" }, 201) }));
  await openForm();
  choose("Title", "Banner");
  choose("Project or Operational", "operational");
  await waitFor(() => expect(optionsOf("Add assignee")).toContain("Ada Lovelace"));
  choose("Add assignee", ADA.id);
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  await waitFor(() => expect(screen.getByText("No assignees")).toBeTruthy());
  submit();
  expect(await screen.findByText("Task T-11 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("assignee_ids");
});

// Adversarial: a create while the people of the new project still load sends no person of the old
// operational list.
test("a create during the people read of a new project sends no person of the old list", async () => {
  const held = deferred();
  const fetchMock = stubApi(
    routes({ [PEOPLE_READ]: () => held.promise, [CREATE]: () => json({ display_id: "T-12" }, 201) }),
  );
  await openForm();
  choose("Title", "Banner");
  choose("Project or Operational", "operational");
  await waitFor(() => expect(optionsOf("Add assignee")).toContain("Ada Lovelace"));
  choose("Add assignee", ADA.id);
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  await waitFor(() => expect(callsTo(fetchMock, PEOPLE_READ)).toHaveLength(1));
  submit();
  expect(await screen.findByText("Task T-12 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("assignee_ids");
  held.resolve(peoplePage([]));
});

// Adversarial: the project choices read every page of the project list (FIX-02 scale).
test("the project choices hold the projects of every page", async () => {
  const second = `${PROJECT_LIST}&cursor=next%2Fpage`;
  stubApi(routes({ [PROJECT_LIST]: () => projectPage([WEBSITE], "next/page"), [second]: () => projectPage([PILOT]) }));
  await openForm();
  await waitFor(() => expect(optionsOf("Project or Operational")).toContain("Pilot (P-9)"));
  expect(optionsOf("Project or Operational")).toContain("Website relaunch (P-7)");
});

test("a server refusal of operational work names the team, not a project", async () => {
  stubApi(routes({ [CREATE]: () => json({ type: "forbidden" }, 403) }));
  await openForm();
  choose("Title", "Rota");
  choose("Project or Operational", "operational");
  submit();
  expect(await screen.findByText("You cannot create operational work for this team.")).toBeTruthy();
});

// The project board form keeps its fixed project. It sends no team board request.
test("the project board form has no Project or Operational choice and reads no team board list", async () => {
  const fetchMock = stubApi({
    [`GET /api/v1/projects/${PROJECT_ID}/board?done=recent`]: () => json(board([])),
    [TEAMS]: () => teamPage(PLATFORM),
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => peoplePage([]),
  });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
  await screen.findByText(/Project: Website relaunch\./);
  expect(screen.queryByLabelText("Project or Operational")).toBeNull();
  expect(callsTo(fetchMock, TEAM_BOARDS)).toHaveLength(0);
  expect(callsTo(fetchMock, PROJECT_LIST)).toHaveLength(0);
});

// Packet 076: a create can add a project to the team board, so the open filter controls load the
// project choices again. The new project is then a choice.
test("a create on the team board loads the project choices of the filter again", async () => {
  const PROJECTS = `GET /api/v1/teams/${TEAM_ID}/board/projects`;
  let choices = [] as { id: string; display_id: string; name: string }[];
  const fetchMock = stubApi(
    routes({
      [PROJECTS]: () => json({ items: choices }),
      [CREATE]: () => {
        choices = [{ id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" }];
        return json({ display_id: "T-13" }, 201);
      },
    }),
  );
  render(<TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
  await waitFor(() => expect(callsTo(fetchMock, PROJECTS)).toHaveLength(1));
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await waitFor(() => expect(optionsOf("Project or Operational")).toContain("Website relaunch (P-7)"));
  choose("Title", "Banner");
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  submit();
  expect(await screen.findByText("Task T-13 created.")).toBeTruthy();
  expect(await screen.findByRole("checkbox", { name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(callsTo(fetchMock, PROJECTS)).toHaveLength(2);
});

// Round 2 (AC-29): the chosen restricted project answers 404 after a revoke. Its option and its
// name go at once, the choice is empty, and the project list loads again.
test("a denied project read removes the project from the choices and loads the list again", async () => {
  let revoked = false;
  const fetchMock = stubApi(
    routes({
      [PROJECT_READ]: () => (revoked ? json({ type: "not_found" }, 404) : json(projectSummary("restricted"))),
      [PEOPLE_READ]: () => (revoked ? json({ type: "not_found" }, 404) : peoplePage([])),
    }),
  );
  await openForm();
  revoked = true;
  choose("Project or Operational", PROJECT_ID);
  await waitFor(() => expect(optionsOf("Project or Operational")).not.toContain("Website relaunch (P-7)"));
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
  expect(screen.queryByText(/Website relaunch/)).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_LIST)).toHaveLength(2));
  // A stale list that still names the project does not bring it back.
  expect(optionsOf("Project or Operational")).not.toContain("Website relaunch (P-7)");
});

// Round 2 (finding 4): two projects with the same notes. A switch while the create waits in the
// board queue sends nothing, so the task never goes to the other project.
test("a switch of project while the create waits in the queue sends nothing", async () => {
  const held = deferred();
  let boardReads = 0;
  const fetchMock = stubApi(
    routes({
      [BOARD]: () => (++boardReads === 2 ? held.promise : json(teamBoard([]))),
      [`GET /api/v1/projects/${PILOT.id}`]: () => json(projectSummary()),
      [`GET /api/v1/projects/${PILOT.id}/board/people?limit=200`]: () => peoplePage([]),
      [CREATE]: () => json({ display_id: "T-14" }, 201),
    }),
  );
  await openForm();
  choose("Title", "Banner");
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(boardReads).toBe(2));
  submit();
  choose("Project or Operational", PILOT.id);
  await waitFor(() => expect(callsTo(fetchMock, `GET /api/v1/projects/${PILOT.id}`)).toHaveLength(1));
  await screen.findByText(/Project: Website relaunch\./);
  held.resolve(json(teamBoard([])));
  expect(await screen.findByText("The notes changed. Read them and create again.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
});

// Round 2 (generalising check): a team that a list reload dropped is no choice when it returns.
test("a team that the team list dropped is not chosen again when the list brings it back", async () => {
  let teams = [DATA, PLATFORM];
  stubApi(routes({ [TEAMS]: () => teamPage(...teams) }));
  await openForm();
  choose("Responsible team", DATA.id);
  teams = [PLATFORM, LEGACY];
  fireEvent.focus(window);
  await waitFor(() => expect(optionsOf("Responsible team")).not.toContain("Data"));
  teams = [DATA, PLATFORM];
  fireEvent.focus(window);
  await waitFor(() => expect(optionsOf("Responsible team")).toContain("Data"));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe("");
});

// Round 3 (generalising check): a first team list without the board team removes nothing. When a
// later list holds the board team, the form preselects it again.
test("a first team list without the board team keeps the board team for a later list", async () => {
  let teams = [DATA, LEGACY];
  stubApi(routes({ [TEAMS]: () => teamPage(...teams) }));
  render(<TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Choose a team", "Data", "Legacy"]));
  teams = [DATA, PLATFORM];
  fireEvent.focus(window);
  await waitFor(() => expect(optionsOf("Responsible team")).toContain("Platform"));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(TEAM_ID);
});

// Round 4 (finding 1, AC-06, AC-29): a team board Refresh reads the lists of the open form again.
// A chosen project that the new list does not offer goes, with its notes. The draft stays.
test("a Refresh after a revoke removes the chosen project and its notes, and keeps the draft", async () => {
  let revoked = false;
  const fetchMock = stubApi(
    routes({ [PROJECT_LIST]: () => projectPage(revoked ? [PILOT] : [WEBSITE, KIOSK, PILOT]) }),
  );
  await openForm();
  choose("Title", "Draft");
  choose("Project or Operational", PROJECT_ID);
  expect(await screen.findByText(/Project: Website relaunch\./)).toBeTruthy();
  revoked = true;
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(optionsOf("Project or Operational")).not.toContain("Website relaunch (P-7)"));
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
  expect(screen.queryByText(/Website relaunch/)).toBeNull();
  expect(screen.queryByRole("heading", { name: "Before you save" })).toBeNull();
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
  submit();
  expect(await screen.findByText("Choose a project or Operational.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
});

// Round 4 (finding 2, KX-06, AC-17): the team list drops the board team. One team that allows
// Operational stays, but the form never puts it in place of the dropped team.
test("a dropped board team leaves the team, the scope and the people blank, and Create waits", async () => {
  let teams = [DATA, PLATFORM];
  const fetchMock = stubApi(
    routes({
      [TEAMS]: () => teamPage(...teams),
      [TEAM_BOARDS]: () => json({ items: [DATA, PLATFORM] }),
      [`GET /api/v1/teams/${DATA.id}/board/people?limit=200`]: () => peoplePage([ADA]),
      [CREATE]: () => json({ display_id: "T-15" }, 201),
    }),
  );
  await openForm();
  choose("Title", "Rota");
  choose("Project or Operational", "operational");
  await waitFor(() => expect(optionsOf("Add assignee")).toContain("Ada Lovelace"));
  choose("Add assignee", ADA.id);
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  teams = [DATA];
  fireEvent.focus(window);
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Choose a team", "Data"]));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe("");
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("");
  expect(screen.queryByText("Ada Lovelace", { selector: "li" })).toBeNull();
  submit();
  expect(await screen.findByText("Choose a team.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  // The user chooses again. Then the create goes out with the new choice only.
  choose("Responsible team", DATA.id);
  choose("Project or Operational", "operational");
  await waitFor(() => expect(callsTo(fetchMock, `GET /api/v1/teams/${DATA.id}/board/people?limit=200`)).toHaveLength(1));
  submit();
  expect(await screen.findByText("Task T-15 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({ title: "Rota", team_id: DATA.id });
});

// Round 4 (finding 2): with a project chosen, a dropped board team also clears the choice, so the
// user sees and chooses the whole scope again.
test("a dropped board team also clears a chosen project", async () => {
  let teams = [DATA, PLATFORM];
  const fetchMock = stubApi(routes({ [TEAMS]: () => teamPage(...teams) }));
  await openForm();
  choose("Title", "Banner");
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  teams = [DATA];
  fireEvent.focus(window);
  await waitFor(() => expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe(""));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe("");
  submit();
  expect(await screen.findByText("Choose a team.")).toBeTruthy();
  expect(screen.getByText("Choose a project or Operational.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
});

// Round 4 (generalising check): a failed list reload says nothing about a value, so it removes no
// choice. The alert says that the list did not load.
test("a failed reload of the team board list keeps the Operational choice", async () => {
  let fail = false;
  stubApi(routes({ [TEAM_BOARDS]: () => (fail ? json({}, 500) : json({ items: [PLATFORM] })) }));
  await openForm();
  choose("Project or Operational", "operational");
  fail = true;
  fireEvent.focus(window);
  expect(await screen.findByText("The project choices could not be loaded.")).toBeTruthy();
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("operational");
});

// Round 5 (finding 2, KX-06): the board team is not usable (for example retired). The one usable
// team is no preselection on a team board. The user chooses it.
test("a team board whose team is not usable preselects no other team", async () => {
  const fetchMock = stubApi(routes({ [TEAMS]: () => teamPage(DATA), [CREATE]: () => json({ display_id: "T-16" }, 201) }));
  render(<TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Choose a team", "Data"]));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe("");
  await waitFor(() => expect(optionsOf("Project or Operational")).toContain("Website relaunch (P-7)"));
  choose("Title", "Banner");
  choose("Project or Operational", PROJECT_ID);
  await screen.findByText(/Project: Website relaunch\./);
  submit();
  expect(await screen.findByText("Choose a team.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  choose("Responsible team", DATA.id);
  submit();
  expect(await screen.findByText("Task T-16 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({ title: "Banner", team_id: DATA.id, project_id: PROJECT_ID });
});

// Round 5 (finding 3): a failed reload of the team list removes no team and no Operational choice.
test("a failed reload of the team list keeps the team and the Operational choice", async () => {
  let fail = false;
  stubApi(routes({ [TEAMS]: () => (fail ? json({}, 503) : teamPage(DATA, PLATFORM)) }));
  await openForm();
  choose("Project or Operational", "operational");
  fail = true;
  fireEvent.focus(window);
  expect(await screen.findByText("The teams could not be loaded.")).toBeTruthy();
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(TEAM_ID);
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("operational");
  fail = false;
  fireEvent.focus(window);
  await waitFor(() => expect(screen.queryByText("The teams could not be loaded.")).toBeNull());
  expect((screen.getByLabelText("Project or Operational") as HTMLSelectElement).value).toBe("operational");
});

// Round 6 (finding 1, AT-41): the people read of the board's own team denies access. The actor
// lost this board, so the board applies its denial: no card stays, also no operational card.
test("a denied people read of the board team clears the board with the not-found message", async () => {
  stubApi(
    routes({
      [BOARD]: () => json(teamBoard([{ ...card(1, "todo"), project: null }])),
      [TEAM_PEOPLE]: () => json({ type: "not_found" }, 404),
    }),
  );
  await openForm();
  expect(screen.getByText("T-1")).toBeTruthy();
  choose("Project or Operational", "operational");
  expect(await screen.findByText("This team board was not found.")).toBeTruthy();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
  expect(screen.queryByRole("form", { name: "Create task" })).toBeNull();
});
