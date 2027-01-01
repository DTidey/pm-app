// Packet 166 AC11 (spec 147 section e, I4-12b): the archive and restore control of the project page
// and the archive entries of the project history. AT-27 (projects): the owner and administrators
// archive and restore. AT-38: a Portfolio viewer and a Contributor who does not own the project get
// no control. CON-01: the request sends the revision that the user saw. AT-62 (project archive): an
// `archive` frame reloads the open page.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import {
  PROJECT_ARCHIVE_CONFLICT_MESSAGE,
  PROJECT_ARCHIVE_FAILED_MESSAGE,
  PROJECT_ARCHIVE_RETRY_MESSAGE,
} from "./ProjectArchive";
import { ProjectOverview } from "./ProjectOverview";
import { ADMIN, CONTRIBUTOR, NOT_RATED_RAG, OWNER, PROJECT_ID, VIEWER, callsTo, headersOf, json, stubApi } from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const ARCHIVE = `POST /api/v1/projects/${PROJECT_ID}/archive`;
const RESTORE = `POST /api/v1/projects/${PROJECT_ID}/restore`;
const HISTORY = `GET /api/v1/projects/${PROJECT_ID}/history`;
const VIEW = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "completed",
  archived: false,
  description: null,
  start_date: null,
  target_date: null,
  priority: "high",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
  rag: NOT_RATED_RAG,
};
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const ARCHIVED = { ...MANAGED, archived: true, revision: 4 };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };

let clients: LiveClient[] = [];

beforeEach(() => {
  clients = [];
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  vi.unstubAllGlobals();
});

function renderPage(me: Me = OWNER_ME) {
  render(<ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

// Answers in order. The last answer repeats.
function answers(...bodies: object[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

async function openDialog(button: string, title: string) {
  fireEvent.click(await screen.findByRole("button", { name: button }));
  return screen.findByRole("dialog", { name: title });
}

function confirmIn(dialog: HTMLElement, name: string) {
  fireEvent.click(within(dialog).getByRole("button", { name }));
}

// AT-38, AT-27.19, AT-27.20 (AC-02, AC-13): a Portfolio viewer and a Contributor who does not own
// the project read the page, archived or not, with no archive or restore control
test.each([
  ["viewer", VIEWER, false],
  ["viewer", VIEWER, true],
  ["contributor", CONTRIBUTOR, false],
  ["contributor", CONTRIBUTOR, true],
])("AT-38, AT-27.19, AT-27.20: a %s gets no control (archived: %s)", async (_name, me, archived) => {
  const fetchMock = stubApi({ [READ]: () => json({ ...VIEW, archived }) });
  renderPage(me);
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  expect(screen.queryByRole("button", { name: "Archive project" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Restore project" })).toBeNull();
  expect(screen.queryByRole("heading", { level: 3, name: "Archive" })).toBeNull();
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(0);
});

// AT-27 (AC-13, CON-01): the owner archives after a confirmation. The request sends the revision
// that the owner saw. The page shows the archived project and offers Restore
test("AT-27: the owner archives the project after a confirmation", async () => {
  const fetchMock = stubApi({ [READ]: answers(MANAGED, ARCHIVED), [ARCHIVE]: () => json(ARCHIVED) });
  renderPage();
  const dialog = await openDialog("Archive project", "Archive this project?");
  expect(dialog.textContent).toContain("Website relaunch (P-7) leaves the active lists and boards");
  confirmIn(dialog, "Archive project");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  const [call] = callsTo(fetchMock, ARCHIVE);
  expect(headersOf(call)["If-Match"]).toBe('"3"');
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  expect(await screen.findByText("Project archived.")).toBeTruthy();
  expect(screen.getByText("Project archived")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Restore project" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Edit project" })).toBeNull();
});

// AT-27, AT-26: an administrator restores an archived project. The Dialog says which tasks return
test("AT-27: an administrator restores an archived project", async () => {
  const restored = { ...MANAGED, revision: 5 };
  const fetchMock = stubApi({ [READ]: answers(ARCHIVED, restored), [RESTORE]: () => json(restored) });
  renderPage(ADMIN);
  const dialog = await openDialog("Restore project", "Restore this project?");
  expect(dialog.textContent).toContain("not archived on their own return to the bottom");
  confirmIn(dialog, "Restore project");
  expect(await screen.findByText("Project restored.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, RESTORE)[0])["If-Match"]).toBe('"4"');
  expect(screen.getByRole("button", { name: "Archive project" })).toBeTruthy();
});

// Cancel sends nothing and returns the focus to the control
test("Cancel sends nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage();
  const dialog = await openDialog("Archive project", "Archive this project?");
  confirmIn(dialog, "Cancel");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(0);
});

// AT-78 project archive (CON-01): a 409 closes the Dialog, shows the conflict message and reads the
// project again. Nothing changed
test("a 409 shows the conflict message and reads the project again", async () => {
  const current = { ...MANAGED, revision: 6, name: "Renamed" };
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, current),
    [ARCHIVE]: () => json({ type: "revision_conflict", title: "x", status: 409, current }, 409),
  });
  renderPage();
  confirmIn(await openDialog("Archive project", "Archive this project?"), "Archive project");
  expect(await screen.findByText(PROJECT_ARCHIVE_CONFLICT_MESSAGE)).toBeTruthy();
  expect(screen.queryByRole("dialog")).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThanOrEqual(2));
  expect(await screen.findByRole("heading", { level: 2, name: "Renamed (P-7)" })).toBeTruthy();
});

// A 422 for an unchanged request shows the current state and reads the project again
test("a 422 project_already_archived shows the unchanged message", async () => {
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, ARCHIVED),
    [ARCHIVE]: () => json({ type: "project_already_archived", title: "x", status: 422 }, 422),
  });
  renderPage();
  confirmIn(await openDialog("Archive project", "Archive this project?"), "Archive project");
  expect(await screen.findByText("The project is already archived. The current project is shown.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThanOrEqual(2));
  expect(await screen.findByRole("button", { name: "Restore project" })).toBeTruthy();
});

// Decision 15: a retryable 503 keeps the Dialog open with the retry message. Try again succeeds
test("a retryable 503 keeps the Dialog open, and Try again succeeds", async () => {
  let posts = 0;
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, ARCHIVED),
    [ARCHIVE]: () =>
      ++posts === 1 ? json({ type: "write_conflict_retry", title: "x", status: 503 }, 503) : json(ARCHIVED),
  });
  renderPage();
  const dialog = await openDialog("Archive project", "Archive this project?");
  confirmIn(dialog, "Archive project");
  expect(await within(dialog).findByText(PROJECT_ARCHIVE_RETRY_MESSAGE)).toBeTruthy();
  confirmIn(screen.getByRole("dialog"), "Try again");
  expect(await screen.findByText("Project archived.")).toBeTruthy();
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(2);
});

// Adversarial: another failure keeps the Dialog open with the failure message, and nothing shows
// as archived
test("a 500 keeps the Dialog open with the failure message", async () => {
  stubApi({ [READ]: () => json(MANAGED), [ARCHIVE]: () => json({}, 500) });
  renderPage();
  const dialog = await openDialog("Archive project", "Archive this project?");
  confirmIn(dialog, "Archive project");
  expect(await within(dialog).findByText(PROJECT_ARCHIVE_FAILED_MESSAGE)).toBeTruthy();
  expect(screen.queryByText("Project archived")).toBeNull();
});

// AT-38, AC-13: a 403 (for example after an owner change) shows the denial, and the reread hides
// the control
test("a 403 shows the denial and the reread hides the control", async () => {
  stubApi({
    [READ]: answers(MANAGED, VIEW),
    [ARCHIVE]: () => json({ type: "forbidden", title: "x", status: 403 }, 403),
  });
  renderPage();
  confirmIn(await openDialog("Archive project", "Archive this project?"), "Archive project");
  await waitFor(() => expect(screen.queryByRole("button", { name: "Archive project" })).toBeNull());
  expect(screen.queryByRole("dialog")).toBeNull();
});

// Adversarial: a second click during the save sends one request only
test("a double click sends one request", async () => {
  let release: (response: Response) => void = () => undefined;
  const held = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const fetchMock = stubApi({ [READ]: answers(MANAGED, ARCHIVED), [ARCHIVE]: () => held });
  renderPage();
  const dialog = await openDialog("Archive project", "Archive this project?");
  confirmIn(dialog, "Archive project");
  confirmIn(dialog, "Archive project");
  expect(await within(dialog).findByText("Saving.")).toBeTruthy();
  release(json(ARCHIVED));
  expect(await screen.findByText("Project archived.")).toBeTruthy();
  expect(callsTo(fetchMock, ARCHIVE)).toHaveLength(1);
});

// DEC-62.12: the history shows the archive entries with a short text. An unknown action keeps the
// neutral fallback
test("the history shows the archive and restore entries", async () => {
  // Packet 162: the API sends UUIDs in a history entry (`historyContract.ts`).
  const actor = { id: "0190c000-0000-7000-8000-00000000b000", name: OWNER.name };
  const at = "2027-01-05T09:30:00Z";
  const items = [
    { id: "0190c000-0000-7000-8000-00000000b003", occurred_at: at, action: "project.later_action", actor },
    { id: "0190c000-0000-7000-8000-00000000b002", occurred_at: at, action: "project.restored", actor },
    { id: "0190c000-0000-7000-8000-00000000b001", occurred_at: at, action: "project.archived", actor },
  ];
  stubApi({ [READ]: () => json(MANAGED), [HISTORY]: () => json({ items, total: 3, next_cursor: null }) });
  renderPage();
  const list = await screen.findByRole("list", { name: "Project history entries" });
  await waitFor(() => expect(within(list).getAllByRole("listitem")).toHaveLength(3));
  const texts = within(list).getAllByRole("listitem").map((item) => item.textContent ?? "");
  expect(texts[0]).toContain("changed the project.");
  expect(texts[1]).toContain("Olive Owner restored the project.");
  expect(texts[2]).toContain("Olive Owner archived the project.");
});

// AT-62 project archive (spec 147 section h): an `archive` frame reloads a viewer's open page,
// which then shows the archived project
test("AT-62: an archive frame reloads the open page", async () => {
  const fetchMock = stubApi({ [READ]: answers(VIEW, VIEW, { ...VIEW, archived: true }) });
  const server = new FakeServer();
  const client = new LiveClient({
    csrfToken: VIEWER.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  render(
    <LiveContext.Provider value={client}>
      <ProjectOverview projectId={PROJECT_ID} me={VIEWER} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  const topic = `project:${PROJECT_ID}`;
  act(() => socket.frame({ type: "project.changed", sub: socket.subOf(topic), project_id: PROJECT_ID, change: "archive" }));
  expect(await screen.findByText("Project archived")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Restore project" })).toBeNull();
});
