// Packet 160 AC7 (spec 147 sections c and h, AC-27 rule 11, AC-29): the live written updates
// section. AT-12.20, AT-87.9 and AT-87.10 of the Increment 4 catalogue: a withdrawal event removes the update
// from the open page of a watcher, with no placeholder and no reload of the page.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import { ProjectOverview } from "./ProjectOverview";
import { ProjectPurgeContext, ProjectPurges } from "./projectPurge";
import type { Me } from "./api";
import { ADMIN, CONTRIBUTOR, NOT_RATED_RAG, OWNER, PROJECT_ID, VIEWER, callsTo, deferred, headersOf, json, stubApi } from "./testSupport";
import { UPDATE_CONFLICT_MESSAGE, UPDATE_GONE_MESSAGE } from "./UpdateDialogs";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const LIST = `GET /api/v1/projects/${PROJECT_ID}/updates`;
const TOPIC = `project:${PROJECT_ID}`;
const OTHER_PROJECT = "0190a000-0000-7000-8000-000000000099";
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
  rag: NOT_RATED_RAG,
};

function update(id: string, body: string, published: string) {
  return {
    id,
    project_id: PROJECT_ID,
    author: OWNER,
    progress_published_at: published,
    edited_at: null,
    body,
    revision: 1,
    withdrawn: false,
    withdrawal: null,
  };
}

const ONLY = update("0190c000-0000-7000-8000-000000000001", "Secret plan", "2027-01-06T10:00:00Z");
const NEWER = update("0190c000-0000-7000-8000-000000000002", "Second update", "2027-01-07T10:00:00Z");
const page = (items: object[]) => ({ items, total: items.length, next_cursor: null });

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
});

// The project page with its own live client, of a Portfolio viewer unless the test names a reader.
function renderTab(me: Me = VIEWER) {
  const server = new FakeServer();
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  render(
    <ProjectPurgeContext.Provider value={new ProjectPurges()}>
      <LiveContext.Provider value={client}>
        <ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </LiveContext.Provider>
    </ProjectPurgeContext.Provider>,
  );
  return server;
}

function changed(socket: FakeSocket, change: string, project = PROJECT_ID) {
  socket.frame({ type: "project.changed", sub: socket.subOf(TOPIC), project_id: project, change });
}

function wait(ms: number) {
  return act(() => new Promise((resolve) => setTimeout(resolve, ms)));
}

// Answers in order. The last answer repeats.
function answers(...bodies: (object | Response)[]) {
  let index = 0;
  return () => {
    const next = bodies[Math.min(index++, bodies.length - 1)];
    return next instanceof Response ? next.clone() : json(next);
  };
}

// The page shows the update, the connection opens and the subscription is confirmed. The confirmed
// subscription reads the project and the updates again (RT-07).
async function livePage(fetchMock: ReturnType<typeof stubApi>, me: Me = VIEWER) {
  const server = renderTab(me);
  await screen.findByText("Secret plan");
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  return socket;
}

// AT-87.9, AT-87.10 (AC-29, PUB-01): the only update is withdrawn. The page removes it with no
// placeholder and shows "No written update". The project itself is not read again
test("AT-12.20, AT-87.9, AT-87.10: a withdrawal event removes the only update with no placeholder", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [LIST]: answers(page([ONLY]), page([ONLY]), page([])) });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn");
  expect(await screen.findByText("No written update")).toBeTruthy();
  expect(screen.queryByText("Secret plan")).toBeNull();
  expect(screen.queryByText(/withdrawn/i)).toBeNull();
  expect(screen.queryByRole("list", { name: "Published updates" })).toBeNull();
  expect(callsTo(fetchMock, LIST)).toHaveLength(3);
  // Packet 162: a `withdrawn` change can be a risk/issue withdrawal, so the page reads the
  // unresolved counts of the project too.
  expect(callsTo(fetchMock, READ)).toHaveLength(3);
});

// AC7: an `updates` frame reads the list again after the window. Two frames give one read
test("AC7: an updates event shows a new update as the latest after one read", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [LIST]: answers(page([ONLY]), page([ONLY]), page([NEWER, ONLY])) });
  const socket = await livePage(fetchMock);
  changed(socket, "updates");
  changed(socket, "updates");
  await waitFor(() => expect(screen.getByText("Second update")).toBeTruthy());
  const facts = screen.getByLabelText("Latest written update");
  expect(within(facts).getByText("2027-01-07 10:00 UTC")).toBeTruthy();
  await wait(400);
  expect(callsTo(fetchMock, LIST)).toHaveLength(3);
  expect(callsTo(fetchMock, READ)).toHaveLength(2);
});

// Adversarial (AC-29): the read after a withdrawal fails. The list is hidden, so the withdrawn
// update cannot stay on the page
test("AC7: a failed read after a withdrawal event hides the list", async () => {
  const failed = json({ type: "service_unavailable" }, 503);
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [LIST]: answers(page([ONLY]), page([ONLY]), failed) });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn");
  expect(await screen.findByText("The updates did not reload. Try Refresh.")).toBeTruthy();
  expect(screen.queryByText("Secret plan")).toBeNull();
  expect(screen.queryByLabelText("Latest written update")).toBeNull();
});

// Adversarial: a withdrawal frame of another project and a detail frame read no update list
test("AC7: a withdrawal of another project and a detail change read no update list", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([ONLY])) });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn", OTHER_PROJECT);
  changed(socket, "detail");
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(3));
  await wait(400);
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
  expect(screen.getByText("Secret plan")).toBeTruthy();
});

// Round 2 (AC-29): the closed read flag. A withdrawal signal sets it, and only an ok first-page
// answer clears it. A read that replaces the withdrawal read keeps it, and Load more waits.
const OLD = update("0190c000-0000-7000-8000-000000000003", "Old update", "2027-01-01T10:00:00Z");
const MORE = `${LIST}?cursor=next-1`;
const firstPage = { items: [ONLY], total: 2, next_cursor: "next-1" };
const failed = () => json({ type: "service_unavailable" }, 503);

// Answers each read with the next handler. The last handler repeats.
function sequence(...handlers: (() => Response | Promise<Response>)[]) {
  let index = 0;
  return () => handlers[Math.min(index++, handlers.length - 1)]();
}

test("AT-87.9: Load more during a withdrawal read sends nothing, and the withdrawal read wins", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: sequence(() => json(firstPage), () => json(firstPage), () => held.promise),
    [MORE]: () => json(page([OLD])),
  });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn");
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(3));
  fireEvent.click(screen.getByRole("button", { name: "Load more updates" }));
  await wait(50);
  expect(callsTo(fetchMock, MORE)).toHaveLength(0);
  held.resolve(json(page([])));
  expect(await screen.findByText("No written update")).toBeTruthy();
  expect(screen.queryByText("Secret plan")).toBeNull();
  expect(screen.queryByText("Old update")).toBeNull();
});

test("AT-87.9: a Load more answer that arrives after a withdrawal read started is dropped", async () => {
  const heldMore = deferred();
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: sequence(() => json(firstPage), () => json(firstPage), () => json(page([NEWER]))),
    [MORE]: () => heldMore.promise,
  });
  const socket = await livePage(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Load more updates" }));
  await waitFor(() => expect(callsTo(fetchMock, MORE)).toHaveLength(1));
  changed(socket, "withdrawn");
  expect(await screen.findByText("Second update")).toBeTruthy();
  heldMore.resolve(json(page([OLD])));
  await wait(50);
  expect(screen.queryByText("Old update")).toBeNull();
  expect(screen.queryByText("Secret plan")).toBeNull();
});

test("AT-87.9: a failed Refresh during a withdrawal read hides the list", async () => {
  const held = deferred();
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: sequence(() => json(page([ONLY])), () => json(page([ONLY])), () => held.promise, failed),
  });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn");
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(3));
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByText("The updates did not reload. Try Refresh.")).toBeTruthy();
  expect(screen.queryByText("Secret plan")).toBeNull();
  held.resolve(json(page([ONLY])));
  await wait(50);
  expect(screen.queryByText("Secret plan")).toBeNull();
});

test("AT-87.9: an ok read after a withdrawal clears the flag, so a later failed Refresh keeps the list", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: sequence(() => json(page([ONLY])), () => json(page([ONLY])), () => json(page([NEWER])), failed),
  });
  const socket = await livePage(fetchMock);
  changed(socket, "withdrawn");
  expect(await screen.findByText("Second update")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  expect(await screen.findByText("The updates did not load. Try Refresh.")).toBeTruthy();
  expect(screen.getByText("Second update")).toBeTruthy();
});

// Round 2 (AC6, AC7): live changes reach the open administrator list too
test("AC7: withdrawn and updates events read the open withdrawn list of an administrator", async () => {
  const ADMIN_LIST = `${LIST}?include_withdrawn=true`;
  const gone = { ...ONLY, withdrawn: true, withdrawal: { withdrawn_at: "2027-01-08T10:00:00Z", withdrawn_by: OWNER, reason: "Old news" } };
  const fetchMock = stubApi({
    [READ]: () => json({ ...VIEW, revision: 3, grants: [] }),
    [LIST]: sequence(() => json(page([ONLY])), () => json(page([ONLY])), () => json(page([])), () => json(page([NEWER]))),
    [ADMIN_LIST]: sequence(() => json(page([ONLY])), () => json(page([gone])), () => json(page([NEWER, gone]))),
  });
  const socket = await livePage(fetchMock, ADMIN);
  fireEvent.click(screen.getByRole("button", { name: "Show withdrawn updates" }));
  expect(await screen.findByText("No withdrawn update.")).toBeTruthy();
  changed(socket, "withdrawn");
  const list = await screen.findByRole("list", { name: "Withdrawn updates" });
  expect(within(list).getByText(/Reason: Old news/)).toBeTruthy();
  expect(await screen.findByText("No written update")).toBeTruthy();
  changed(socket, "updates");
  expect(await screen.findByText("Second update")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(3));
});

// Round 2 (AC-20, AC-29): the owner has the Correct Dialog open, and the update is withdrawn in
// another tab. The Dialog then shows neither the body nor the typed text, and Save is disabled
test("AT-87.9: an open Correct Dialog shows no body after the update leaves the list", async () => {
  const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
  const fetchMock = stubApi({
    [READ]: () => json({ ...VIEW, revision: 3, grants: [] }),
    [LIST]: sequence(() => json(page([ONLY])), () => json(page([ONLY])), () => json(page([]))),
  });
  const socket = await livePage(fetchMock, OWNER_ME);
  fireEvent.click(screen.getByRole("button", { name: "Correct the update published 2027-01-06 10:00 UTC" }));
  const dialog = await screen.findByRole("dialog", { name: "Correct update" });
  fireEvent.change(within(dialog).getByLabelText("Reason"), { target: { value: "Typed reason" } });
  changed(socket, "withdrawn");
  expect(await within(dialog).findByText(UPDATE_GONE_MESSAGE)).toBeTruthy();
  expect(within(dialog).queryByLabelText("Update text")).toBeNull();
  expect(within(dialog).queryByLabelText("Reason")).toBeNull();
  expect(dialog.textContent).not.toContain("Secret plan");
  expect(dialog.textContent).not.toContain("Typed reason");
  expect((within(dialog).getByRole("button", { name: "Save correction" }) as HTMLButtonElement).disabled).toBe(true);
});

// Round 6 (CON-01, AT-28): a live reread with a newer revision does not change the base of an open
// Dialog. The save sends the revision of the opening, and the 409 keeps the typed text
test.each([
  ["correct", "Correct", "Correct update", "Save correction"],
  ["withdraw", "Withdraw", "Withdraw update", "Withdraw update"],
])("AT-28: an open %s Dialog keeps its base revision after a live reread", async (route, opener, title, submit) => {
  const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
  const newer = { ...ONLY, body: "Changed elsewhere", revision: 2 };
  const write = `POST /api/v1/progress-updates/${ONLY.id}/${route}`;
  const fetchMock = stubApi({
    [READ]: () => json({ ...VIEW, revision: 3, grants: [] }),
    [LIST]: sequence(() => json(page([ONLY])), () => json(page([ONLY])), () => json(page([newer]))),
    [write]: () => json({ type: "revision_conflict", current: newer }, 409),
  });
  const socket = await livePage(fetchMock, OWNER_ME);
  fireEvent.click(screen.getByRole("button", { name: `${opener} the update published 2027-01-06 10:00 UTC` }));
  const dialog = await screen.findByRole("dialog", { name: title });
  fireEvent.change(within(dialog).getByLabelText("Reason"), { target: { value: "My reason" } });
  changed(socket, "updates");
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(3));
  await waitFor(() => expect(screen.getByText("Changed elsewhere")).toBeTruthy());
  fireEvent.click(within(dialog).getByRole("button", { name: submit }));
  expect(await within(dialog).findByText(UPDATE_CONFLICT_MESSAGE)).toBeTruthy();
  const [call] = callsTo(fetchMock, write);
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("My reason");
});
