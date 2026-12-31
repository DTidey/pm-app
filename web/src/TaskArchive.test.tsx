// Packet 157 AC10 and AC11 (I4-12a): the archive and restore control of the task page and the
// D-06 labels. AT-27 (tasks), AT-38 (no control for a viewer), AT-78 (the conflict state).
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { ArchiveLabels } from "./ArchiveLabels";
import { ARCHIVE_CONFLICT_MESSAGE, ARCHIVE_FAILED_MESSAGE, ARCHIVE_RETRY_MESSAGE } from "./TaskArchive";
import { TaskDetail } from "./TaskDetail";
import type { TaskDetail as Task } from "./taskApi";
import { CONTRIBUTOR, PLATFORM, PROJECT_ID, VIEWER, callsTo, headersOf, json, stubApi } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000157";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const ARCHIVE = `POST /api/v1/tasks/${TASK_ID}/archive`;
const RESTORE = `POST /api/v1/tasks/${TASK_ID}/restore`;
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const TEAMS = "GET /api/v1/teams?limit=200";
const LINK_OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-157",
    title: "Close the books",
    description: null,
    status: "done",
    archived: false,
    archive_labels: [],
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    team: PLATFORM,
    assignees: [ADA],
    detail_revision: 1,
    workflow_revision: 2,
    scope_revision: 4,
    change_revision: 3,
    updated_by: ADA,
    ...extra,
  };
}

const ARCHIVED = { archived: true, archive_labels: ["archived" as const], scope_revision: 5 };

// Answers in order. The last answer repeats.
function answers(...bodies: unknown[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function stub(extra: Record<string, () => Response | Promise<Response>> = {}, first: Task = task()) {
  return stubApi({
    [TASK]: answers(first),
    [ACTIVITY]: answers({ items: [], total: 0, next_cursor: null }),
    [CANDIDATES]: answers({ items: [ADA], total: 1, next_cursor: null }),
    [TEAMS]: answers({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
    [LINK_OPTIONS]: answers({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ...extra,
  });
}

function renderTask(me: Me = CONTRIBUTOR) {
  return render(<TaskDetail taskId={TASK_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function openDialog(name: string) {
  fireEvent.click(await screen.findByRole("button", { name }));
  return screen.findByRole("dialog");
}

// AC10 (AC-14, AT-27): Archive asks for a confirmation, then sends the scope revision in
// `If-Match`. The saved task shows "Archived" and offers Restore
test("archive with confirmation sends the scope revision", async () => {
  const fetchMock = stub({ [ARCHIVE]: () => json(task(ARCHIVED)), [TASK]: answers(task(), task(ARCHIVED)) });
  renderTask();
  const dialog = await openDialog("Archive task");
  expect(within(dialog).getByText(/leaves its boards/)).toBeTruthy();
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(0);
  fireEvent.click(within(dialog).getByRole("button", { name: "Archive task" }));
  expect(await screen.findByText("Task archived.")).toBeTruthy();
  const [call] = callsTo(fetchMock, ARCHIVE);
  expect(headersOf(call)["If-Match"]).toBe('"4"');
  expect(await screen.findByRole("button", { name: "Restore task" })).toBeTruthy();
  expect(screen.getByText("Archived")).toBeTruthy();
  expect(screen.queryByRole("dialog")).toBeNull();
});

// AC10: Cancel sends nothing
test("cancel sends nothing", async () => {
  const fetchMock = stub();
  renderTask();
  const dialog = await openDialog("Archive task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(0);
});

// AC10 (AT-95.14): Restore of an archived task names the bottom of the column. Inside an archived
// project the Dialog says that the task stays off the boards
test("restore texts", async () => {
  const fetchMock = stub({ [RESTORE]: () => json(task()), [TASK]: answers(task(ARCHIVED), task()) });
  renderTask();
  let dialog = await openDialog("Restore task");
  expect(within(dialog).getByText(/bottom of its column/)).toBeTruthy();
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore task" }));
  expect(await screen.findByText("Task restored.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, RESTORE)[0])["If-Match"]).toBe('"5"');
  cleanup();
  vi.unstubAllGlobals();
  const both = task({ archived: true, archive_labels: ["archived", "project_archived"] });
  stub({}, both);
  renderTask();
  dialog = await openDialog("Restore task");
  expect(within(dialog).getByText(/stays off the boards while its project is archived/)).toBeTruthy();
});

// AC10 (CON-01, AT-78): a stale scope revision closes the Dialog, shows the current task from the
// 409 body and the conflict message
test("conflict shows the current task", async () => {
  const current = task(ARCHIVED);
  stub({
    [ARCHIVE]: () => json({ type: "revision_conflict", title: "t", status: 409, current }, 409),
    [TASK]: answers(task(), current),
  });
  renderTask();
  const dialog = await openDialog("Archive task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Archive task" }));
  expect(await screen.findByText(ARCHIVE_CONFLICT_MESSAGE)).toBeTruthy();
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(await screen.findByRole("button", { name: "Restore task" })).toBeTruthy();
});

// AC10 (DEC-62.15): a retryable 503 keeps the Dialog open with the retry message and a Try again
// button. The second try succeeds
test("503 keeps the dialog and retries", async () => {
  let calls = 0;
  const fetchMock = stub({
    [ARCHIVE]: () =>
      ++calls === 1
        ? json({ type: "write_conflict_retry", title: "t", status: 503 }, 503)
        : json(task(ARCHIVED)),
    [TASK]: answers(task(), task(ARCHIVED)),
  });
  renderTask();
  const dialog = await openDialog("Archive task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Archive task" }));
  expect(await within(dialog).findByText(ARCHIVE_RETRY_MESSAGE)).toBeTruthy();
  fireEvent.click(within(dialog).getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("Task archived.")).toBeTruthy();
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(2);
});

// AC10: an unchanged request (another tab archived the task first) closes the Dialog and reloads
test("unchanged answer reloads", async () => {
  const fetchMock = stub({
    [ARCHIVE]: () => json({ type: "task_already_archived", title: "t", status: 422 }, 422),
    [TASK]: answers(task(), task(ARCHIVED)),
  });
  renderTask();
  const dialog = await openDialog("Archive task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Archive task" }));
  expect(await screen.findByText(/already archived/)).toBeTruthy();
  expect(await screen.findByRole("button", { name: "Restore task" })).toBeTruthy();
  expect(callsTo(fetchMock, TASK).length).toBeGreaterThan(1);
});

// AC10 (AT-38, AC-02): a Portfolio viewer sees no control, also with a task answer
test("no control for a viewer", async () => {
  stub();
  renderTask(VIEWER);
  expect(await screen.findByRole("heading", { level: 2, name: "Close the books (T-157)" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Archive task" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Restore task" })).toBeNull();
});

// AC11 (D-06): the labels in place of "(archived)": none, one or both, as text
test.each([
  [[], []],
  [["archived"], ["Archived"]],
  [["project_archived"], ["Project archived"]],
  [["archived", "project_archived"], ["Archived", "Project archived"]],
] as const)("labels %j", (labels, texts) => {
  const { container } = render(<ArchiveLabels labels={[...labels]} />);
  expect([...container.querySelectorAll("span span, span[data-slot]")].map((n) => n.textContent)).toEqual([...texts]);
});

// AC11 (D-06): the task page shows both labels and never the old "(archived)" text
test("task page labels", async () => {
  stub({}, task({ archived: true, archive_labels: ["archived", "project_archived"] }));
  renderTask();
  expect(await screen.findByText("Project archived")).toBeTruthy();
  expect(screen.getByText("Archived")).toBeTruthy();
  expect(document.body.textContent).not.toContain("(archived)");
});

// AC10 (AT-27.17, AT-27.18): the page of an archived task offers Restore and no other write
// control. The page of an unarchived task keeps Edit
test("AT-27.17, AT-27.18: an archived task page offers Restore only", async () => {
  stub({}, task(ARCHIVED));
  renderTask();
  expect(await screen.findByRole("button", { name: "Restore task" })).toBeTruthy();
  const names = screen.getAllByRole("button").map((button) => button.textContent);
  expect(names).toEqual(["Restore task"]);
  cleanup();
  vi.unstubAllGlobals();
  stub();
  renderTask();
  expect(await screen.findByRole("button", { name: "Edit" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Archive task" })).toBeTruthy();
});

// AC10 (LIF-02, D-06): a task of an archived project offers Archive and no other write control
test("a task of an archived project offers Archive only", async () => {
  stub({}, task({ archive_labels: ["project_archived"] }));
  renderTask();
  expect(await screen.findByRole("button", { name: "Archive task" })).toBeTruthy();
  expect(screen.getAllByRole("button").map((button) => button.textContent)).toEqual(["Archive task"]);
});

// AC10: a 403 closes the Dialog and shows the denial message of the action
test("forbidden closes the dialog with the denial", async () => {
  stub({
    [ARCHIVE]: () => json({ type: "forbidden", title: "t", status: 403 }, 403),
    [TASK]: answers(task()),
  });
  renderTask();
  const dialog = await openDialog("Archive task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Archive task" }));
  expect(await screen.findByText("You cannot archive this task.")).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});

// AC10: a failure that is not retryable (a 500, or a 503 without `write_conflict_retry`) keeps
// the Dialog open with the generic message. The button keeps its label, so no "Try again" shows
test.each([
  [500, {}],
  [503, { type: "other" }],
])("generic failure %i keeps the dialog open", async (status, body) => {
  const fetchMock = stub({ [RESTORE]: () => json(body, status) }, task(ARCHIVED));
  renderTask();
  const dialog = await openDialog("Restore task");
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore task" }));
  expect(await within(dialog).findByText(ARCHIVE_FAILED_MESSAGE)).toBeTruthy();
  expect(screen.getByRole("dialog")).toBeTruthy();
  expect(within(dialog).getByRole("button", { name: "Restore task" })).toBeTruthy();
  expect(within(dialog).queryByRole("button", { name: "Try again" })).toBeNull();
  expect(callsTo(fetchMock, RESTORE)).toHaveLength(1);
});
