// Packet 154 AC8 (spec 147 section g): the RAG section, the change Dialog, the history section and
// the optional rating of Create project. AT-91.5, AT-91.6, AT-91.15, AT-91.16, AT-93.26 and
// AT-93.31 of the Increment 4 catalogue are the web cases. AT-103 (LIVE): a `detail` frame reloads
// the page, and the viewer still reads the current rating only.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { ProjectList } from "./ProjectList";
import { ProjectOverview } from "./ProjectOverview";
import { RAG_CONFLICT_MESSAGE, RAG_UNCHANGED_MESSAGE } from "./ProjectRag";
import {
  ADMIN,
  CONTRIBUTOR,
  NOT_RATED_RAG,
  OWNER,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  callsTo,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const PUT = `PUT /api/v1/projects/${PROJECT_ID}/rag`;
const HISTORY = `GET /api/v1/projects/${PROJECT_ID}/history`;
const AMBER = {
  rating: "amber",
  reason: "Supplier delay",
  set_at: "2027-01-05T09:30:00Z",
  set_by: { id: OWNER.id, name: OWNER.name },
};
const VIEW = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "active",
  archived: false,
  description: null,
  start_date: null,
  target_date: null,
  priority: "high",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
  rag: AMBER,
};
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
const EMPTY_PAGE = { items: [], total: 0, next_cursor: null };

// Packet 162: the API sends UUIDs in a history entry (`historyContract.ts`).
function entry(id: string, rating: string, reason: string) {
  return {
    id: `0190c000-0000-7000-8000-00000000e0${id.slice(1).padStart(2, "0")}`,
    occurred_at: "2027-01-05T09:30:00Z",
    action: "project.rag_changed",
    actor: { id: "0190c000-0000-7000-8000-00000000e000", name: OWNER.name },
    rating,
    reason,
  };
}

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

function ragFacts(): Record<string, string> {
  const list = screen.getByLabelText("Current RAG rating");
  const terms = within(list).getAllByRole("term").map((term) => term.textContent ?? "");
  const values = within(list).getAllByRole("definition").map((value) => value.textContent ?? "");
  return Object.fromEntries(terms.map((term, index) => [term, values[index]]));
}

async function openDialog() {
  fireEvent.click(await screen.findByRole("button", { name: "Change rating" }));
  return screen.findByRole("dialog", { name: "Change RAG rating" });
}

function choose(rating: string, reason: string) {
  fireEvent.change(screen.getByLabelText("Rating"), { target: { value: rating } });
  fireEvent.change(screen.getByLabelText("Reason"), { target: { value: reason } });
}

const saveRating = () => fireEvent.click(screen.getByRole("button", { name: "Save rating" }));

// AT-91.15, AT-91.16, AT-91.5 (AC-02, AC-10, PR-05): a Portfolio viewer reads the rating, its
// reason, the date and who set it. No RAG control, and no history section or history read
test("AT-91.5, AT-91.15, AT-91.16: a viewer reads the rating and its reason with no control", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  renderPage(VIEWER);
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  expect(ragFacts()).toEqual({
    Rating: "Amber",
    Reason: "Supplier delay",
    Set: "2027-01-05 09:30 UTC by Olive Owner",
  });
  expect(screen.queryByRole("button", { name: "Change rating" })).toBeNull();
  expect(screen.queryByRole("heading", { name: "Project history" })).toBeNull();
  expect(callsTo(fetchMock, HISTORY)).toHaveLength(0);
});

// AT-91.6 (AC-10 note 4): a non-owner Contributor gets no RAG control and no history
test("AT-91.6: a Contributor who is not the owner gets no RAG control", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  renderPage(CONTRIBUTOR);
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  expect(screen.queryByRole("button", { name: "Change rating" })).toBeNull();
  expect(callsTo(fetchMock, HISTORY)).toHaveLength(0);
});

// AT-93.31 (PR-05): the rating shows its text. The colour is a second signal, never alone
test("AT-93.31: the rating shows the text Amber with a colour", async () => {
  stubApi({ [READ]: () => json(VIEW) });
  renderPage(VIEWER);
  const badge = within(await screen.findByLabelText("Current RAG rating")).getByText("Amber");
  expect(badge.className).toContain("text-option-orange");
});

// DEC-62.11: a project that was never rated shows Not rated, with no reason and no date
test("a project that was never rated shows Not rated only", async () => {
  stubApi({ [READ]: () => json({ ...VIEW, rag: NOT_RATED_RAG }) });
  renderPage(VIEWER);
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  expect(ragFacts()).toEqual({ Rating: "Not rated" });
});

// AT-93.26 (PR-05, DEC-27): the owner on the page of an archived project gets no RAG control
test("AT-93.26: an archived project offers no RAG control", async () => {
  stubApi({ [READ]: () => json({ ...MANAGED, archived: true }) });
  renderPage();
  await screen.findByText("Project archived");
  expect(screen.queryByRole("button", { name: "Change rating" })).toBeNull();
  expect(ragFacts().Rating).toBe("Amber");
});

// AC-10, PR-05, CON-01: the owner changes the rating. The PUT carries If-Match, the CSRF token and
// the user marker. The Dialog closes, the page shows the answer, and the history reads again
test("the owner changes the rating with a reason, and the history reads again", async () => {
  const red = { ...MANAGED, revision: 4, rag: { ...AMBER, rating: "red", reason: "Budget cut" } };
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, red),
    [PUT]: () => json(red),
    [HISTORY]: answers({ ...EMPTY_PAGE, items: [entry("e1", "amber", "Supplier delay")], total: 1 }),
  });
  renderPage();
  await screen.findByText(/set the RAG rating to/);
  await openDialog();
  choose("red", "Budget cut");
  saveRating();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(ragFacts().Rating).toBe("Red");
  const [call] = callsTo(fetchMock, PUT);
  expect(bodyOf(call)).toEqual({ rating: "red", reason: "Budget cut" });
  expect(headersOf(call)["If-Match"]).toBe('"3"');
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  await waitFor(() => expect(callsTo(fetchMock, HISTORY).length).toBeGreaterThanOrEqual(2));
});

// AT-93.6, AT-93.7, AT-93.9 (PR-02, DEC-62.11): a blank reason and a reason over 500 characters
// show an error at the reason and send nothing. The long reason keeps every character
test.each([
  ["   ", "Enter a reason."],
  ["x".repeat(501), "The reason is too long. Remove 1 character."],
])("a reason of %#: an error and no request", async (reason, message) => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  renderPage(ADMIN);
  await openDialog();
  choose("green", reason);
  saveRating();
  expect(await screen.findByText(message)).toBeTruthy();
  expect((screen.getByLabelText("Reason") as HTMLTextAreaElement).value).toBe(reason);
  expect(callsTo(fetchMock, PUT)).toHaveLength(0);
});

// Spec 147 section g: Not rated on a project that is Not rated shows the rag_unchanged message.
// The client refuses it at once. A server answer of rag_unchanged shows the same message
test("Not rated on a Not rated project shows the unchanged message", async () => {
  const fetchMock = stubApi({ [READ]: () => json({ ...MANAGED, rag: NOT_RATED_RAG }) });
  renderPage();
  await openDialog();
  choose("not_rated", "Pause");
  saveRating();
  expect(await screen.findByText(RAG_UNCHANGED_MESSAGE)).toBeTruthy();
  expect(callsTo(fetchMock, PUT)).toHaveLength(0);
});

test("a 422 rag_unchanged answer shows the unchanged message and keeps the Dialog", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [PUT]: () => json({ type: "rag_unchanged", title: "x", status: 422 }, 422),
  });
  renderPage();
  await openDialog();
  choose("not_rated", "Pause");
  saveRating();
  expect(await screen.findByText(RAG_UNCHANGED_MESSAGE)).toBeTruthy();
  expect(screen.getByRole("dialog")).toBeTruthy();
});

// AT-28 (CON-01): a stale revision keeps the rating and the reason, shows the current rating and
// saves again with the current revision
test("AT-28: a 409 keeps the draft, shows the current rating and saves again", async () => {
  const current = { ...MANAGED, revision: 5, rag: { ...AMBER, rating: "green", reason: "Other" } };
  let puts = 0;
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, current),
    [PUT]: () =>
      ++puts === 1
        ? json({ type: "revision_conflict", title: "x", status: 409, current }, 409)
        : json({ ...current, revision: 6 }),
  });
  renderPage();
  await openDialog();
  choose("red", "Budget cut");
  saveRating();
  expect(await screen.findByText(RAG_CONFLICT_MESSAGE)).toBeTruthy();
  expect(screen.getByRole("dialog").textContent).toContain("The current rating is Green");
  expect((screen.getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Budget cut");
  saveRating();
  await waitFor(() => expect(callsTo(fetchMock, PUT)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, PUT)[1])["If-Match"]).toBe('"5"');
});

// AC-10: a denied change shows the denial, and the reread hides the control
test("a 403 change shows the denial and the reread hides the control", async () => {
  stubApi({
    [READ]: answers(MANAGED, VIEW),
    [PUT]: () => json({ type: "forbidden", title: "x", status: 403 }, 403),
  });
  renderPage();
  await openDialog();
  choose("red", "Budget cut");
  saveRating();
  await waitFor(() => expect(screen.queryByRole("button", { name: "Change rating" })).toBeNull());
  expect(screen.queryByRole("dialog")).toBeNull();
});

// DEC-62.12, AC-10 note 6: the owner reads the history, newest first, with Load more. A later
// denial (for example after an owner change) removes every entry
test("the history shows entries with Load more, and a denial removes them", async () => {
  const first = { items: [entry("e2", "red", "Budget cut")], total: 2, next_cursor: "c1" };
  const second = { items: [entry("e1", "amber", "Supplier delay")], total: 2, next_cursor: null };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [HISTORY]: (() => {
      let index = 0;
      return () => (index++ === 0 ? json(first) : json({ type: "forbidden", title: "x", status: 403 }, 403));
    })(),
    [`${HISTORY}?cursor=c1`]: () => json(second),
  });
  renderPage();
  const list = await screen.findByRole("list", { name: "Project history entries" });
  expect(within(list).getByText(/Budget cut/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Load more history" }));
  await waitFor(() => expect(within(list).getAllByRole("listitem")).toHaveLength(2));
  expect(screen.queryByRole("button", { name: "Load more history" })).toBeNull();
  expect(headersOf(callsTo(fetchMock, HISTORY)[0])["X-PM-Interaction"]).toBe("user");
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByText("You cannot read the history of this project.")).toBeTruthy();
  expect(screen.queryByRole("list", { name: "Project history entries" })).toBeNull();
});

// A project page with its own live client. The test accepts the connection.
function livePage(me: Me): FakeServer {
  const server = new FakeServer();
  const client = new LiveClient({
    csrfToken: me.csrf_token,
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
      <ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  return server;
}

// AT-103.9, AT-103.10, AT-62.41 (RT-01, AC-10 note 6): a viewer's open page reloads on a
// `detail` frame and shows the new rating. It reads no history
test("AT-103.9, AT-62.41: a detail frame shows the new rating on a viewer's page", async () => {
  const red = { ...VIEW, rag: { ...AMBER, rating: "red", reason: "Budget cut" } };
  const fetchMock = stubApi({ [READ]: answers(VIEW, VIEW, red) });
  const server = livePage(VIEWER);
  await screen.findByRole("heading", { level: 3, name: "RAG rating" });
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  const topic = `project:${PROJECT_ID}`;
  act(() => socket.frame({ type: "project.changed", sub: socket.subOf(topic), project_id: PROJECT_ID, change: "detail" }));
  await waitFor(() => expect(ragFacts().Rating).toBe("Red"));
  expect(ragFacts().Reason).toBe("Budget cut");
  expect(callsTo(fetchMock, HISTORY)).toHaveLength(0);
});

// Round 2 (spec 154, Web): the history reads again only on a new revision or Refresh. A `counts`
// reload with the same revision keeps the pages of Load more. A `detail` reload with a new
// revision reads page one again
test("a counts reload with the same revision keeps the loaded history pages", async () => {
  const counted = { ...MANAGED, task_counts: { todo: 5, in_progress: 0, blocked: 0, done: 0 } };
  const revised = { ...counted, revision: 4, rag: { ...AMBER, rating: "red", reason: "Budget cut" } };
  const first = { items: [entry("e2", "red", "Budget cut")], total: 2, next_cursor: "c1" };
  const second = { items: [entry("e1", "amber", "Supplier delay")], total: 2, next_cursor: null };
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, MANAGED, counted, revised),
    [HISTORY]: () => json(first),
    [`${HISTORY}?cursor=c1`]: () => json(second),
  });
  const server = livePage(OWNER_ME);
  const list = await screen.findByRole("list", { name: "Project history entries" });
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  fireEvent.click(screen.getByRole("button", { name: "Load more history" }));
  await waitFor(() => expect(within(list).getAllByRole("listitem")).toHaveLength(2));
  const topic = `project:${PROJECT_ID}`;
  const frame = (change: string) =>
    act(() => socket.frame({ type: "project.changed", sub: socket.subOf(topic), project_id: PROJECT_ID, change }));
  frame("counts");
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(3));
  await waitFor(() => expect(screen.getByRole("table", { name: "Task counts" }).textContent).toContain("5"));
  expect(callsTo(fetchMock, HISTORY)).toHaveLength(1);
  expect(within(list).getAllByRole("listitem")).toHaveLength(2);
  frame("detail");
  await waitFor(() => expect(callsTo(fetchMock, HISTORY)).toHaveLength(2));
  await waitFor(() =>
    expect(within(screen.getByRole("list", { name: "Project history entries" })).getAllByRole("listitem")).toHaveLength(1),
  );
});

// ---- Create project (AT-93.1, AT-93.33 to AT-93.35) ----

const LIST = "GET /api/v1/projects?limit=200";
const CREATE = "POST /api/v1/projects";

async function openCreate() {
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create project" }));
}

// AT-93.1, AT-93.33 (PR-02, PR-05): Not rated is the default and sends no rating. A colour sends
// the rating with its reason
test("AT-93.1, AT-93.33: Create project sends a rating only with a colour and its reason", async () => {
  const created = { id: PROJECT_ID, display_id: "P-9", name: "Launch", lifecycle_status: "planned", task_counts: VIEW.task_counts };
  const fetchMock = stubApi({ [LIST]: () => json(EMPTY_PAGE), [CREATE]: () => json(created, 201) });
  await openCreate();
  expect((screen.getByLabelText("RAG rating (optional)") as HTMLSelectElement).value).toBe("not_rated");
  expect(screen.queryByLabelText("Reason for the rating")).toBeNull();
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({ name: "Launch", priority: "medium", visibility: "organisation" });
  cleanup();
  await openCreate();
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.change(screen.getByLabelText("RAG rating (optional)"), { target: { value: "amber" } });
  fireEvent.change(screen.getByLabelText("Reason for the rating"), { target: { value: "Early risk" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(2));
  expect(bodyOf(callsTo(fetchMock, CREATE)[1])).toMatchObject({ rag: "amber", rag_reason: "Early risk" });
});

// AT-93.34, AT-93.35 (PR-02): a colour with no reason shows an error and sends nothing
test("AT-93.34: a colour without a reason shows an error and creates nothing", async () => {
  const fetchMock = stubApi({ [LIST]: () => json(EMPTY_PAGE) });
  await openCreate();
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.change(screen.getByLabelText("RAG rating (optional)"), { target: { value: "red" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Enter a reason for the rating.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
});
