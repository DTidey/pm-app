// Packet 043 AC15: the project-link control of the task page (AC-15, KX-07). AT-105 second case
// (web part): the confirmation shows the description that becomes visible to the readers of the
// organisation project before the move saves (03-access-control section 2.1).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { DiscussionPurgeContext } from "./discussionPurge";
import type { FieldValue, LinkDestination, ProjectLinkOptions, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { LINK_CONFLICT_MESSAGE } from "./TaskProjectLink";
import {
  CONTRIBUTOR,
  DATA,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  confirmedDiscussion,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000043";
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;
const LINK = `POST /api/v1/tasks/${TASK_ID}/project-link`;
const ORG_ID = "0190a000-0000-7000-8000-000000000002";
const RESTRICTED_ID = "0190a000-0000-7000-8000-000000000003";
const OWNER = { id: "0190d000-0000-7000-8000-000000000001", name: "Olive Owner" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-43",
    title: "Budget review",
    description: "Secret budget notes",
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Private budget" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: OWNER,
    ...extra,
  };
}

const ORGANISATION: LinkDestination = {
  project: { id: ORG_ID, display_id: "P-2", name: "Intranet refresh" },
  visibility: "organisation",
  owner: OWNER,
  people: [],
  teams: [],
  preview_token: "token-organisation",
};

const RESTRICTED: LinkDestination = {
  project: { id: RESTRICTED_ID, display_id: "P-3", name: "Research pipeline" },
  visibility: "restricted",
  owner: OWNER,
  people: [BEA],
  teams: [DATA],
  preview_token: "token-restricted",
};

function options(extra: Partial<ProjectLinkOptions> = {}): ProjectLinkOptions {
  return {
    team: PLATFORM,
    detach: true,
    destinations: [ORGANISATION, RESTRICTED],
    total: 2,
    detach_preview_token: "token-detach",
    detail_revision: 1,
    description: "Secret budget notes",
    comments: [],
    comment_total: 0,
    comments_next_cursor: null,
    ...extra,
  };
}

// Answers in order. The last answer repeats.
function answers(...bodies: unknown[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function stub(extra: Record<string, () => Response | Promise<Response>> = {}) {
  return stubApi({
    [TASK]: answers(task()),
    [ACTIVITY]: answers({ items: [], total: 0, next_cursor: null }),
    [CANDIDATES]: answers({ items: [], total: 0, next_cursor: null }),
    [OPTIONS]: answers(options()),
    ...extra,
  });
}

function renderTask(me: Me = CONTRIBUTOR) {
  const navigate = vi.fn();
  // Packet 077 round 4: these tests have no live client, so the subscription is confirmed here
  render(
    <DiscussionPurgeContext.Provider value={confirmedDiscussion(TASK_ID)}>
      <TaskDetail taskId={TASK_ID} me={me} navigate={navigate} onSignedOut={vi.fn()} />
    </DiscussionPurgeContext.Provider>,
  );
  return { navigate };
}

async function openForm() {
  fireEvent.click(await screen.findByRole("button", { name: "Change project" }));
  return screen.getByRole("form", { name: "Change project" });
}

function choose(form: HTMLElement, value: string) {
  fireEvent.change(within(form).getByLabelText("Move to"), { target: { value } });
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// AC15 (KX-07): no choices, no control. The options request is a background request.
test("no control without choices", async () => {
  const fetchMock = stub({ [OPTIONS]: answers(options({ detach: false, destinations: [], total: 0 })) });
  renderTask();
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS)).toHaveLength(1));
  expect(headersOf(callsTo(fetchMock, OPTIONS)[0])["X-PM-Interaction"]).toBeUndefined();
  expect(screen.queryByRole("button", { name: "Change project" })).toBeNull();
});

// AC15 (KX-07): a failed options answer shows no control. Packet 030 round 2: the route answers
// 404 only for a task that the user cannot read, and that 404 purges the page (TaskLost.test.tsx)
test("no control when the options fail", async () => {
  stub({ [OPTIONS]: () => json({ type: "error" }, 500) });
  renderTask();
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  await waitFor(() => expect(screen.queryByRole("button", { name: "Edit" })).toBeTruthy());
  expect(screen.queryByRole("button", { name: "Change project" })).toBeNull();
});

// AC15 (AC-02): a Portfolio viewer gets no control and sends no options request
test("viewer", async () => {
  const fetchMock = stub();
  renderTask(VIEWER);
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  expect(callsTo(fetchMock, OPTIONS)).toHaveLength(0);
  expect(screen.queryByRole("button", { name: "Change project" })).toBeNull();
});

// AC15 (AT-105 second case, section 2.1): from a restricted project to an organisation project,
// the confirmation shows the audience, the 01-work-management statements and the description
// before the move saves. Move task is off until a destination is chosen.
test("the confirmation shows what becomes visible", async () => {
  const fetchMock = stub();
  renderTask();
  const form = await openForm();
  expect(within(form).getByRole("button", { name: "Move task" })).toHaveProperty("disabled", true);
  expect(within(form).queryByText(/become visible/)).toBeNull();
  choose(form, ORG_ID);
  const preview = within(form).getByRole("region", { name: "Who can read the task after the move" });
  expect(within(preview).getByText(/All Contributors and service administrators/)).toBeTruthy();
  expect(
    within(preview).getByText("The task description, comments and activity become visible to this audience."),
  ).toBeTruthy();
  expect(
    within(preview).getByText("The move removes the task's values in the custom fields of Private budget."),
  ).toBeTruthy();
  expect(within(preview).getByText("Secret budget notes")).toBeTruthy();
  expect(callsTo(fetchMock, LINK)).toHaveLength(0);
});

// Packet 123 (CF-17, DEC-37.3): the task is in Intranet refresh (P1) with values in two P1 fields.
// The owner starts a move to Research (P2). The confirmation names both P1 fields and states that
// the move removes their values. It holds no value. It shows only after a destination is chosen,
// and the move saves only on Move task.
test("AT-123.2: the move confirmation states that the move removes the values of the named P1 fields", async () => {
  const p1 = { id: PROJECT_ID, display_id: "P-1", name: "Intranet refresh" };
  const research: LinkDestination = { ...RESTRICTED, project: { id: RESTRICTED_ID, display_id: "P-2", name: "Research" } };
  const removed = [
    { key: "f_intr01", label: "Intranet only" },
    { key: "f_intr02", label: "Budget code" },
  ];
  const value = (n: number, label: string, text: string): FieldValue => ({
    field_id: `0190f000-0000-7000-8000-00000000012${n}`,
    key: removed[n - 1].key,
    tier: "project",
    label,
    help_text: null,
    type: "text",
    settings: {},
    display_order: n,
    value: text,
  });
  const values = [value(1, "Intranet only", "Project value 7731"), value(2, "Budget code", "BC-0042")];
  const fetchMock = stub({
    [TASK]: answers(task({ project: p1, description: null, custom_fields: values })),
    [OPTIONS]: answers(
      options({ destinations: [research], total: 1, description: null, removed_fields: removed }),
    ),
  });
  renderTask({ ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name });
  const form = await openForm();
  const sentence = "The move removes the values of these fields of the current project: Intranet only, Budget code.";
  expect(within(form).queryByText(sentence)).toBeNull();
  choose(form, RESTRICTED_ID);
  const statement = within(form).getByText(sentence);
  // The values show in the Fields section of the page, but not in the confirmation
  expect(screen.getByText("Project value 7731")).toBeTruthy();
  expect(form.textContent).not.toContain("Project value 7731");
  expect(form.textContent).not.toContain("BC-0042");
  expect(statement.tagName).toBe("P");
  expect(callsTo(fetchMock, LINK)).toHaveLength(0);
  choose(form, "");
  expect(within(form).queryByText(sentence)).toBeNull();
});

// AC15: a restricted destination lists its owner, people, teams and administrators. Operational
// work lists the team members and administrators.
test("the audience of each destination", async () => {
  stub();
  renderTask();
  const form = await openForm();
  choose(form, RESTRICTED_ID);
  const preview = within(form).getByRole("region", { name: "Who can read the task after the move" });
  expect(within(preview).getByText("The owner: Olive Owner")).toBeTruthy();
  expect(within(preview).getByText("People with access: Bea Builder")).toBeTruthy();
  expect(within(preview).getByText("Contributor members of the teams: Data")).toBeTruthy();
  expect(within(preview).getByText("Service administrators")).toBeTruthy();
  choose(form, "operational");
  const operational = within(form).getByRole("region", { name: "Who can read the task after the move" });
  expect(within(operational).getByText("Contributor members of Platform")).toBeTruthy();
});

// AC15: Operational shows only with `detach`. An operational task has no CF-17 statement.
test("operational task choices", async () => {
  stub({
    [TASK]: answers(task({ project: null })),
    [OPTIONS]: answers(options({ detach: false, destinations: [ORGANISATION], total: 1 })),
  });
  renderTask();
  const form = await openForm();
  const select = within(form).getByLabelText("Move to");
  expect(within(select).queryByRole("option", { name: "Operational (no project)" })).toBeNull();
  choose(form, ORG_ID);
  expect(within(form).queryByText(/custom fields/)).toBeNull();
});

// AC15 (CON-01): Move task sends the destination with If-Match and the CSRF token, then the page
// reloads and says so
test("Move task saves the destination", async () => {
  const moved = task({ project: ORGANISATION.project, detail_revision: 2, scope_revision: 2 });
  const fetchMock = stub({ [TASK]: answers(task(), moved), [LINK]: answers(moved) });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText("Project changed.")).toBeTruthy();
  const [call] = callsTo(fetchMock, LINK);
  expect(bodyOf(call)).toEqual({ project_id: ORG_ID, preview_token: "token-organisation" });
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  expect(await screen.findByText("Intranet refresh (P-2)")).toBeTruthy();
  expect(screen.queryByRole("form", { name: "Change project" })).toBeNull();
  // the choices follow the new scope
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS)).toHaveLength(2));
});

// AC15: Operational sends null
test("Move task to operational work", async () => {
  const fetchMock = stub({ [LINK]: answers(task({ project: null, detail_revision: 2 })) });
  renderTask();
  const form = await openForm();
  choose(form, "operational");
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(callsTo(fetchMock, LINK)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, LINK)[0])).toEqual({ project_id: null, preview_token: "token-detach" });
});

// AC15 (KX-07): a conflict shows the current task and keeps the choice. The next confirmation
// uses the current revision.
test("conflict keeps the choice and confirms again", async () => {
  const theirs = task({ description: "Their notes", detail_revision: 2 });
  const linkAnswers = [
    json({ type: "revision_conflict", title: "x", status: 409, current: theirs }, 409),
    json(task({ project: ORGANISATION.project, detail_revision: 3 })),
  ];
  const fetchMock = stub({
    [TASK]: answers(task(), theirs),
    [OPTIONS]: answers(options(), options({ description: "Their notes", detail_revision: 2 })),
    [LINK]: () => linkAnswers.shift() ?? json({}, 500),
  });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText(LINK_CONFLICT_MESSAGE)).toBeTruthy();
  // Round 4: a conflict clears the choices, and the form comes back with the new options load.
  const again = await screen.findByRole("form", { name: "Change project" });
  expect(await within(again).findByText("Their notes")).toBeTruthy();
  expect(within(again).getByLabelText("Move to")).toHaveProperty("value", ORG_ID);
  fireEvent.click(within(again).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText("Project changed.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, LINK)[1])["If-Match"]).toBe('"2"');
});

// AC15 (section 2.1): a denial shows a non-disclosing message and reloads the choices
test("denied move", async () => {
  const fetchMock = stub({
    [LINK]: () => json({ type: "not_found", title: "The record was not found.", status: 404 }, 404),
    [OPTIONS]: answers(options(), options({ destinations: [RESTRICTED], total: 1 })),
  });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(
    await screen.findByText(
      "You cannot move this task to that project, or the task or the project is no longer available.",
    ),
  ).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS).length).toBeGreaterThanOrEqual(2));
  await waitFor(() =>
    expect(within(screen.getByRole("form", { name: "Change project" })).getByRole("button", { name: "Move task" })).toHaveProperty(
      "disabled",
      true,
    ),
  );
});

// AC15: Cancel closes the form and sends nothing
test("cancel", async () => {
  const fetchMock = stub();
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Cancel" }));
  expect(screen.queryByRole("form", { name: "Change project" })).toBeNull();
  expect(callsTo(fetchMock, LINK)).toHaveLength(0);
});

// AC15 adversarial: more destinations than the list holds are named, and HTML in a project
// name is text
test("a long list and HTML in a name", async () => {
  const odd = { ...ORGANISATION, project: { ...ORGANISATION.project, name: "<b>Bold</b>" } };
  stub({ [OPTIONS]: answers(options({ destinations: [odd], total: 250 })) });
  renderTask();
  const form = await openForm();
  expect(within(form).getByText("The list shows the first 1 of 250 projects.")).toBeTruthy();
  expect(within(form).getByRole("option", { name: "<b>Bold</b> (P-2)" })).toBeTruthy();
  expect(form.querySelector("b")).toBeNull();
});

// AC15 (ACT-01): the activity names the old and the new project, redacted when hidden
test("the activity entry of a project change", async () => {
  const entry = {
    id: "a2",
    occurred_at: "2026-12-11T10:00:00Z",
    actor: OWNER,
    action: "task.project_changed",
    from_project: { id: null, display_id: null, name: null },
    to_project: null,
  };
  stub({ [ACTIVITY]: answers({ items: [entry], total: 1, next_cursor: null }) });
  renderTask();
  expect(
    await screen.findByText(/Changed the project from a project you cannot see to Operational\./),
  ).toBeTruthy();
});

// Round 2 (finding 2): the choices depend on ownership, memberships and grants, which the task
// fields do not show. A focus reload with unchanged task details asks again and shows the answer.
test("a focus reload refreshes the choices", async () => {
  const fetchMock = stub({
    [OPTIONS]: answers(options(), options({ detach: false, destinations: [], total: 0 })),
  });
  renderTask();
  expect(await screen.findByRole("button", { name: "Change project" })).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS)).toHaveLength(2));
  await waitFor(() => expect(screen.queryByRole("button", { name: "Change project" })).toBeNull());
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
});

// Round 2 (finding 2): each answer belongs to the load that asked for it. An older answer that
// arrives after a newer one changes nothing.
test("a stale choices answer is discarded", async () => {
  const held = deferred();
  const answersInOrder: (() => Response | Promise<Response>)[] = [
    () => held.promise,
    () => json(options({ detach: false, destinations: [RESTRICTED], total: 1 })),
  ];
  stub({ [OPTIONS]: () => (answersInOrder.shift() ?? (() => json({}, 500)))() });
  renderTask();
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  await act(async () => window.dispatchEvent(new Event("focus")));
  const form = await openForm();
  await act(async () => held.resolve(json(options())));
  const select = within(form).getByLabelText("Move to");
  expect(within(select).queryByRole("option", { name: "Intranet refresh (P-2)" })).toBeNull();
  expect(within(select).getByRole("option", { name: "Research pipeline (P-3)" })).toBeTruthy();
});

// Round 2 (finding 4): the answer of a denied move stays visible when the refreshed choices are
// empty and the control goes
test("a denial stays visible after an empty refresh", async () => {
  stub({
    [LINK]: () => json({ type: "not_found", title: "The record was not found.", status: 404 }, 404),
    [OPTIONS]: answers(options(), options({ detach: false, destinations: [], total: 0 })),
  });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(screen.queryByRole("form", { name: "Change project" })).toBeNull());
  expect(screen.getByRole("alert").textContent).toBe(
    "You cannot move this task to that project, or the task or the project is no longer available.",
  );
});

// Round 2 (finding 4): a failed refresh after a denial also keeps the answer
test("a denial stays visible after a failed refresh", async () => {
  stub({
    [LINK]: () => json({ type: "not_found", title: "The record was not found.", status: 404 }, 404),
    [OPTIONS]: (() => {
      let first = true;
      return () => {
        if (first) {
          first = false;
          return json(options());
        }
        return json({}, 500);
      };
    })(),
  });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(screen.queryByRole("button", { name: "Change project" })).toBeNull());
  expect(screen.getByRole("alert").textContent).toMatch(/You cannot move this task/);
});

// Round 2 (finding 3): an owner who reads no task and a retired team are not in the audience
test("the audience leaves out people who read no task", async () => {
  const noOwner = { ...RESTRICTED, owner: null, people: [], teams: [] };
  stub({ [OPTIONS]: answers(options({ team: null, destinations: [noOwner], total: 1 })) });
  renderTask();
  const form = await openForm();
  choose(form, RESTRICTED_ID);
  const preview = within(form).getByRole("region", { name: "Who can read the task after the move" });
  expect(within(preview).queryByText(/The owner/)).toBeNull();
  expect(within(preview).getByText("Service administrators")).toBeTruthy();
  choose(form, "operational");
  const operational = within(form).getByRole("region", { name: "Who can read the task after the move" });
  expect(within(operational).queryByText(/Contributor members/)).toBeNull();
  expect(within(operational).getByText("Service administrators")).toBeTruthy();
});

// Round 2 (finding 6, packet 024): Back to board returns to the board that opened the task, with
// its filters, after a move and after a detachment
test.each([
  ["move", ORG_ID],
  ["detach", "operational"],
])("Back to board after a %s", async (_case, destination) => {
  const query = `sort=title&dir=desc`;
  window.history.replaceState({ projectId: PROJECT_ID, query }, "", `/tasks/${TASK_ID}`);
  const moved = task({
    project: destination === ORG_ID ? ORGANISATION.project : null,
    detail_revision: 2,
  });
  stub({ [TASK]: answers(task(), moved), [LINK]: answers(moved) });
  const { navigate } = renderTask();
  const form = await openForm();
  choose(form, destination);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText("Project changed.")).toBeTruthy();
  const link = screen.getByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}?${query}`);
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(`/projects/${PROJECT_ID}?${query}`, { projectId: PROJECT_ID, query });
});

// Round 2 (finding 6): without a board state, a moved task links to its new board, and a
// detached task to the project list
test("Back link without a board state follows the task", async () => {
  const moved = task({ project: null, detail_revision: 2 });
  stub({ [TASK]: answers(task(), moved), [LINK]: answers(moved) });
  renderTask();
  expect(await screen.findByRole("link", { name: "Back to board" })).toBeTruthy();
  const form = await openForm();
  choose(form, "operational");
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByRole("link", { name: "All projects" })).toBeTruthy();
});

// Round 3 (finding 1, AC-15, section 2.1): another tab changes the team from Platform to Data. A
// focus reload shows the new task, and its choices are held. The old list names Platform, so the
// preview goes, Move task is off and no write is sent. The choices of the new load enable it.
test("a reload after a team change holds the confirmation until its choices arrive", async () => {
  const held = deferred();
  const optionAnswers: (() => Response | Promise<Response>)[] = [() => json(options()), () => held.promise];
  const fetchMock = stub({
    [TASK]: answers(task(), task({ team: DATA, detail_revision: 2 })),
    [OPTIONS]: () => (optionAnswers.shift() ?? (() => json({}, 500)))(),
  });
  renderTask();
  const form = await openForm();
  choose(form, "operational");
  expect(within(form).getByText("Contributor members of Platform")).toBeTruthy();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS)).toHaveLength(2));
  expect(within(form).getByText("The choices are being refreshed.")).toBeTruthy();
  expect(within(form).queryByText(/Contributor members of/)).toBeNull();
  const confirm = within(form).getByRole("button", { name: "Move task" });
  expect(confirm).toHaveProperty("disabled", true);
  fireEvent.submit(form);
  fireEvent.click(confirm);
  expect(callsTo(fetchMock, LINK)).toHaveLength(0);
  await act(async () => held.resolve(json(options({ team: DATA }))));
  expect(await within(form).findByText("Contributor members of Data")).toBeTruthy();
  expect(within(form).getByRole("button", { name: "Move task" })).toHaveProperty("disabled", false);
  expect(within(form).queryByText("The choices are being refreshed.")).toBeNull();
});

// Round 3 (finding 3, packet 024): Back, then Forward, remounts the task page after a move or a
// detachment. The history entry keeps the opening board, so Back to board still returns there
// with its filters.
test.each([
  ["move", ORG_ID],
  ["detach", "operational"],
])("Back to board survives a remount after a %s", async (_case, destination) => {
  const query = "sort=title&dir=desc";
  window.history.replaceState({ projectId: PROJECT_ID, query }, "", `/tasks/${TASK_ID}`);
  const moved = task({ project: destination === ORG_ID ? ORGANISATION.project : null, detail_revision: 2 });
  stub({ [TASK]: answers(task(), moved), [LINK]: answers(moved) });
  renderTask();
  const form = await openForm();
  choose(form, destination);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText("Project changed.")).toBeTruthy();
  cleanup();
  vi.unstubAllGlobals();
  stub({ [TASK]: answers(moved), [LINK]: answers(moved) });
  const { navigate } = renderTask();
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  const link = screen.getByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}?${query}`);
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(`/projects/${PROJECT_ID}?${query}`, { projectId: PROJECT_ID, query });
});

// Round 3 adversarial: an entry that names another task gives no opening board
test("an opening board of another task is ignored", async () => {
  window.history.replaceState(
    { projectId: PROJECT_ID, query: "sort=title", openingTaskId: "other", openingProjectId: ORG_ID },
    "",
    `/tasks/${TASK_ID}`,
  );
  stub();
  renderTask();
  await screen.findByRole("heading", { name: "Budget review (T-43)" });
  const link = screen.getByRole("link", { name: "Back to board" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}?sort=title&dir=asc`);
  await waitFor(() =>
    expect(window.history.state).toMatchObject({ openingTaskId: TASK_ID, openingProjectId: PROJECT_ID }),
  );
});

// Round 4 (PM-84 A): a denied move, then a failed task reload. The old choices and the preview
// go, nothing stale shows while no options load succeeds, and the denial stays visible.
test("a denied move with a failed reload shows no stale choices", async () => {
  const optionAnswers: (() => Response)[] = [() => json(options())];
  const fetchMock = stub({
    [TASK]: (() => {
      let first = true;
      return () => {
        if (first) {
          first = false;
          return json(task());
        }
        return json({}, 500);
      };
    })(),
    [LINK]: () => json({ type: "not_found", title: "The record was not found.", status: 404 }, 404),
    [OPTIONS]: () => (optionAnswers.shift() ?? (() => json({}, 500)))(),
  });
  renderTask();
  const form = await openForm();
  choose(form, ORG_ID);
  expect(within(form).getByText(/All Contributors and service administrators/)).toBeTruthy();
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS)).toHaveLength(2));
  await waitFor(() => expect(screen.queryByRole("form", { name: "Change project" })).toBeNull());
  expect(screen.queryByText(/All Contributors and service administrators/)).toBeNull();
  expect(screen.queryByRole("button", { name: "Change project" })).toBeNull();
  expect(screen.getByText(/The task did not reload/)).toBeTruthy();
  expect(
    screen.getByText("You cannot move this task to that project, or the task or the project is no longer available."),
  ).toBeTruthy();
  expect(callsTo(fetchMock, LINK)).toHaveLength(1);
});
