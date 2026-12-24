// Packet 013 AC5, AC8, AC9: Create task on the board.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import type { Team } from "./teamsApi";
import {
  CONTRIBUTOR,
  DATA,
  PEOPLE_READ,
  PLATFORM,
  PROJECT_ID,
  PROJECT_READ,
  READ_TOKEN,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  stubApi,
  taskFormRoutes,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TEAMS = "GET /api/v1/teams?limit=200";
const CREATE = "POST /api/v1/tasks";
const LEGACY = { id: "0190b000-0000-7000-8000-000000000003", name: "Legacy" };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function teamPage(...teams: (Team | { id: string; name: string })[]) {
  const items = teams.map((team) => ({ retired: false, description: null, ...team }));
  return json({ items, total: items.length, next_cursor: null });
}

async function openForm() {
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
}

function optionsOf(label: string) {
  return within(screen.getByLabelText(label)).getAllByRole("option").map((o) => o.textContent);
}

const submit = () => fireEvent.click(screen.getByRole("button", { name: "Create" }));

test("the team select lists the usable teams and leaves out retired ones", async () => {
  const fetchMock = stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(DATA, PLATFORM, { ...LEGACY, retired: true }),
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Choose a team", "Data", "Platform"]));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe("");
  expect(screen.getByLabelText("Title")).toBeTruthy();
  expect(screen.getByLabelText("Description (optional)")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, TEAMS)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

test("exactly one team is preselected (KX-06)", async () => {
  stubApi({ [BOARD]: () => json(board([])), ...taskFormRoutes(), [TEAMS]: () => teamPage(PLATFORM) });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(PLATFORM.id);
});

test("create sends title, team and the open project with the CSRF token, then reloads", async () => {
  let cards = [card(1, "todo")];
  const fetchMock = stubApi({
    [BOARD]: () => json(board(cards)),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(DATA, PLATFORM),
    [CREATE]: () => {
      cards = [...cards, { ...card(2, "todo"), title: "Draft", team: DATA }];
      return json({ display_id: "T-2", status: "todo" }, 201);
    },
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toHaveLength(3));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: DATA.id } });
  submit();
  expect((await screen.findByRole("status")).textContent).toBe("Task T-2 created.");
  const [call] = callsTo(fetchMock, CREATE);
  expect(bodyOf(call)).toEqual({ title: "Draft", project_id: PROJECT_ID, team_id: DATA.id });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  // The new task shows where the server puts it: the bottom of To Do.
  await waitFor(() => expect(screen.getByRole("heading", { name: "To Do (2)" })).toBeTruthy());
  const todo = screen.getByRole("region", { name: "To Do (2)" });
  expect(within(todo).getAllByRole("listitem").map((li) => li.querySelector(".card-id")?.textContent)).toEqual(["T-1", "T-2"]);
  expect(headersOf(callsTo(fetchMock, BOARD)[1])).toEqual(READ_TOKEN);
  expect(screen.queryByLabelText("Title")).toBeNull();
});

test("a description goes into the body when filled", async () => {
  const fetchMock = stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => json({ display_id: "T-3" }, 201),
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  fireEvent.change(screen.getByLabelText("Description (optional)"), { target: { value: "Notes" } });
  submit();
  await screen.findByText("Task T-3 created.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    title: "Draft",
    project_id: PROJECT_ID,
    description: "Notes",
    team_id: PLATFORM.id,
  });
});

test("422 messages show at the title and team fields, and the text stays", async () => {
  const fetchMock = stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(DATA, PLATFORM),
    [CREATE]: () =>
      json(
        {
          detail: [
            { type: "value_error", loc: ["body", "title"], msg: "Value error, must not be blank" },
            { type: "missing", loc: ["body", "team_id"], msg: "Field required" },
          ],
        },
        422,
      ),
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toHaveLength(3));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "  " } });
  fireEvent.change(screen.getByLabelText("Description (optional)"), { target: { value: "Keep me" } });
  submit();
  const titleError = await screen.findByText("must not be blank");
  expect(screen.getByLabelText("Title").getAttribute("aria-describedby")).toBe(titleError.id);
  const teamError = screen.getByText("Field required");
  expect(teamError.getAttribute("role")).toBe("alert");
  expect(screen.getByLabelText("Responsible team").getAttribute("aria-describedby")).toBe(teamError.id);
  expect((screen.getByLabelText("Description (optional)") as HTMLTextAreaElement).value).toBe("Keep me");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    title: "  ",
    project_id: PROJECT_ID,
    description: "Keep me",
  });
});

// Adversarial: the chosen team retires before the create. The reloaded list no longer has it,
// so the next create cannot send it.
test("invalid_reference reloads the team list without the old team", async () => {
  let teams = [DATA, PLATFORM];
  const fetchMock = stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(...teams),
    [CREATE]: () => {
      teams = [PLATFORM];
      return json({ type: "invalid_reference", status: 422 }, 422);
    },
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toHaveLength(3));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  fireEvent.change(screen.getByLabelText("Responsible team"), { target: { value: DATA.id } });
  submit();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The team, the project or a chosen person is not available. The lists are reloaded.",
  );
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  expect((screen.getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(PLATFORM.id);
  expect(headersOf(callsTo(fetchMock, TEAMS)[1])).toEqual(READ_TOKEN);
  // Packet 045: the people and the project reload too, as background requests.
  await waitFor(() => expect(callsTo(fetchMock, PEOPLE_READ)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, PEOPLE_READ)[1])).toEqual(READ_TOKEN);
  // Packet 099 round 2: plus the owner read of the board for the "Project fields" control.
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(3));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
});

test("403 shows that the project denies new tasks", async () => {
  stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => json({ type: "forbidden" }, 403),
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  submit();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "You cannot create a task in this project.",
  );
});

// Round 2: Cancel waits for a pending create, so a late answer cannot close a newer form.
test("Cancel is disabled while the create is pending, and the answer closes the form", async () => {
  const pending = deferred();
  stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  submit();
  expect((screen.getByRole("button", { name: "Cancel" }) as HTMLButtonElement).disabled).toBe(true);
  await act(async () => {
    pending.resolve(json({ display_id: "T-4" }, 201));
  });
  expect((await screen.findByRole("status")).textContent).toBe("Task T-4 created.");
  expect(screen.queryByLabelText("Title")).toBeNull();
});

// Round 2 adversarial: a Cancel click during the pending create does nothing. The text stays and
// no second create starts.
test("a Cancel click during a pending create keeps the form and its text", async () => {
  const pending = deferred();
  const fetchMock = stubApi({
    [BOARD]: () => json(board([])),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  submit();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
  expect(screen.queryByRole("button", { name: "Create task" })).toBeNull();
  submit();
  await act(async () => {
    pending.resolve(json({ type: "forbidden" }, 403));
  });
  expect(await screen.findByText("You cannot create a task in this project.")).toBeTruthy();
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
  expect(callsTo(fetchMock, CREATE)).toHaveLength(1);
});

// Packet 017 review round 3: a failed board refresh keeps the form and its text. A board request
// that starts during a pending create waits for it (one board request at a time).
test("a failed board refresh keeps the form, and a refresh waits for a pending create", async () => {
  const pending = deferred();
  let boardAnswers = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++boardAnswers === 2 ? json({}, 500) : json(board([]))),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText("The board could not be loaded. Try Refresh.");
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("Draft");
  submit();
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  submit();
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  await act(async () => {
    pending.resolve(json({ display_id: "T-5" }, 201));
  });
  expect(await screen.findByText("Task T-5 created.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(1);
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(4));
});

// Packet 017 review round 6: a Create submitted while a Refresh runs waits in the board queue. The
// board then closes. The Create sends no POST, and no handler runs on the closed form.
test("a create queued behind a Refresh sends nothing after the board closes", async () => {
  const pendingRefresh = deferred();
  let boardReads = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++boardReads === 1 ? json(board([])) : pendingRefresh.promise),
    ...taskFormRoutes(),
    [TEAMS]: () => teamPage(PLATFORM),
    [CREATE]: () => json({ display_id: "T-5" }, 201),
  });
  const onSignedOut = vi.fn<() => void>();
  const { unmount } = render(
    <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />,
  );
  fireEvent.click(await screen.findByRole("button", { name: "Create task" }));
  await waitFor(() => expect(optionsOf("Responsible team")).toEqual(["Platform"]));
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "Draft" } });
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  submit();
  unmount();
  await act(async () => {
    pendingRefresh.resolve(json(board([])));
  });
  await new Promise((resolve) => setTimeout(resolve, 20));
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2); // no refresh after a create
  expect(onSignedOut).not.toHaveBeenCalled();
});
