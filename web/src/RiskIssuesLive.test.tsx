// Packet 162 AC7 (spec 147 sections b and h, AC-27 rule 11, AC-29): the live risks and issues
// register. A `risks_issues` change reads the register and the counts again (AT-62.40, web part).
// A `withdrawn` change removes a withdrawn record from the register and the detail of every reader
// with no reload, and a failed read hides them.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import { ProjectOverview } from "./ProjectOverview";
import { ProjectPurgeContext, ProjectPurges } from "./projectPurge";
import { RISK_GONE_MESSAGE } from "./RiskIssueDialogs";
import { ADMIN, CONTRIBUTOR, NOT_RATED_RAG, OWNER, PROJECT_ID, VIEWER, callsTo, deferred, json, stubApi } from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const REGISTER = `GET /api/v1/projects/${PROJECT_ID}/risks-issues`;
const TOPIC = `project:${PROJECT_ID}`;
const OTHER_PROJECT = "0190a000-0000-7000-8000-000000000099";
const RISK_ID = "0190e000-0000-7000-8000-000000000002";
const RECORD = `GET /api/v1/risks-issues/${RISK_ID}`;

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
  risk_count: 1,
  issue_count: 0,
};
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };

const SECRET = {
  id: RISK_ID,
  project_id: PROJECT_ID,
  display_id: "RI-2",
  kind: "risk",
  title: "Secret risk",
  description: "Hidden text",
  status: "open",
  responsible_person: null,
  action_notes: null,
  edited_at: null,
  created_at: "2027-01-05T09:30:00Z",
  created_by: OWNER,
  updated_at: "2027-01-05T09:30:00Z",
  revision: 1,
  withdrawn: false,
  withdrawal: null,
};
const NEWER = { ...SECRET, id: "0190e000-0000-7000-8000-000000000003", display_id: "RI-3", title: "Second risk" };
const page = (items: object[]) => ({ items, total: items.length, next_cursor: null });

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
});

function renderTab(me: Me) {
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

// The page shows the record, the connection opens and the subscription is confirmed. The confirmed
// subscription reads the project and the register again (RT-07).
async function livePage(fetchMock: ReturnType<typeof stubApi>, me: Me = VIEWER) {
  const server = renderTab(me);
  await screen.findByText("Secret risk");
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, REGISTER)).toHaveLength(2));
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  return socket;
}

function counts(): string {
  return screen.getByLabelText("Unresolved risks and issues").textContent ?? "";
}

// AT-62.40 (RT-01, RT-02), web part: a create elsewhere reaches the viewer's register and counts
test("AT-62.40: a risks_issues event shows a new record and the new counts after one read", async () => {
  const fetchMock = stubApi({
    [READ]: answers(VIEW, VIEW, { ...VIEW, risk_count: 2 }),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), page([NEWER, SECRET])),
  });
  const socket = await livePage(fetchMock);
  changed(socket, "risks_issues");
  changed(socket, "risks_issues");
  await waitFor(() => expect(screen.getByText("Second risk")).toBeTruthy());
  await waitFor(() => expect(counts()).toContain("risks2"));
  await wait(400);
  expect(callsTo(fetchMock, REGISTER)).toHaveLength(3);
  expect(callsTo(fetchMock, READ)).toHaveLength(3);
});

// AC7 (AC-27 rule 11, AC-29, PUB-01): a withdrawal removes the record from the open register and
// from the open detail of a viewer, with no placeholder
test("AC7: a withdrawn event removes the record from the register and the detail", async () => {
  const fetchMock = stubApi({
    [READ]: answers(VIEW, VIEW, { ...VIEW, risk_count: 0 }),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), page([])),
    [RECORD]: () => json({ type: "not_found" }, 404),
  });
  const socket = await livePage(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Open RI-2" }));
  await screen.findByText("Hidden text");
  changed(socket, "withdrawn");
  expect(await screen.findByText("No risk or issue matches the filters.")).toBeTruthy();
  await waitFor(() => expect(screen.queryByText("Hidden text")).toBeNull());
  expect(screen.queryByText("Secret risk")).toBeNull();
  expect(screen.getByText("This risk or issue is no longer available.")).toBeTruthy();
  await waitFor(() => expect(counts()).toContain("risks0"));
  expect(callsTo(fetchMock, RECORD)).toHaveLength(1);
});

// Adversarial (AC-29): the reads after a withdrawal fail. The register and the detail are hidden,
// so the withdrawn record cannot stay on the page
test("AC7: failed reads after a withdrawn event hide the register and the detail", async () => {
  const failed = json({ type: "service_unavailable" }, 503);
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), failed),
    [RECORD]: () => failed.clone(),
  });
  const socket = await livePage(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Open RI-2" }));
  await screen.findByText("Hidden text");
  changed(socket, "withdrawn");
  expect(await screen.findByText("The risks and issues did not reload. Try Refresh.")).toBeTruthy();
  expect(screen.queryByText("Secret risk")).toBeNull();
  await waitFor(() => expect(screen.queryByText("Hidden text")).toBeNull());
  expect(screen.getByText("The risk or issue did not reload. Try Refresh.")).toBeTruthy();
});

// Adversarial: a frame of another project reads nothing
test("AC7: a risks_issues event of another project reads nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [REGISTER]: () => json(page([SECRET])) });
  const socket = await livePage(fetchMock);
  changed(socket, "risks_issues", OTHER_PROJECT);
  changed(socket, "withdrawn", OTHER_PROJECT);
  await wait(400);
  expect(callsTo(fetchMock, REGISTER)).toHaveLength(2);
  expect(callsTo(fetchMock, READ)).toHaveLength(2);
});

// Adversarial (AC-20, AC-29): the owner has the Correct Dialog open when the record is withdrawn in
// another tab. The Dialog shows no text and Save is disabled
test("AC7: an open Correct Dialog of a record withdrawn elsewhere shows it is gone", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), page([])),
    [RECORD]: () => json({ type: "not_found" }, 404),
  });
  const socket = await livePage(fetchMock, OWNER_ME);
  fireEvent.click(screen.getByRole("button", { name: "Open RI-2" }));
  fireEvent.click(await screen.findByRole("button", { name: "Correct text RI-2" }));
  const dialog = await screen.findByRole("dialog", { name: "Correct risk or issue" });
  expect(within(dialog).getByLabelText("Title")).toBeTruthy();
  changed(socket, "withdrawn");
  await waitFor(() => expect(within(dialog).getByText(RISK_GONE_MESSAGE)).toBeTruthy());
  expect(within(dialog).queryByLabelText("Title")).toBeNull();
  expect(within(dialog).getByRole("button", { name: "Save correction" }).hasAttribute("disabled")).toBe(true);
});

// Round 3 (AC-29, AC-20): an administrator reads a withdrawn record with 200 and `withdrawn: true`.
// The open detail still closes, so the record leaves the page of every reader. The withdrawn list
// stays the only place for withdrawn content
test("AC7: an administrator's open detail closes when the record is withdrawn elsewhere", async () => {
  const withdrawn = {
    ...SECRET,
    withdrawn: true,
    revision: 2,
    withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" },
  };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), page([])),
    [RECORD]: () => json(withdrawn),
  });
  const socket = await livePage(fetchMock, ADMIN);
  fireEvent.click(screen.getByRole("button", { name: "Open RI-2" }));
  await screen.findByText("Hidden text");
  changed(socket, "withdrawn");
  expect(await screen.findByText("This risk or issue is no longer available.")).toBeTruthy();
  expect(screen.queryByText("Hidden text")).toBeNull();
  expect(screen.queryByRole("button", { name: "Withdraw RI-2" })).toBeNull();
  await waitFor(() => expect(screen.queryByText("Secret risk")).toBeNull());
  expect(callsTo(fetchMock, RECORD)).toHaveLength(1);
});

// Merge with packet 158 (AC-29): a live access loss, for example a project made restricted, purges
// the page. The register, the counts and an open detail go before the reread answers, and the 404
// rereads then show none of them
test.each([
  ["subscription.closed", { type: "subscription.closed", reason: "access" }],
  ["view.refetch", { type: "view.refetch" }],
])("AC7: %s on the project clears the register and the detail", async (_name, frame) => {
  const gone = deferred();
  const notFound = () => json({ type: "not_found" }, 404);
  let reads = 0;
  const fetchMock = stubApi({
    [READ]: () => (++reads >= 3 ? gone.promise.then(notFound) : json(VIEW)),
    [REGISTER]: answers(page([SECRET]), page([SECRET]), notFound()),
    [RECORD]: answers(SECRET, notFound()),
  });
  const socket = await livePage(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Open RI-2" }));
  await screen.findByText("Hidden text");
  socket.frame({ ...frame, sub: socket.subOf(TOPIC) });
  expect(screen.queryByText("Secret risk")).toBeNull();
  expect(screen.queryByText("Hidden text")).toBeNull();
  expect(screen.queryByLabelText("Unresolved risks and issues")).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(3));
  gone.resolve(notFound());
  expect(await screen.findByText("This project was not found.")).toBeTruthy();
  await wait(400);
  expect(screen.queryByText("Secret risk")).toBeNull();
  expect(screen.queryByText("Hidden text")).toBeNull();
});
