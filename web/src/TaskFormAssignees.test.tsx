// Packet 045 AC7 to AC10: the assignees and the owner, team and visibility notes of Create task
// (KX-06).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import {
  CONTRIBUTOR,
  DATA,
  PEOPLE_READ,
  PLATFORM,
  PROJECT_ID,
  PROJECT_READ,
  READ_TOKEN,
  type Handler,
  board,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  peoplePage,
  projectSummary,
  stubApi,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TEAMS = "GET /api/v1/teams?limit=200";
const CREATE = "POST /api/v1/tasks";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BOB = { id: "0190d000-0000-7000-8000-000000000002", name: "Bob Builder" };
const NONAME = { id: "0190d000-0000-7000-8000-000000000003", name: "" };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function teamPage(...teams: { id: string; name: string }[]) {
  const items = teams.map((team) => ({ retired: false, description: null, ...team }));
  return json({ items, total: items.length, next_cursor: null });
}

function routes(overrides: Record<string, Handler> = {}): Record<string, Handler> {
  return {
    [BOARD]: () => json(board([])),
    [TEAMS]: () => teamPage(DATA, PLATFORM),
    [PROJECT_READ]: () => json(projectSummary()),
    [PEOPLE_READ]: () => peoplePage([ADA, BOB]),
    [CREATE]: () => json({ display_id: "T-9" }, 201),
    ...overrides,
  };
}

async function openForm() {
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
}

async function readyForm() {
  await openForm();
  await screen.findByRole("heading", { name: "Before you save" });
  await waitFor(() => expect(within(picker()).getAllByRole("option")).toHaveLength(3));
}

const picker = () => screen.getByLabelText("Add assignee");
const createButton = () => screen.getByRole("button", { name: "Create" }) as HTMLButtonElement;
const notes = () => screen.getByRole("region", { name: "Before you save" });
const noteTexts = () => within(notes()).getAllByRole("listitem").map((item) => item.textContent);

function addPerson(person: { id: string }) {
  fireEvent.change(picker(), { target: { value: person.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
}

function fillAndChooseTeam() {
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: PLATFORM.id } });
}

// AC7, AC10: every page of the eligible people, add and remove by named buttons, and the body
// with the chosen people in the order of choice
test("the picker adds and removes people, and the body names the chosen ones", async () => {
  const fetchMock = stubApi(
    routes({
      [PEOPLE_READ]: () => peoplePage([ADA], "next-1"),
      [`${PEOPLE_READ}&cursor=next-1`]: () => peoplePage([BOB, NONAME]),
    }),
  );
  await openForm();
  await screen.findByRole("heading", { name: "Before you save" });
  await waitFor(() => expect(within(picker()).getAllByRole("option")).toHaveLength(4));
  expect(within(picker()).getAllByRole("option").map((o) => o.textContent)).toEqual([
    "Choose a person",
    "Ada Lovelace",
    "Bob Builder",
    "Unnamed user",
  ]);
  expect(headersOf(callsTo(fetchMock, PEOPLE_READ)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(screen.getByText("No assignees")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Add" }) as HTMLButtonElement).disabled).toBe(true);
  addPerson(BOB);
  addPerson(NONAME);
  addPerson(ADA);
  expect(within(picker()).getAllByRole("option").map((o) => o.textContent)).toEqual(["Choose a person"]);
  fireEvent.click(screen.getByRole("button", { name: "Remove Unnamed user" }));
  expect(screen.getByRole("button", { name: "Remove Bob Builder" })).toBeTruthy();
  fillAndChooseTeam();
  fireEvent.click(createButton());
  await screen.findByText("Task T-9 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    title: "Draft",
    project_id: PROJECT_ID,
    team_id: PLATFORM.id,
    assignee_ids: [BOB.id, ADA.id],
  });
});

// AC7: a chosen person who is not in the list after a focus reload is not sent
test("a chosen person missing from the reloaded list is dropped", async () => {
  let people = [ADA, BOB];
  const fetchMock = stubApi(routes({ [PEOPLE_READ]: () => peoplePage(people) }));
  await readyForm();
  addPerson(ADA);
  addPerson(BOB);
  people = [BOB];
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(screen.queryByRole("button", { name: "Remove Ada Lovelace" })).toBeNull());
  expect(headersOf(callsTo(fetchMock, PEOPLE_READ)[1])).toEqual(READ_TOKEN);
  fillAndChooseTeam();
  fireEvent.click(createButton());
  await screen.findByText("Task T-9 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ assignee_ids: [BOB.id] });
});

// AC7 review round 2: a person that a successful reload removed does not come back after a later
// failed reload, and the create does not send that person
test("a removed person stays removed after a failed reload", async () => {
  let answer = () => peoplePage([ADA, BOB]);
  const fetchMock = stubApi(routes({ [PEOPLE_READ]: () => answer() }));
  await readyForm();
  addPerson(ADA);
  addPerson(BOB);
  answer = () => peoplePage([BOB]);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(screen.queryByRole("button", { name: "Remove Ada Lovelace" })).toBeNull());
  answer = () => json({ type: "failed" }, 500);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText("The people list failed to load. You can create the task without assignees.");
  expect(screen.queryByText(/Ada Lovelace/)).toBeNull();
  expect(screen.getByRole("button", { name: "Remove Bob Builder" })).toBeTruthy();
  fillAndChooseTeam();
  fireEvent.click(createButton());
  await screen.findByText("Task T-9 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ assignee_ids: [BOB.id] });
});

// AC7 review round 2: a reload that answers not found (project access lost) clears every chosen
// person, and the create sends no assignee
test("a not-found reload clears every chosen person", async () => {
  let answer = () => peoplePage([ADA, BOB]);
  const fetchMock = stubApi(routes({ [PEOPLE_READ]: () => answer() }));
  await readyForm();
  addPerson(ADA);
  addPerson(BOB);
  answer = () => json({ type: "not_found" }, 404);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText("No assignees");
  expect(screen.queryByText(/Ada Lovelace|Bob Builder/)).toBeNull();
  fillAndChooseTeam();
  fireEvent.click(createButton());
  await screen.findByText("Task T-9 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("assignee_ids");
});

// AC7: a failed list shows its message, and the task is created without assignees
test("a failed people list still allows a create without assignees", async () => {
  const fetchMock = stubApi(routes({ [PEOPLE_READ]: () => json({ type: "failed" }, 500) }));
  await openForm();
  expect(
    (await screen.findByText("The people list failed to load. You can create the task without assignees.")).getAttribute(
      "role",
    ),
  ).toBe("alert");
  expect(screen.queryByLabelText("Add assignee")).toBeNull();
  await screen.findByRole("heading", { name: "Before you save" });
  fillAndChooseTeam();
  fireEvent.click(createButton());
  await screen.findByText("Task T-9 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("assignee_ids");
});

// AC8: the organisation notes, and the team note follows the chosen team
test("the notes of an organisation project follow the chosen team", async () => {
  stubApi(routes());
  await readyForm();
  expect(noteTexts()).toEqual([
    "Project: Website relaunch. Project owner: Olive Owner. Moving the task to another project needs a service administrator, or a person who owns both projects. Moving the task out of the project to operational work needs a service administrator, or the project owner as a member of the responsible team. Each project of a move must be open: Planned, Active or On Hold, and not archived. The project owner has these rights only as a Contributor or service administrator who is not suspended. Membership of a retired team does not count.",
    "Responsible team: choose a team.",
    "Visibility: organisation. Every Contributor and service administrator who is not suspended can read the task.",
    "Portfolio viewers see no task records. A Portfolio viewer who can read Website relaunch sees only its task counts.",
  ]);
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: DATA.id } });
  expect(noteTexts()[1]).toBe("Responsible team: Data.");
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: PLATFORM.id } });
  expect(noteTexts()[1]).toBe("Responsible team: Platform.");
});

// AC8 (AC-04, AC-18): a restricted project names no grantee, and says that the team opens nothing
test("the notes of a restricted project say who reads the task", async () => {
  stubApi(routes({ [PROJECT_READ]: () => json(projectSummary("restricted")) }));
  await readyForm();
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: DATA.id } });
  expect(noteTexts().slice(1, 3)).toEqual([
    "Responsible team: Data. Members of Data can read the task only if they have access to Website relaunch.",
    "Visibility: restricted. Only Contributors and service administrators who are not suspended can read the task. A Contributor also needs access to Website relaunch: as its owner, by a named grant or through a granted team that is not retired.",
  ]);
});

// AC8: Create waits for the notes. A failed read shows its message and Try again.
test("Create stays disabled until the notes load, and Try again reloads them", async () => {
  const first = deferred();
  // Packet 099 round 2: the board reads the project owner first, for the "Project fields" control.
  let answers: (() => Response | Promise<Response>)[] = [
    () => json(projectSummary()),
    () => first.promise,
    () => json({ type: "failed" }, 500),
    () => json(projectSummary()),
  ];
  const fetchMock = stubApi(
    routes({
      [PROJECT_READ]: () => {
        const [next, ...rest] = answers;
        answers = rest;
        return next();
      },
    }),
  );
  await openForm();
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(2));
  expect(createButton().disabled).toBe(true);
  await act(async () => {
    first.resolve(json({ type: "failed" }, 500));
    await first.promise;
  });
  expect(
    (await screen.findByText("The owner and visibility notes failed to load. Create waits for them.")).getAttribute(
      "role",
    ),
  ).toBe("alert");
  expect(createButton().disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(3));
  expect(headersOf(callsTo(fetchMock, PROJECT_READ)[2])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(createButton().disabled).toBe(true);
  fireEvent.click(await screen.findByRole("button", { name: "Try again" }));
  await screen.findByRole("heading", { name: "Before you save" });
  expect(createButton().disabled).toBe(false);
  expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
});

// AC9: invalid_reference keeps the text and the still eligible people, and drops the others
test("invalid_reference reloads the people and keeps the eligible choice", async () => {
  let people = [ADA, BOB];
  const fetchMock = stubApi(
    routes({
      [PEOPLE_READ]: () => peoplePage(people),
      [CREATE]: () => {
        people = [ADA];
        return json({ type: "invalid_reference", status: 422 }, 422);
      },
    }),
  );
  await readyForm();
  addPerson(ADA);
  addPerson(BOB);
  fillAndChooseTeam();
  fireEvent.click(createButton());
  expect((await screen.findByText(/a chosen person is not available/)).textContent).toBe(
    "The team, the project or a chosen person is not available. The lists are reloaded.",
  );
  await waitFor(() => expect(screen.queryByRole("button", { name: "Remove Bob Builder" })).toBeNull());
  expect(screen.getByRole("button", { name: "Remove Ada Lovelace" })).toBeTruthy();
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
  fireEvent.click(createButton());
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(2));
  expect(bodyOf(callsTo(fetchMock, CREATE)[1])).toMatchObject({ assignee_ids: [ADA.id] });
});

// AC9, AC10: a 422 at assignee_ids shows at the picker, linked by aria-describedby. The pending
// create disables the picker, so the choice cannot change under the request.
test("a validation message at assignee_ids shows at the picker", async () => {
  const answer = deferred();
  stubApi(routes({ [CREATE]: () => answer.promise }));
  await readyForm();
  addPerson(ADA);
  fillAndChooseTeam();
  fireEvent.click(createButton());
  expect((picker() as HTMLSelectElement).disabled).toBe(true);
  expect((screen.getByRole("button", { name: "Remove Ada Lovelace" }) as HTMLButtonElement).disabled).toBe(true);
  await act(async () => {
    answer.resolve(
      json(
        { detail: [{ type: "value_error", loc: ["body", "assignee_ids"], msg: "Value error, must name each person once" }] },
        422,
      ),
    );
    await answer.promise;
  });
  const error = await screen.findByText("must name each person once");
  expect(error.getAttribute("role")).toBe("alert");
  expect(picker().getAttribute("aria-describedby")).toBe(error.id);
  expect(screen.getByRole("group", { name: "Assignees (optional)" })).toBeTruthy();
});

function focusWindow() {
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
}

// Review round 3, finding 1 (AC-29): the project read answers 404 and the people reload fails
// with 500. No person name stays, and Create stays disabled.
test("a not-found project read clears the people when the people reload fails", async () => {
  let project = () => json(projectSummary());
  let people = () => peoplePage([ADA, BOB]);
  stubApi(routes({ [PROJECT_READ]: () => project(), [PEOPLE_READ]: () => people() }));
  await readyForm();
  addPerson(ADA);
  project = () => json({ type: "not_found" }, 404);
  people = () => json({ type: "failed" }, 500);
  focusWindow();
  await screen.findByText("The owner and visibility notes failed to load. Create waits for them.");
  await waitFor(() => expect(screen.queryByText(/Ada Lovelace|Bob Builder/)).toBeNull());
  expect(screen.queryByLabelText("Add assignee")).toBeNull();
  expect(screen.getByText("No assignees")).toBeTruthy();
  expect(createButton().disabled).toBe(true);
});

// Review round 3, finding 1: the same with the people reload still pending. A late successful
// people answer does not bring the list back. Only a people read after a successful project read
// shows it again.
test("a not-found project read clears the people while the people reload is pending", async () => {
  const late = deferred();
  let project = () => json(projectSummary());
  let people: () => Response | Promise<Response> = () => peoplePage([ADA, BOB]);
  const fetchMock = stubApi(routes({ [PROJECT_READ]: () => project(), [PEOPLE_READ]: () => people() }));
  await readyForm();
  addPerson(ADA);
  project = () => json({ type: "not_found" }, 404);
  people = () => late.promise;
  focusWindow();
  await screen.findByText("The owner and visibility notes failed to load. Create waits for them.");
  expect(screen.queryByText(/Ada Lovelace/)).toBeNull();
  expect(createButton().disabled).toBe(true);
  await act(async () => {
    late.resolve(peoplePage([ADA, BOB]));
    await late.promise;
  });
  expect(screen.queryByLabelText("Add assignee")).toBeNull();
  expect(screen.queryByText(/Ada Lovelace/)).toBeNull();
  project = () => json(projectSummary());
  people = () => peoplePage([BOB]);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(within(picker()).getAllByRole("option")).toHaveLength(2));
  expect(callsTo(fetchMock, PEOPLE_READ).length).toBeGreaterThanOrEqual(3);
  expect(screen.getByText("No assignees")).toBeTruthy();
  expect(createButton().disabled).toBe(false);
});

// A Refresh that holds the board queue, so the next create waits in it.
function queuedRoutes(overrides: Record<string, Handler>) {
  const refresh = deferred();
  let boardReads = 0;
  const handlers = routes({
    [BOARD]: () => (++boardReads === 2 ? refresh.promise : json(board([]))),
    ...overrides,
  });
  return { handlers, refresh };
}

// Review round 3, finding 2 (a): a people reload removes a chosen person while the create waits
// in the board queue. The create builds its body when it starts, so it does not send that person.
test("a queued create does not send a person that a reload removed", async () => {
  let people = [ADA, BOB];
  const { handlers, refresh } = queuedRoutes({ [PEOPLE_READ]: () => peoplePage(people) });
  const fetchMock = stubApi(handlers);
  await readyForm();
  addPerson(ADA);
  addPerson(BOB);
  fillAndChooseTeam();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  fireEvent.click(createButton());
  people = [ADA];
  focusWindow();
  await waitFor(() => expect(screen.queryByText(/Bob Builder/)).toBeNull());
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  await act(async () => {
    refresh.resolve(json(board([])));
    await refresh.promise;
  });
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ assignee_ids: [ADA.id] });
});

// Review round 3, finding 2 (b): the project visibility changes while the create waits. No create
// goes out, and the form shows its message with the new notes.
test("a queued create sends nothing when the notes changed", async () => {
  let visibility: "organisation" | "restricted" = "restricted";
  const { handlers, refresh } = queuedRoutes({ [PROJECT_READ]: () => json(projectSummary(visibility)) });
  const fetchMock = stubApi(handlers);
  await readyForm();
  expect(noteTexts()[2]).toMatch(/^Visibility: restricted\./);
  fillAndChooseTeam();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  fireEvent.click(createButton());
  visibility = "organisation";
  focusWindow();
  await waitFor(() => expect(noteTexts()[2]).toMatch(/^Visibility: organisation\./));
  await act(async () => {
    refresh.resolve(json(board([])));
    await refresh.promise;
  });
  expect((await screen.findByText("The notes changed. Read them and create again.")).getAttribute("role")).toBe("alert");
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  expect(createButton().disabled).toBe(false);
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
});
