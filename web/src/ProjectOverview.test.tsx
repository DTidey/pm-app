// Packet 152 AC2 to AC6: the project page, its edit form, the conflict and the access states.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { ProjectOverview } from "./ProjectOverview";
import {
  ADMIN,
  CONTRIBUTOR,
  OWNER,
  PROJECT_ID,
  READ_TOKEN,
  VIEWER,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  NOT_RATED_RAG,
  stubApi,
} from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const PATCH = `PATCH /api/v1/projects/${PROJECT_ID}`;
const COUNTS = { todo: 2, in_progress: 1, blocked: 3, done: 4 };

// `ProjectView`: what every reader of the project gets.
const VIEW = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "active",
  archived: false,
  description: "Line one\nLine two",
  start_date: "2027-01-04",
  target_date: "2027-03-31",
  priority: "high",
  task_counts: COUNTS,
  rag: NOT_RATED_RAG,
};
// `ProjectManagerView`: the owner and administrators also get the revision and the grants.
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderPage(me: Me = OWNER_ME) {
  const navigate = vi.fn<(path: string) => void>();
  const onSignedOut = vi.fn<() => void>();
  render(<ProjectOverview projectId={PROJECT_ID} me={me} navigate={navigate} onSignedOut={onSignedOut} />);
  return { navigate, onSignedOut };
}

// Answers the reads in order. The last answer repeats.
function reads(...answers: Response[]) {
  let index = 0;
  return () => answers[Math.min(index++, answers.length - 1)].clone();
}

function facts(): Record<string, string> {
  const list = screen.getByLabelText("Project information");
  const terms = within(list).getAllByRole("term").map((term) => term.textContent ?? "");
  const values = within(list).getAllByRole("definition").map((value) => value.textContent ?? "");
  return Object.fromEntries(terms.map((term, index) => [term, values[index]]));
}

async function openForm() {
  fireEvent.click(await screen.findByRole("button", { name: "Edit project" }));
  return screen.getByRole("form", { name: "Edit project" });
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function save() {
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
}

// AC2 (AT-38 read, AC-02, D-03.C): a Portfolio viewer reads the whole page, with no edit control
// and no board link. The first read is a user action.
test("AT-38: a Portfolio viewer reads the project page with no edit control and no board link", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  renderPage(VIEWER);
  expect(await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(facts()).toEqual({
    Status: "Active",
    Priority: "High",
    "Start date": "2027-01-04",
    "Target date": "2027-03-31",
    Owner: "Olive Owner",
    Visibility: "Organisation",
  });
  expect(screen.getByText(/Line one/).textContent).toBe("Line one\nLine two");
  const table = screen.getByRole("table", { name: "Task counts" });
  expect(within(table).getAllByRole("cell").map((cell) => cell.textContent)).toEqual(["2", "1", "3", "4"]);
  expect(screen.getByText("Unarchived only")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Edit project" })).toBeNull();
  expect(screen.queryByRole("link", { name: "Open board" })).toBeNull();
  expect(screen.getByRole("link", { name: "All projects" }).getAttribute("href")).toBe("/projects");
  expect(headersOf(callsTo(fetchMock, READ)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

// AC2 (AC-10): a Contributor who is not the owner gets the viewer schema. No edit control, but a
// board link.
test("a Contributor who is not the owner gets no edit control and a board link", async () => {
  stubApi({ [READ]: () => json(VIEW) });
  renderPage(CONTRIBUTOR);
  const board = await screen.findByRole("link", { name: "Open board" });
  expect(board.getAttribute("href")).toBe(`/projects/${PROJECT_ID}`);
  expect(screen.queryByRole("button", { name: "Edit project" })).toBeNull();
});

// AC2 (AC-03, KX-09): a project that the reader cannot read gets the not-found message, as a
// missing project does. A failed read gets another message.
test.each([
  [404, "This project was not found."],
  [403, "This project was not found."],
  [500, "The project could not be loaded. Try Refresh."],
])("a read with status %i shows its message and no project", async (status, message) => {
  stubApi({ [READ]: () => json({ type: "x" }, status) });
  renderPage(VIEWER);
  expect((await screen.findByRole("alert")).textContent).toBe(message);
  expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Project");
  expect(screen.queryByRole("table")).toBeNull();
});

// AC3 (D-06, DEC-62.7, LIF-02): an archived project shows the notice and no edit control, also
// for the owner.
test("an archived project shows the notice and no edit control", async () => {
  stubApi({ [READ]: () => json({ ...MANAGED, archived: true, task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 } }) });
  renderPage();
  expect(await screen.findByText("Project archived")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Edit project" })).toBeNull();
});

// AC4 (AT-02, AT-03, PR-03): the owner changes the name and the status. The body holds the changed
// fields only, with If-Match on the read revision. The page reads the project again.
test("AT-02, AT-03: the owner edits the name and the status with If-Match", async () => {
  const saved = { ...MANAGED, name: "Website relaunch 2", lifecycle_status: "completed", revision: 4 };
  const fetchMock = stubApi({ [READ]: reads(json(MANAGED), json(saved)), [PATCH]: () => json(saved) });
  renderPage();
  await openForm();
  expect(document.activeElement).toBe(screen.getByLabelText("Name"));
  type("Name", "Website relaunch 2");
  type("Status", "completed");
  save();
  expect(await screen.findByText("Saved.")).toBeTruthy();
  const call = callsTo(fetchMock, PATCH)[0];
  expect(bodyOf(call)).toEqual({ name: "Website relaunch 2", lifecycle_status: "completed" });
  expect(headersOf(call)).toMatchObject({ "If-Match": '"3"', "X-PM-Interaction": "user" });
  expect(await screen.findByRole("heading", { level: 2, name: "Website relaunch 2 (P-7)" })).toBeTruthy();
  expect(facts().Status).toBe("Completed");
  expect(headersOf(callsTo(fetchMock, READ)[1])["X-PM-Interaction"]).toBeUndefined();
  expect(screen.queryByRole("form", { name: "Edit project" })).toBeNull();
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Edit project" }));
});

// AC4 (AC-10): an administrator who is not the owner edits too. Clearing a date sends null.
test("an administrator clears the start date and the description", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [PATCH]: () => json(MANAGED) });
  renderPage(ADMIN);
  await openForm();
  type("Start date (optional)", "");
  type("Description (optional)", "");
  save();
  await screen.findByText("Saved.");
  expect(bodyOf(callsTo(fetchMock, PATCH)[0])).toEqual({ description: null, start_date: null });
});

// AC4: Save without a change closes the form and sends nothing.
test("Save without a change sends nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage();
  await openForm();
  save();
  await waitFor(() => expect(screen.queryByRole("form", { name: "Edit project" })).toBeNull());
  expect(callsTo(fetchMock, PATCH)).toHaveLength(0);
});

// AC5 (PR-02): the date order refusal of packet 150 shows at the target date.
test("a target date before the start date shows the date order error", async () => {
  stubApi({ [READ]: () => json(MANAGED), [PATCH]: () => json({ type: "project_dates_not_valid", status: 422 }, 422) });
  renderPage();
  await openForm();
  type("Target date (optional)", "2026-12-01");
  save();
  const error = await screen.findByText("The target date cannot be before the start date.");
  expect(error.getAttribute("role")).toBe("alert");
  expect(screen.getByLabelText("Target date (optional)").getAttribute("aria-invalid")).toBe("true");
  expect(screen.getByRole("form", { name: "Edit project" })).toBeTruthy();
});

// AC5: a validation item of the server shows next to its field.
test("a 422 detail item shows at its field", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [PATCH]: () => json({ detail: [{ loc: ["body", "name"], msg: "Value error, must not be blank" }] }, 422),
  });
  renderPage();
  await openForm();
  type("Name", "Renamed");
  save();
  expect(await screen.findByText("must not be blank")).toBeTruthy();
  expect(screen.getByLabelText("Name").getAttribute("aria-invalid")).toBe("true");
});

// AC5 (DEC-62.11, section 12.1): the counter shows the limit. A name over 200 characters shows an
// error and sends nothing. Nothing is cut.
test("a name over the limit shows an error, keeps every character and sends nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage();
  await openForm();
  expect(screen.getByText("16 of 200 characters")).toBeTruthy();
  const long = "n".repeat(201);
  type("Name", long);
  expect(screen.getByText("201 of 200 characters").className).toBe("field-error");
  save();
  expect(await screen.findByText("The name is too long. Remove 1 character.")).toBeTruthy();
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe(long);
  expect(screen.getByLabelText("Name").hasAttribute("maxlength")).toBe(false);
  expect(callsTo(fetchMock, PATCH)).toHaveLength(0);
});

// AC5 adversarial: characters outside the Basic Multilingual Plane count once each, as the server
// counts them. 200 of them are within the limit and go out in full.
test("200 astral characters are within the name limit and go out in full", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [PATCH]: () => json(MANAGED) });
  renderPage();
  await openForm();
  const astral = "\u{1D49C}".repeat(200);
  type("Name", astral);
  expect(screen.getByText("200 of 200 characters")).toBeTruthy();
  save();
  await screen.findByText("Saved.");
  expect(bodyOf(callsTo(fetchMock, PATCH)[0])).toEqual({ name: astral });
});

// AC5: a description over 20,000 characters shows an error and sends nothing.
test("a description over the limit shows an error and sends nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage();
  await openForm();
  type("Description (optional)", "d".repeat(20_002));
  expect(screen.getByText("20,002 of 20,000 characters")).toBeTruthy();
  save();
  expect(await screen.findByText("The description is too long. Remove 2 characters.")).toBeTruthy();
  expect(callsTo(fetchMock, PATCH)).toHaveLength(0);
});

// AC5 adversarial: a blank name shows an error and sends nothing.
test("a blank name shows an error and sends nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage();
  await openForm();
  type("Name", "   ");
  save();
  expect(await screen.findByText("Enter a name.")).toBeTruthy();
  expect(callsTo(fetchMock, PATCH)).toHaveLength(0);
});

// AC6 (AT-28, D-05, CON-01): a stale revision keeps the draft, shows the current values and reads
// the page again. Save again sends the draft against the current revision.
test("AT-28: a stale revision keeps the draft, shows the current values and saves again", async () => {
  const current = { ...MANAGED, priority: "low", revision: 5 };
  let patches = 0;
  const fetchMock = stubApi({
    [READ]: reads(json(MANAGED), json(current)),
    [PATCH]: () => (++patches === 1 ? json({ type: "revision_conflict", current }, 409) : json({ ...current, revision: 6 })),
  });
  renderPage();
  await openForm();
  type("Name", "My draft name");
  save();
  expect(await screen.findByText(/This project changed while you edited it/)).toBeTruthy();
  expect(screen.getByLabelText("Current values").textContent).toBe("Current priorityLow");
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("My draft name");
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  save();
  await screen.findByText("Saved.");
  const second = callsTo(fetchMock, PATCH)[1];
  expect(headersOf(second)["If-Match"]).toBe('"5"');
  expect(bodyOf(second)).toEqual({ name: "My draft name", priority: "high" });
});

// AC6 adversarial (AC-28): a save that the fresh actor may not make (for example a downgrade) shows
// the denial and reads the page again. The viewer schema then hides the form. When the manager view
// comes back, the form stays closed until the user selects Edit project.
test("a denied save shows the denial and the reread hides the form", async () => {
  const fetchMock = stubApi({
    [READ]: reads(json(MANAGED), json(VIEW), json(MANAGED)),
    [PATCH]: () => json({ type: "forbidden" }, 403),
  });
  renderPage();
  await openForm();
  type("Name", "Renamed");
  save();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  await waitFor(() => expect(screen.queryByRole("form", { name: "Edit project" })).toBeNull());
  expect(screen.queryByRole("button", { name: "Edit project" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByRole("button", { name: "Edit project" })).toBeTruthy();
  expect(screen.queryByRole("form", { name: "Edit project" })).toBeNull();
});

// AC6 adversarial: a 401 on the save hands its reason to the app shell.
test("a signed-out save hands the reason to the app shell", async () => {
  stubApi({ [READ]: () => json(MANAGED), [PATCH]: () => json({ type: "unauthenticated" }, 401) });
  const { onSignedOut } = renderPage();
  await openForm();
  type("Name", "Renamed");
  save();
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledWith("unauthenticated"));
});

// AC6 adversarial: a second Save during a pending save sends nothing, and a failed background read
// keeps the open form and its draft.
test("a pending save ignores a second Save, and a failed reread keeps the draft", async () => {
  const answer = deferred();
  let count = 0;
  const fetchMock = stubApi({
    [READ]: () => (++count === 1 ? json(MANAGED) : json({}, 500)),
    [PATCH]: () => answer.promise,
  });
  renderPage();
  await openForm();
  type("Name", "Draft");
  save();
  save();
  expect(await screen.findByText("Saving.")).toBeTruthy();
  expect(callsTo(fetchMock, PATCH)).toHaveLength(1);
  await act(async () => {
    answer.resolve(json({ type: "x" }, 500));
    await answer.promise;
  });
  expect(await screen.findByText("The save failed. Try again.")).toBeTruthy();
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(await screen.findByText("The project did not reload. Try Refresh.")).toBeTruthy();
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("Draft");
});

// AC4 (round 2): the page shows the answer of the save at once. A failed reread keeps the saved
// values, never the old ones.
test("a saved edit shows the new values when the reread fails", async () => {
  const saved = { ...MANAGED, name: "Saved name", lifecycle_status: "on_hold", revision: 4 };
  stubApi({ [READ]: reads(json(MANAGED), json({}, 500)), [PATCH]: () => json(saved) });
  renderPage();
  await openForm();
  type("Name", "Saved name");
  type("Status", "on_hold");
  save();
  expect(await screen.findByText("Saved.")).toBeTruthy();
  expect(await screen.findByText("The project did not reload. Try Refresh.")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Saved name (P-7)");
  expect(facts().Status).toBe("On Hold");
});

// AC6 adversarial (round 2): a 409 whose `current` is not a project record. The form takes the
// reread project as its base, so Save again uses the current revision and does not loop on 409.
test("a 409 with an invalid current takes the reread project as its base", async () => {
  const current = { ...MANAGED, priority: "low", revision: 5 };
  let patches = 0;
  const fetchMock = stubApi({
    [READ]: reads(json(MANAGED), json(current)),
    [PATCH]: () => (++patches === 1 ? json({ type: "revision_conflict", current: { id: "x" } }, 409) : json(current)),
  });
  renderPage();
  await openForm();
  type("Name", "My draft name");
  save();
  expect(await screen.findByText(/This project changed while you edited it/)).toBeTruthy();
  await waitFor(() => expect(screen.getByLabelText("Current values").textContent).toBe("Current priorityLow"));
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("My draft name");
  save();
  await screen.findByText("Saved.");
  const second = callsTo(fetchMock, PATCH)[1];
  expect(headersOf(second)["If-Match"]).toBe('"5"');
  expect(bodyOf(second)).toEqual({ name: "My draft name", priority: "high" });
});

// AC6: a 404 save shows that the project is no longer available and reads the page again.
test("a 404 save shows that the project is no longer available and reads the page again", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [PATCH]: () => json({ type: "not_found" }, 404) });
  renderPage();
  await openForm();
  type("Name", "Renamed");
  save();
  expect(await screen.findByText("This project is no longer available.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, READ)[1])["X-PM-Interaction"]).toBeUndefined();
});

// AC6 adversarial: a network error on the save keeps the draft and asks the user to try again.
test("a network error on the save keeps the draft and shows the failure", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [PATCH]: () => {
      throw new TypeError("network down");
    },
  });
  renderPage();
  await openForm();
  type("Name", "Renamed");
  save();
  expect(await screen.findByText("The save failed. Try again.")).toBeTruthy();
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("Renamed");
  expect(callsTo(fetchMock, READ)).toHaveLength(1);
});
