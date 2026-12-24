// Packet 019 AC16 to AC19: the task page (KX-07), the detail edit, the assignees, the activity and
// the request rule of the page.
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { type ActivityEntry, type Page, type TaskDetail as Task, addAssignee } from "./taskApi";
import { useTaskPage } from "./useTaskPage";
import { TaskDetail } from "./TaskDetail";
import {
  CONTRIBUTOR,
  DATA,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000012";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;
const ADD = `POST /api/v1/tasks/${TASK_ID}/assignees`;
const TEAMS = "GET /api/v1/teams?limit=200";
// Packet 043: the project-link options. These tests use an actor with no choices.
const LINK_OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-12",
    title: "Write docs",
    description: "First draft",
    status: "blocked",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    team: PLATFORM,
    assignees: [ADA],
    detail_revision: 1,
    workflow_revision: 2,
    scope_revision: 1,
    change_revision: 3,
    updated_by: ADA,
    ...extra,
  };
}

const CREATED: ActivityEntry = {
  id: "a1",
  occurred_at: "2026-12-07T09:30:15.123456Z",
  actor: ADA,
  action: "task.created",
  state: "todo",
  team: { id: PLATFORM.id, name: "Platform" },
  project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
};

function activity(items: ActivityEntry[] = [CREATED], next: string | null = null): Page<ActivityEntry> {
  return { items, total: items.length, next_cursor: next };
}

// Answers in order. The last answer repeats.
function answers(...bodies: unknown[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

const pages = { items: [PLATFORM, DATA].map((t) => ({ ...t, retired: false })), total: 2, next_cursor: null };

function stub(extra: Record<string, () => Response | Promise<Response>> = {}) {
  return stubApi({
    [TASK]: answers(task()),
    [ACTIVITY]: answers(activity()),
    [CANDIDATES]: answers({ items: [ADA, BEA], total: 2, next_cursor: null }),
    [TEAMS]: answers(pages),
    [LINK_OPTIONS]: answers({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ...extra,
  });
}

function renderTask(me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn<() => void>();
  const navigate = vi.fn();
  const view = render(<TaskDetail taskId={TASK_ID} me={me} navigate={navigate} onSignedOut={onSignedOut} />);
  return { onSignedOut, navigate, view };
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function openEdit() {
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  return screen.getByRole("form", { name: "Edit task" });
}

// AC16 (KX-07): the items in the KX-07 order. The first load is a user action (SES-01 item 3).
test("shows the KX-07 items in order", async () => {
  const fetchMock = stub();
  renderTask();
  expect(await screen.findByRole("heading", { level: 2, name: "Write docs (T-12)" })).toBeTruthy();
  const text = document.body.textContent ?? "";
  const order = [
    "Write docs (T-12)",
    "Blocked",
    "Website relaunch (P-7)",
    "Platform",
    "Assignees",
    "Ada Lovelace",
    "Description",
    "First draft",
    "Activity",
  ].map((item) => text.indexOf(item));
  expect(order.every((position) => position >= 0)).toBe(true);
  expect([...order].sort((a, b) => a - b)).toEqual(order);
  expect(headersOf(callsTo(fetchMock, TASK)[0])["X-PM-Interaction"]).toBe("user");
  expect(await screen.findByText(/Created the task in To Do\. Team: Platform\. Project: Website relaunch \(P-7\)\./)).toBeTruthy();
  expect(screen.getByText("2026-12-07 09:30 UTC")).toBeTruthy();
  expect(screen.queryByText(/project link/i)).toBeNull();
});

// AC16: an operational task shows Operational and links to the project list
test("an operational task", async () => {
  stub({ [TASK]: answers(task({ project: null, description: null })) });
  renderTask();
  expect(await screen.findByText("Operational")).toBeTruthy();
  expect(screen.getByText("No description.")).toBeTruthy();
  expect(screen.getByRole("link", { name: "All projects" }).getAttribute("href")).toBe("/projects");
});

// AC16 (KX-07, KX-11): Back to board restores the sort of the history state. Another project's
// state or an unknown sort gives the plain board address.
// Packet 024 AC13: it also restores the filter keys, and the new board entry gets the cleaned
// board state, so the board restores its text term. Without this project's state, no state.
test.each([
  [{ projectId: PROJECT_ID, query: "sort=title&dir=desc" }, "sort=title&dir=desc"],
  [{ projectId: PROJECT_ID, query: "sort=evil" }, ""],
  [
    { projectId: PROJECT_ID, query: `assignment=me&team=${PLATFORM.id}&q=secret&sort=task_id` },
    `sort=task_id&dir=asc&assignment=me&team=${PLATFORM.id}`,
  ],
  [{ projectId: PROJECT_ID, query: "assignment=people&assignee=bad&team=x" }, ""],
  [{ projectId: "other", query: "sort=title&dir=desc" }, null],
  [null, null],
])("Back to board with state %j", async (state, query) => {
  window.history.replaceState(state, "", `/tasks/${TASK_ID}`);
  stub();
  const { navigate } = renderTask();
  const link = await screen.findByRole("link", { name: "Back to board" });
  await screen.findByRole("heading", { name: "Write docs (T-12)" });
  const board = `/projects/${PROJECT_ID}`;
  const href = query ? `${board}?${query}` : board;
  expect(link.getAttribute("href")).toBe(href);
  fireEvent.click(link);
  if (query === null) {
    expect(navigate).toHaveBeenCalledWith(href);
  } else {
    expect(navigate).toHaveBeenCalledWith(href, { projectId: PROJECT_ID, query });
  }
});

// AC17: Save sends only the changed fields with If-Match and the CSRF token, then reloads
test("Save sends the changed fields with If-Match", async () => {
  const fetchMock = stub({
    [PATCH]: answers(task({ title: "Write better docs", detail_revision: 2 })),
  });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Write better docs" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Saved.")).toBeTruthy();
  const [call] = callsTo(fetchMock, PATCH);
  expect(bodyOf(call)).toEqual({ title: "Write better docs" });
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, TASK)[1])["X-PM-Interaction"]).toBeUndefined();
  expect(screen.queryByRole("form", { name: "Edit task" })).toBeNull();
});

// AC17: an empty description clears it, a team change sends team_id, no change sends nothing
test("description clear, team change and no change", async () => {
  const fetchMock = stub({ [PATCH]: answers(task({ detail_revision: 2 })) });
  renderTask();
  let form = await openEdit();
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(screen.queryByRole("form", { name: "Edit task" })).toBeNull();
  expect(callsTo(fetchMock, PATCH)).toHaveLength(0);
  form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Description"), { target: { value: "" } });
  await within(form).findByRole("option", { name: "Data" });
  fireEvent.change(within(form).getByLabelText("Responsible team"), { target: { value: DATA.id } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(bodyOf(callsTo(fetchMock, PATCH)[0])).toEqual({ description: null, team_id: DATA.id });
});

// AC17: the pending state disables Save and Cancel
test("pending save", async () => {
  const held = deferred();
  stub({ [PATCH]: () => held.promise });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "New" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Saving.")).toBeTruthy();
  // Packet 105: Save is inactive (aria-disabled), not disabled, so it keeps the focus
  expect(within(form).getByRole("button", { name: "Save" }).getAttribute("aria-disabled")).toBe("true");
  expect(within(form).getByRole("button", { name: "Cancel" })).toHaveProperty("disabled", true);
  await act(async () => held.resolve(json(task({ title: "New", detail_revision: 2 }))));
  expect(await screen.findByText("Saved.")).toBeTruthy();
});

// AC17 (KX-07): a denial keeps the form and its text
test("denied save keeps the text", async () => {
  stub({ [PATCH]: () => json({ type: "forbidden" }, 403) });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await within(form).findByRole("alert")).toHaveProperty("textContent", "You cannot edit this task.");
  expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Mine");
});

// AC17 (D-05, KX-07, AT-28): a conflict shows the current state, keeps every unsaved value, and
// the next Save uses the new revision
test("conflict keeps the unsaved text and shows the current state", async () => {
  const theirs = task({ title: "Theirs", description: "Their text", detail_revision: 2 });
  const patchAnswers = [
    json({ type: "revision_conflict", title: "x", status: 409, current: theirs }, 409),
    json(task({ title: "Mine", detail_revision: 3 })),
  ];
  const fetchMock = stub({
    [TASK]: answers(task(), theirs),
    [PATCH]: () => patchAnswers.shift() ?? json({}, 500),
  });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  fireEvent.change(within(form).getByLabelText("Description"), { target: { value: "My text" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await within(form).findByText(/This task changed while you edited it\./)).toBeTruthy();
  expect(await screen.findByRole("heading", { level: 2, name: "Theirs (T-12)" })).toBeTruthy();
  expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Mine");
  expect(within(form).getByLabelText("Description")).toHaveProperty("value", "My text");
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Saved.")).toBeTruthy();
  const second = callsTo(fetchMock, PATCH)[1];
  expect(headersOf(second)["If-Match"]).toBe('"2"');
  expect(bodyOf(second)).toEqual({ title: "Mine", description: "My text" });
});

// AC17: 422 field errors show at their fields
test("field errors", async () => {
  stub({
    [PATCH]: () => json({ detail: [{ loc: ["body", "title"], msg: "Value error, must not be blank" }] }, 422),
  });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: " " } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await within(form).findByText("must not be blank")).toBeTruthy();
  expect(within(form).getByLabelText("Title").getAttribute("aria-describedby")).toBe("edit-title-error");
});

// AC18: Add assignee lists only people who are not assignees, sends the CSRF token, then reloads
test("add and remove assignees", async () => {
  const fetchMock = stub({
    [ADD]: answers(task({ assignees: [ADA, BEA] })),
    [`DELETE /api/v1/tasks/${TASK_ID}/assignees/${ADA.id}`]: answers(task({ assignees: [] })),
  });
  renderTask();
  const select = await screen.findByLabelText("Add assignee");
  await within(select).findByRole("option", { name: "Bea Builder" });
  expect(within(select).queryByRole("option", { name: "Ada Lovelace" })).toBeNull();
  fireEvent.change(select, { target: { value: BEA.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  expect(await screen.findByText("Bea Builder added.")).toBeTruthy();
  const [add] = callsTo(fetchMock, ADD);
  expect(bodyOf(add)).toEqual({ user_id: BEA.id });
  expect(headersOf(add)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  fireEvent.click(screen.getByRole("button", { name: "Remove Ada Lovelace" }));
  expect(await screen.findByText("Ada Lovelace removed.")).toBeTruthy();
});

// AC18: an ineligible person gives the message, and nothing changes on screen first
test("ineligible assignee", async () => {
  stub({ [ADD]: () => json({ type: "invalid_reference" }, 422) });
  renderTask();
  const select = await screen.findByLabelText("Add assignee");
  await within(select).findByRole("option", { name: "Bea Builder" });
  fireEvent.change(select, { target: { value: BEA.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  expect(await screen.findByText("This person cannot be assigned.")).toBeTruthy();
});

// AC18 (AC-02): a Portfolio viewer gets no edit or assignee control. The server answers 404.
test("viewer", async () => {
  const fetchMock = stub({ [TASK]: () => json({ type: "not_found" }, 404) });
  renderTask(VIEWER);
  expect(await screen.findByText("This task was not found.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
  expect(callsTo(fetchMock, CANDIDATES)).toHaveLength(0);
});

test("viewer controls stay hidden even with a task answer", async () => {
  stub();
  renderTask(VIEWER);
  await screen.findByRole("heading", { name: "Write docs (T-12)" });
  expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
  expect(screen.queryByRole("button", { name: /^Remove/ })).toBeNull();
  expect(screen.queryByLabelText("Add assignee")).toBeNull();
});

// AC19: after the page closes, a pending write sends no reload and applies nothing
test("a closed page sends nothing more", async () => {
  const held = deferred();
  const fetchMock = stub({ [PATCH]: () => held.promise });
  const { view } = renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "New" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saving.");
  const reads = callsTo(fetchMock, TASK).length;
  view.unmount();
  await act(async () => held.resolve(json(task({ detail_revision: 2 }))));
  window.dispatchEvent(new Event("focus"));
  expect(callsTo(fetchMock, TASK)).toHaveLength(reads);
});

// AC19 (packet 017 note): a late 401 still ends the session
test("a late 401 after the page closed still signs out", async () => {
  const held = deferred();
  stub({ [PATCH]: () => held.promise });
  const { view, onSignedOut } = renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "New" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saving.");
  view.unmount();
  await act(async () => held.resolve(json({ type: "unauthenticated" }, 401)));
  expect(onSignedOut).toHaveBeenCalledTimes(1);
});

// AC19: a window focus reloads without the marker and keeps the open form
test("focus reloads and keeps the draft", async () => {
  const fetchMock = stub();
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Draft" } });
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, TASK)[1])["X-PM-Interaction"]).toBeUndefined();
  expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Draft");
});

// AC19 (CSP-01): user text renders as text
test("HTML in a title is text", async () => {
  stub({ [TASK]: answers(task({ title: "<img src=x onerror=alert(1)>" })) });
  renderTask();
  expect(await screen.findByRole("heading", { name: "<img src=x onerror=alert(1)> (T-12)" })).toBeTruthy();
  expect(document.querySelector("img")).toBeNull();
});

// AC16 (ACT-01): every entry kind, a hidden team and Show more
test("activity entries and Show more", async () => {
  const entries: ActivityEntry[] = [
    // Packet 087: the bulk assignee replacement
    { id: "a6", occurred_at: "2026-12-07T10:01:00Z", actor: ADA, action: "task.assignee_replaced", removed_assignee: BEA, added_assignee: ADA },
    { id: "a5", occurred_at: "2026-12-07T10:00:00Z", actor: { id: "x", name: "" }, action: "task.assignee_removed", assignee: BEA },
    { id: "a4", occurred_at: "2026-12-07T09:59:00Z", actor: ADA, action: "task.assignee_added", assignee: BEA },
    { id: "a3", occurred_at: "2026-12-07T09:58:00Z", actor: ADA, action: "task.team_changed", from_team: { id: null, name: null }, to_team: { id: DATA.id, name: "Data" } },
    { id: "a2", occurred_at: "2026-12-07T09:57:00Z", actor: ADA, action: "task.edited", fields: ["title", "description"] },
  ];
  const more = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50&cursor=c1`;
  stub({
    [ACTIVITY]: answers(activity(entries, "c1")),
    [more]: answers(activity([{ id: "a1b", occurred_at: "2026-12-07T09:56:00Z", actor: ADA, action: "task.workflow_changed", from_state: "todo", to_state: "blocked" }])),
  });
  renderTask();
  expect(await screen.findByText(/Unnamed user: Removed Bea Builder as an assignee\./)).toBeTruthy();
  expect(screen.getByText(/Replaced Bea Builder with Ada \S+ as an assignee\./)).toBeTruthy();
  expect(screen.getByText(/Added Bea Builder as an assignee\./)).toBeTruthy();
  expect(screen.getByText(/Changed the responsible team from a team you cannot see to Data\./)).toBeTruthy();
  expect(screen.getByText(/Changed the title and the description\./)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Show more activity" }));
  expect(await screen.findByText(/Moved the task from To Do to Blocked\./)).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Show more activity" })).toBeNull();
});

// ---- Review round 1 (Codex findings) ----

// Finding 1 (KX-07 "do not discard unsaved text"): a 409 whose reload fails keeps the loaded
// task, the open editor and every unsaved value, and shows the error next to the editor
test("a failed reload after a conflict keeps the draft", async () => {
  const theirs = task({ title: "Theirs", detail_revision: 2 });
  stub({
    [TASK]: answers(task()),
    [PATCH]: () => json({ type: "revision_conflict", title: "x", status: 409, current: theirs }, 409),
  });
  const fetchMock = vi.mocked(fetch);
  const original = fetchMock.getMockImplementation();
  let reads = 0;
  fetchMock.mockImplementation(async (input, init) => {
    if (`${init?.method ?? "GET"} ${String(input)}` === TASK && ++reads > 1) {
      return json({}, 500);
    }
    return original!(input, init);
  });
  renderTask();
  const form = await openEdit();
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText(/The task did not reload\. Your unsaved text is kept\./)).toBeTruthy();
  expect(screen.getByRole("form", { name: "Edit task" })).toBe(form);
  expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Mine");
  // Review round 2: the 409 `current` task shows at once, also when the reload fails, so the
  // conflict message "The current values are shown" is true.
  expect(screen.getByRole("heading", { level: 2, name: "Theirs (T-12)" })).toBeTruthy();
  expect(screen.queryByRole("heading", { level: 2, name: "Write docs (T-12)" })).toBeNull();
  expect(within(form).getByText(/This task changed while you edited it\./)).toBeTruthy();
});

// Finding 2: the page closes between two candidate pages. No further page is requested.
test("no candidate page after the page closed", async () => {
  const held = deferred();
  const second = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200&cursor=c2`;
  const fetchMock = stub({
    [CANDIDATES]: () => held.promise,
    [second]: answers({ items: [BEA], total: 2, next_cursor: null }),
  });
  const { view } = renderTask();
  await screen.findByRole("heading", { name: "Write docs (T-12)" });
  await waitFor(() => expect(callsTo(fetchMock, CANDIDATES)).toHaveLength(1));
  view.unmount();
  await act(async () => held.resolve(json({ items: [ADA], total: 2, next_cursor: "c2" })));
  expect(callsTo(fetchMock, second)).toHaveLength(0);
});

// Finding 3: a late 401 on the team list of the editor ends the session after the page closed,
// and nothing else happens
test("a late 401 on the team list still signs out", async () => {
  const held = deferred();
  stub({ [TEAMS]: () => held.promise });
  const { view, onSignedOut } = renderTask();
  await openEdit();
  view.unmount();
  await act(async () => held.resolve(json({ type: "unauthenticated" }, 401)));
  expect(onSignedOut).toHaveBeenCalledTimes(1);
});

// Finding 4: after a responsible team change the candidate list reloads for the new team, and
// the people of the old team are gone
test("the candidate list follows the responsible team", async () => {
  const CAROL = { id: "0190d000-0000-7000-8000-000000000003", name: "Carol Data" };
  const fetchMock = stub({
    [TASK]: answers(task(), task({ team: DATA, detail_revision: 2 })),
    [CANDIDATES]: answers(
      { items: [ADA, BEA], total: 2, next_cursor: null },
      { items: [ADA, CAROL], total: 2, next_cursor: null },
    ),
    [PATCH]: answers(task({ team: DATA, detail_revision: 2 })),
  });
  renderTask();
  const select = await screen.findByLabelText("Add assignee");
  await within(select).findByRole("option", { name: "Bea Builder" });
  const form = await openEdit();
  await within(form).findByRole("option", { name: "Data" });
  fireEvent.change(within(form).getByLabelText("Responsible team"), { target: { value: DATA.id } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  const reloaded = await screen.findByLabelText("Add assignee");
  expect(await within(reloaded).findByRole("option", { name: "Carol Data" })).toBeTruthy();
  expect(within(reloaded).queryByRole("option", { name: "Bea Builder" })).toBeNull();
  expect(callsTo(fetchMock, CANDIDATES)).toHaveLength(2);
});

// ---- Review round 2 (Codex findings) ----

// Finding 1 (KX-07 "do not discard unsaved text"): the fields are disabled while the save is
// pending, so no text typed after Save can be lost when the form closes
test("the fields are read-only until the save answers", async () => {
  const held = deferred();
  stub({ [TASK]: answers(task(), task({ title: "Sent", detail_revision: 2 })), [PATCH]: () => held.promise });
  renderTask();
  const form = await openEdit();
  await within(form).findByRole("option", { name: "Data" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Sent" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saving.");
  // Packet 105: Enter in Title saves, so Title is read-only and keeps the focus
  expect(within(form).getByLabelText("Title")).toHaveProperty("readOnly", true);
  for (const label of ["Description", "Responsible team"]) {
    expect(within(form).getByLabelText(label)).toHaveProperty("disabled", true);
  }
  await act(async () => held.resolve(json(task({ title: "Sent", detail_revision: 2 }))));
  expect(await screen.findByText("Saved.")).toBeTruthy();
  expect(await screen.findByRole("heading", { level: 2, name: "Sent (T-12)" })).toBeTruthy();
});

// Finding 3 (the page rule): the write succeeds, the reload is held, and the page closes. The
// write then answers null, so its caller (for example Add assignee) shows no notice and changes
// no state.
test("a write answers null when the page closes during its reload", async () => {
  const reloadHeld = deferred();
  let reads = 0;
  const fetchMock = stub({
    [TASK]: () => (++reads === 1 ? json(task()) : reloadHeld.promise),
    [ADD]: answers(task({ assignees: [ADA, BEA] })),
  });
  const onSignedOut = vi.fn<() => void>();
  const { result, unmount } = renderHook(() => useTaskPage(TASK_ID, onSignedOut));
  await waitFor(() => expect(result.current.task?.kind).toBe("ok"));
  let answer: unknown = "pending";
  const writing = result.current.write(() => addAssignee(TASK_ID, BEA.id, "csrf-abc")).then((value) => {
    answer = value;
  });
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  expect(answer).toBe("pending");
  unmount();
  await act(async () => reloadHeld.resolve(json(task({ assignees: [ADA, BEA] }))));
  await writing;
  expect(answer).toBeNull();
  expect(onSignedOut).not.toHaveBeenCalled();
});

// Packet 043 round 2 (generalising check): assignee eligibility also depends on grants and
// memberships. A focus reload with unchanged task details asks for the candidates again.
test("a focus reload refreshes the assignee candidates", async () => {
  const fetchMock = stub({
    [CANDIDATES]: answers(
      { items: [ADA, BEA], total: 2, next_cursor: null },
      { items: [ADA], total: 1, next_cursor: null },
    ),
  });
  renderTask();
  const select = await screen.findByLabelText("Add assignee");
  await within(select).findByRole("option", { name: "Bea Builder" });
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(callsTo(fetchMock, CANDIDATES)).toHaveLength(2));
  await waitFor(() => expect(within(select).queryByRole("option", { name: "Bea Builder" })).toBeNull());
});

// Packet 043 round 3 (generalising check): after a reload, Add waits for the candidates of that
// load, so it never combines an older eligibility list with the newer task
test("Add waits for the candidates of the current load", async () => {
  const held = deferred();
  const lists: (() => Response | Promise<Response>)[] = [
    () => json({ items: [ADA, BEA], total: 2, next_cursor: null }),
    () => held.promise,
  ];
  const fetchMock = stub({ [CANDIDATES]: () => (lists.shift() ?? (() => json({}, 500)))() });
  renderTask();
  const select = await screen.findByLabelText("Add assignee");
  await within(select).findByRole("option", { name: "Bea Builder" });
  fireEvent.change(select, { target: { value: BEA.id } });
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(callsTo(fetchMock, CANDIDATES)).toHaveLength(2));
  const add = screen.getByRole("button", { name: "Add" });
  expect(add).toHaveProperty("disabled", true);
  fireEvent.click(add);
  expect(callsTo(fetchMock, ADD)).toHaveLength(0);
  await act(async () => held.resolve(json({ items: [ADA, BEA], total: 2, next_cursor: null })));
  await waitFor(() => expect(screen.getByRole("button", { name: "Add" })).toHaveProperty("disabled", false));
});
