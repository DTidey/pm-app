// Packet 167 (I4-13, spec 147 section e): the archived task lists and their restore controls, the
// "Include archived" switch of search and My tasks, the counts by scope on the project list and
// the project page, and the notice of the board of an archived project. AT-121.65 (labels),
// AT-25.9 and AT-25.10 (notice and scope choice), DEC-62.5, DEC-62.6, DEC-62.7, AC-29 rule 10.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import type { ArchivedTask } from "./archiveViewsApi";
import { ArchivedTasks, RESTORE_MESSAGES } from "./ArchivedTasks";
import { Board } from "./Board";
import { MyTasks } from "./MyTasks";
import { ProjectCountScope } from "./ProjectCountScope";
import { ProjectList } from "./ProjectList";
import type { ProjectDetail } from "./projectsApi";
import { Search } from "./Search";
import {
  CONTRIBUTOR,
  NOT_RATED_RAG,
  OWNER,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TEAM_ID = PLATFORM.id;
const PROJECT_LIST_KEY = `GET /api/v1/projects/${PROJECT_ID}/archived-tasks?limit=50`;
const TEAM_LIST_KEY = `GET /api/v1/teams/${TEAM_ID}/archived-tasks?limit=50`;

function archived(n: number, extra: Partial<ArchivedTask> = {}): ArchivedTask {
  return {
    id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    display_id: `T-${n}`,
    title: `Task ${n}`,
    status: "done",
    team: PLATFORM,
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    archive_labels: ["archived"],
    scope_revision: 3,
    can_restore: true,
    ...extra,
  };
}

function pageOf<T>(items: T[], next: string | null = null) {
  return { items, total: items.length, next_cursor: next };
}

// Answers in order. The last answer repeats.
function answers(...bodies: object[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

beforeEach(() => {
  window.history.replaceState(null, "", "/");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderList(entry: "projects" | "teams" = "projects", me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn();
  const id = entry === "projects" ? PROJECT_ID : TEAM_ID;
  render(<ArchivedTasks entry={entry} id={id} me={me} navigate={vi.fn()} onSignedOut={onSignedOut} />);
  return { onSignedOut };
}

function rowOf(displayId: string): HTMLElement {
  const cell = screen.getByText(displayId);
  const row = cell.closest("tr");
  if (row === null) {
    throw new Error(`no row for ${displayId}`);
  }
  return row;
}

// AC7 (AT-121.65, D-06 labels): each row shows its labels, a link to the task page and the restore
// control that its permission allows
test("the project list shows labels and restore controls", async () => {
  stubApi({
    [PROJECT_LIST_KEY]: () =>
      json(
        pageOf([
          archived(5),
          archived(4, { archive_labels: ["project_archived"], can_restore: false }),
          archived(3, { archive_labels: ["archived", "project_archived"] }),
        ]),
      ),
  });
  renderList();
  await screen.findByText("T-5");
  const own = within(rowOf("T-5"));
  expect(own.getByText("Archived")).toBeTruthy();
  expect(own.getByRole("link", { name: "Task 5" }).getAttribute("href")).toBe("/tasks/0190c000-0000-7000-8000-000000000005");
  expect(own.getByRole("button", { name: "Restore T-5" })).toBeTruthy();
  const parent = within(rowOf("T-4"));
  expect(parent.getByText("Project archived")).toBeTruthy();
  expect(parent.queryByRole("button")).toBeNull();
  expect(parent.getByText("Restore the project")).toBeTruthy();
  const both = within(rowOf("T-3"));
  expect(both.getByText("Archived")).toBeTruthy();
  expect(both.getByText("Project archived")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Project overview" })).toBeTruthy();
})

// AC7 (AC-14, CON-01): Restore sends the scope revision of the row, the row shows its pending
// state, and the list reads again after the answer
test("restore sends If-Match and reads the list again", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [TEAM_LIST_KEY]: answers(pageOf([archived(5, { project: null })]), pageOf([])),
    [`POST /api/v1/tasks/${archived(5).id}/restore`]: () => held.promise,
  });
  renderList("teams");
  expect(await screen.findByText("Operational")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Restore T-5" }));
  const pending = await screen.findByRole("button", { name: "Restore T-5" });
  expect(pending.getAttribute("aria-disabled")).toBe("true");
  expect(pending.textContent).toBe("Restoring");
  // A second press while pending sends nothing.
  fireEvent.click(pending);
  held.resolve(json({}));
  expect(await screen.findByText("T-5 restored.")).toBeTruthy();
  expect(await screen.findByText("No archived tasks.")).toBeTruthy();
  const posts = callsTo(fetchMock, `POST /api/v1/tasks/${archived(5).id}/restore`);
  expect(posts).toHaveLength(1);
  expect(headersOf(posts[0])["If-Match"]).toBe('"3"');
  expect(callsTo(fetchMock, TEAM_LIST_KEY)).toHaveLength(2);
})

// AC7 (adversarial, CON-01): a conflict and a refusal show their message and read the list again.
// A retryable 503 and a failure keep the row. Round 2: one row for each result kind that
// `ArchivedTasks.tsx` maps to a message.
test.each([
  ["conflict", json({ type: "revision_conflict", title: "x", status: 409 }, 409), RESTORE_MESSAGES.conflict, 2],
  ["unchanged", json({ type: "task_not_archived", title: "x", status: 422 }, 422), RESTORE_MESSAGES.unchanged, 2],
  ["denied", json({ type: "forbidden", title: "x", status: 403 }, 403), RESTORE_MESSAGES.denied, 2],
  ["not-found", json({ type: "not_found", title: "x", status: 404 }, 404), RESTORE_MESSAGES.denied, 2],
  ["busy", json({ type: "write_conflict_retry", title: "x", status: 503 }, 503), RESTORE_MESSAGES.retry, 1],
  ["failed", json({ type: "internal", title: "x", status: 500 }, 500), RESTORE_MESSAGES.failed, 1],
])("a %s restore shows its message", async (_name, response, message, reads) => {
  const fetchMock = stubApi({
    [PROJECT_LIST_KEY]: () => json(pageOf([archived(5)])),
    [`POST /api/v1/tasks/${archived(5).id}/restore`]: () => response.clone(),
  });
  renderList();
  fireEvent.click(await screen.findByRole("button", { name: "Restore T-5" }));
  expect(await screen.findByText(message)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_LIST_KEY)).toHaveLength(reads));
  expect(screen.getByRole("button", { name: "Restore T-5" })).toBeTruthy();
})

// AC7 (AC-02): a refused list shows no rows
test("a refused list shows the refusal", async () => {
  stubApi({ [PROJECT_LIST_KEY]: () => json({ type: "forbidden", title: "x", status: 403 }, 403) });
  renderList();
  expect(await screen.findByText("You cannot read these archived tasks.")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
})

// AC7: Load more sends the cursor of the shown page
test("load more reads the next page", async () => {
  const fetchMock = stubApi({
    [PROJECT_LIST_KEY]: () => json(pageOf([archived(9)], "next-1")),
    [`${PROJECT_LIST_KEY}&cursor=next-1`]: () => json(pageOf([archived(8)])),
  });
  renderList();
  fireEvent.click(await screen.findByRole("button", { name: "Load more" }));
  expect(await screen.findByText("T-8")).toBeTruthy();
  expect(screen.getByText("T-9")).toBeTruthy();
  expect(callsTo(fetchMock, `${PROJECT_LIST_KEY}&cursor=next-1`)).toHaveLength(1);
})

// ---- The "Include archived" switch (DEC-62.5, AC-29 rule 10) ----

const SEARCH_KEY = "GET /api/v1/search?q=pilot&limit=50";

// AC8 (FND-01): the switch reads the results again with the scope. The address holds the value
// only, never the term
test("search switch sends the scope and keeps the term out of the address", async () => {
  window.history.replaceState(null, "", "/search");
  const fetchMock = stubApi({
    [SEARCH_KEY]: () => json(pageOf([])),
    [`${SEARCH_KEY}&archive_scope=include_archived`]: () =>
      json(pageOf([{ type: "project", id: PROJECT_ID, display_id: "P-7", name: "Old pilot", archived: true }])),
  });
  render(<Search term="pilot" readsTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  const box = await screen.findByRole("checkbox", { name: "Include archived" });
  expect((box as HTMLInputElement).checked).toBe(false);
  fireEvent.click(box);
  expect(await screen.findByText("Project archived")).toBeTruthy();
  expect(window.location.search).toBe("?archive_scope=include_archived");
  expect(window.location.href).not.toContain("pilot");
  fireEvent.click(box);
  await waitFor(() => expect(window.location.search).toBe(""));
  expect(callsTo(fetchMock, SEARCH_KEY)).toHaveLength(2);
})

// AC8 (adversarial): an address with the value checks the switch and sends the scope at once
test("search reads the switch from the address", async () => {
  window.history.replaceState(null, "", "/search?archive_scope=include_archived");
  const fetchMock = stubApi({ [`${SEARCH_KEY}&archive_scope=include_archived`]: () => json(pageOf([])) });
  render(<Search term="pilot" readsTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  const box = await screen.findByRole("checkbox", { name: "Include archived" });
  expect((box as HTMLInputElement).checked).toBe(true);
  await waitFor(() => expect(callsTo(fetchMock, `${SEARCH_KEY}&archive_scope=include_archived`)).toHaveLength(1));
  expect(callsTo(fetchMock, SEARCH_KEY)).toHaveLength(0);
})

// AC8, round 2: a new search from the search page keeps the switch of the address. A new search
// from another screen opens "/search" with no query, so the switch starts unchecked.
test.each([
  ["/search?archive_scope=include_archived", true],
  ["/search", false],
])("a new search at %s keeps the switch of the address", async (address, checked) => {
  window.history.replaceState(null, "", address);
  const scoped = `GET /api/v1/search?q=second&limit=50${checked ? "&archive_scope=include_archived" : ""}`;
  const fetchMock = stubApi({
    [`${SEARCH_KEY}&archive_scope=include_archived`]: () => json(pageOf([])),
    [SEARCH_KEY]: () => json(pageOf([])),
    [scoped]: () => json(pageOf([])),
  });
  const view = render(<Search key="1" term="pilot" readsTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByRole("checkbox", { name: "Include archived" });
  // The App remounts the results with a new key for each search.
  view.rerender(<Search key="2" term="second" readsTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  const box = await screen.findByRole("checkbox", { name: "Include archived" });
  expect((box as HTMLInputElement).checked).toBe(checked);
  await waitFor(() => expect(callsTo(fetchMock, scoped)).toHaveLength(1));
  expect(window.location.search).toBe(checked ? "?archive_scope=include_archived" : "");
})

const MY_LIST = "GET /api/v1/my-tasks?limit=50";
const MY_OPTIONS = "GET /api/v1/my-tasks/filter-options";
const NO_OPTIONS = { teams: [], projects: [] };

// AC8 (MY-01): the switch adds the scope to the address, the list read and the options read
test("my tasks switch sends the scope", async () => {
  window.history.replaceState(null, "", "/my-tasks");
  const fetchMock = stubApi({
    [MY_LIST]: () => json(pageOf([])),
    [MY_OPTIONS]: () => json(NO_OPTIONS),
    ["GET /api/v1/my-tasks?archive_scope=include_archived&limit=50"]: () =>
      json(
        pageOf([
          { id: "t1", display_id: "T-1", title: "Old work", status: "done", team: PLATFORM, project: null, archive_labels: ["archived"] },
        ]),
      ),
    [`${MY_OPTIONS}?archive_scope=include_archived`]: () => json(NO_OPTIONS),
  });
  render(<MyTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("checkbox", { name: "Include archived" }));
  expect(await screen.findByText("Old work")).toBeTruthy();
  expect(screen.getByText("Archived")).toBeTruthy();
  expect(window.location.search).toBe("?archive_scope=include_archived");
  await waitFor(() => expect(callsTo(fetchMock, `${MY_OPTIONS}?archive_scope=include_archived`)).toHaveLength(1));
  // Clear filters also clears the switch.
  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() => expect(window.location.search).toBe(""));
  expect((screen.getByRole("checkbox", { name: "Include archived" }) as HTMLInputElement).checked).toBe(false);
})

// AC8, round 2 (D-06 filter choices): a project filter that only Include archived offers leaves
// the filter when the switch is unticked, so no hidden filter empties the list
test("unticking the switch drops a project filter that the options no longer offer", async () => {
  const old = { id: "0190a000-0000-7000-8000-0000000000aa", display_id: "P-9", name: "Old pilot" };
  window.history.replaceState(null, "", `/my-tasks?project=${old.id}&archive_scope=include_archived`);
  const fetchMock = stubApi({
    [`GET /api/v1/my-tasks?project=${old.id}&archive_scope=include_archived&limit=50`]: () => json(pageOf([])),
    [`${MY_OPTIONS}?archive_scope=include_archived`]: () => json({ teams: [PLATFORM], projects: [old] }),
    [MY_OPTIONS]: () => json({ teams: [PLATFORM], projects: [] }),
    [MY_LIST]: () => json(pageOf([])),
    [`GET /api/v1/my-tasks?project=${old.id}&limit=50`]: () => json(pageOf([])),
  });
  render(<MyTasks navigate={vi.fn()} onSignedOut={vi.fn()} />);
  expect(await screen.findByRole("checkbox", { name: "Old pilot (P-9)" })).toBeTruthy();
  fireEvent.click(screen.getByRole("checkbox", { name: "Include archived" }));
  await waitFor(() => expect(window.location.search).toBe(""));
  await waitFor(() => expect(callsTo(fetchMock, MY_LIST)).toHaveLength(1));
  expect(screen.queryByRole("checkbox", { name: "Old pilot (P-9)" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Clear filters" })).toBeNull();
})

// ---- Counts by scope (DEC-62.7) ----

const DETAIL: ProjectDetail = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Old pilot",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "completed",
  archived: true,
  description: null,
  start_date: null,
  target_date: null,
  priority: "medium",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
  rag: NOT_RATED_RAG,
} as ProjectDetail;

function countCells(): string[] {
  const table = screen.getByRole("table");
  return [...table.querySelectorAll("td")].map((cell) => cell.textContent ?? "");
}

// AC9 (AT-25.10, DEC-62.7): Unarchived only uses the page counts. Another scope reads the project
// again with the scope and shows its counts
test("the project page counts follow the scope choice", async () => {
  const key = `GET /api/v1/projects/${PROJECT_ID}?archive_scope=include_archived`;
  const fetchMock = stubApi({
    [key]: () => json({ ...DETAIL, task_counts: { todo: 2, in_progress: 0, blocked: 1, done: 4 } }),
  });
  render(<ProjectCountScope project={DETAIL} onSignedOut={vi.fn()} />);
  expect(countCells()).toEqual(["0", "0", "0", "0"]);
  const choice = screen.getByRole("combobox", { name: "Archive scope" });
  fireEvent.change(choice, { target: { value: "include_archived" } });
  await waitFor(() => expect(countCells()).toEqual(["2", "0", "1", "4"]));
  fireEvent.change(choice, { target: { value: "unarchived_only" } });
  expect(countCells()).toEqual(["0", "0", "0", "0"]);
  expect(callsTo(fetchMock, key)).toHaveLength(1);
})

// AC9 (adversarial): a failed scope read shows an alert, never the counts of another scope
test("a failed scope read hides the counts", async () => {
  stubApi({
    [`GET /api/v1/projects/${PROJECT_ID}?archive_scope=archived_only`]: () => json({}, 500),
  });
  render(<ProjectCountScope project={DETAIL} onSignedOut={vi.fn()} />);
  fireEvent.change(screen.getByRole("combobox", { name: "Archive scope" }), { target: { value: "archived_only" } });
  expect(await screen.findByText("The counts did not load. Try Refresh.")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
})

// AC9 (DEC-62.7, AT-121.46): the project list reads the chosen scope and labels archived rows
test("the project list follows the scope choice", async () => {
  const row = { id: PROJECT_ID, display_id: "P-7", name: "Old pilot", lifecycle_status: "completed", archived: true, task_counts: { todo: 3, in_progress: 0, blocked: 0, done: 1 } };
  const fetchMock = stubApi({
    ["GET /api/v1/projects?limit=200"]: () => json(pageOf([])),
    ["GET /api/v1/projects?limit=200&archive_scope=archived_only"]: () => json(pageOf([row])),
  });
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  expect(await screen.findByText("No projects.")).toBeTruthy();
  fireEvent.change(screen.getByRole("combobox", { name: "Archive scope" }), { target: { value: "archived_only" } });
  expect(await screen.findByText("Old pilot")).toBeTruthy();
  expect(screen.getByText("Project archived")).toBeTruthy();
  expect(screen.getByText("3")).toBeTruthy();
  expect(callsTo(fetchMock, "GET /api/v1/projects?limit=200&archive_scope=archived_only")).toHaveLength(1);
})

// ---- The board of an archived project (D-06) ----

// AC10: the board names the archive and links to the project page. An open project has no notice
test.each([
  [true, 1],
  [false, 0],
])("the board notice of an archived project (%s)", async (isArchived, notices) => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const body = board([]);
  stubApi({
    [`GET /api/v1/projects/${PROJECT_ID}/board?done=recent`]: () =>
      json({ ...body, project: { ...body.project, archived: isArchived } }),
    ["GET /api/v1/teams?limit=200"]: () => json(pageOf([])),
  });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByRole("heading", { name: "Website relaunch (P-7)" });
  expect(screen.queryAllByText(/Its tasks are not on the board/)).toHaveLength(notices);
  expect(screen.queryAllByRole("link", { name: "Open the project page" })).toHaveLength(notices);
  expect(screen.getByRole("link", { name: "Archived tasks" }).getAttribute("href")).toBe(`/projects/${PROJECT_ID}/archived`);
})
