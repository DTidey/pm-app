// Packet 172 AC6, AC7 (spec 147 section f, I4-16b, AT-76, AT-107.33, AC-29 rule 9): the field
// values of the project list, and the purge of project field values in every open tab.
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { PURGE_CHANNEL } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { ProjectList } from "./ProjectList";
import { ProjectOverview } from "./ProjectOverview";
import { PROJECT_VIEW, ProjectPurgeContext, ProjectPurges } from "./projectPurge";
import type { RecordFieldValue } from "./RecordFields";
import { CONTRIBUTOR, NOT_RATED_RAG, OWNER, PROJECT_ID, VIEWER, callsTo, deferred, json, stubApi } from "./testSupport";

const LIST = "GET /api/v1/projects?limit=200";
const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const TOPIC = `project:${PROJECT_ID}`;
const OTHER_PROJECT = "0190a000-0000-7000-8000-000000000099";

function value(key: string, label: string, fieldValue: unknown, type = "text"): RecordFieldValue {
  return {
    field_id: `0190f000-0000-7000-8000-0000000${key.length}${key.charCodeAt(0)}`.slice(0, 36),
    key,
    tier: "organisation",
    label,
    help_text: null,
    type,
    settings: {},
    display_order: 0,
    value: fieldValue,
    required_on_create: false,
  };
}

const SPONSOR = value("f_sponsor", "Sponsor", "Finance board");
const SECRET = value("f_secret", "Secret budget", "GBP 2m");
const EMPTY = value("f_empty", "Empty field", null);

function row(id: string, name: string, custom: RecordFieldValue[]) {
  return {
    id,
    display_id: id === PROJECT_ID ? "P-7" : "P-8",
    name,
    lifecycle_status: "active",
    task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
    custom_values: custom,
  };
}

function page(...items: ReturnType<typeof row>[]) {
  return { items, total: items.length, next_cursor: null };
}

// A fake BroadcastChannel bus: a post reaches every other open channel of the same name.
class FakeChannel {
  static channels: FakeChannel[] = [];
  readonly posted: unknown[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(data: unknown): void {
    this.posted.push(data);
    for (const other of FakeChannel.channels) {
      if (other !== this && !other.closed && other.name === this.name) {
        other.onmessage?.(new MessageEvent("message", { data }));
      }
    }
  }
  close(): void {
    this.closed = true;
  }
}

let clients: LiveClient[] = [];

beforeEach(() => {
  FakeChannel.channels = [];
  vi.stubGlobal("BroadcastChannel", FakeChannel);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
});

// One tab with the project list of a Portfolio viewer and its own purges.
function listTab(purges = new ProjectPurges()) {
  render(
    <ProjectPurgeContext.Provider value={purges}>
      <ProjectList me={VIEWER} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </ProjectPurgeContext.Provider>,
  );
  return purges;
}

test("AC6, AT-76: a viewer row shows the set values that the server returns, and no empty field", async () => {
  stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", [SPONSOR, EMPTY]))) });
  listTab();
  const table = await screen.findByRole("table");
  expect(within(table).getByRole("columnheader", { name: "Fields" })).toBeTruthy();
  const project = within(table).getByRole("row", { name: /Website relaunch/ });
  expect(within(project).getByText("Sponsor")).toBeTruthy();
  expect(within(project).getByText("Finance board")).toBeTruthy();
  expect(within(project).queryByText("Empty field")).toBeNull();
  // The server sent no "Contributors only" field, so none shows (AC-25 rule 10).
  expect(within(project).queryByText("Secret budget")).toBeNull();
});

test("AC6: a Contributor row shows every set value, a Contributors only one too", async () => {
  stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", [SPONSOR, SECRET]))) });
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  expect(await screen.findByText("GBP 2m")).toBeTruthy();
});

test("AC6: a list with no readable field has no Fields column", async () => {
  stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", []))) });
  listTab();
  const table = await screen.findByRole("table");
  expect(within(table).queryByRole("columnheader", { name: "Fields" })).toBeNull();
});

test("adversarial: a value and a label with HTML tags show as text", async () => {
  stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", [value("f_html", "<i>Label</i>", "<b>bold</b>")]))) });
  listTab();
  expect(await screen.findByText("<b>bold</b>")).toBeTruthy();
  expect(screen.getByText("<i>Label</i>")).toBeTruthy();
  expect(screen.getByRole("table").querySelector("b, i")).toBeNull();
});

test("AC7, AC-29 rule 9: a purge of another tab hides the values of the project before the reread answers", async () => {
  const reread = deferred();
  let reads = 0;
  const fetchMock = stubApi({
    [LIST]: () =>
      ++reads === 1
        ? json(page(row(PROJECT_ID, "Website relaunch", [SPONSOR]), row(OTHER_PROJECT, "Warehouse", [value("f_site", "Site", "North")])))
        : reread.promise,
  });
  listTab();
  expect(await screen.findByText("Finance board")).toBeTruthy();
  // Another tab purges the project page data of the project, for example after `view.refetch`.
  const otherTab = new ProjectPurges();
  const stop = otherTab.subscribe(() => undefined);
  otherTab.purge(PROJECT_ID);
  await waitFor(() => expect(screen.queryByText("Finance board")).toBeNull());
  // The other project keeps its values, and the list reads again.
  expect(screen.getByText("North")).toBeTruthy();
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
  // The reread holds no value of the field that became Contributors only.
  reread.resolve(json(page(row(PROJECT_ID, "Website relaunch", []), row(OTHER_PROJECT, "Warehouse", [value("f_site", "Site", "South")]))));
  await screen.findByText("South");
  expect(screen.queryByText("Finance board")).toBeNull();
  stop();
});

test("adversarial: a purge of a project that is not in the list changes nothing and reads nothing", async () => {
  const fetchMock = stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", [SPONSOR]))) });
  listTab();
  expect(await screen.findByText("Finance board")).toBeTruthy();
  const otherTab = new ProjectPurges();
  const stop = otherTab.subscribe(() => undefined);
  otherTab.purge(OTHER_PROJECT);
  expect(screen.getByText("Finance board")).toBeTruthy();
  expect(callsTo(fetchMock, LIST)).toHaveLength(1);
  stop();
});

test("adversarial: a crafted purge message of another view or an overlong ID changes nothing", async () => {
  const fetchMock = stubApi({ [LIST]: () => json(page(row(PROJECT_ID, "Website relaunch", [SPONSOR]))) });
  listTab();
  expect(await screen.findByText("Finance board")).toBeTruthy();
  const sender = new FakeChannel(PURGE_CHANNEL);
  sender.postMessage({ view: "discussion", project_id: PROJECT_ID });
  sender.postMessage({ view: PROJECT_VIEW, project_id: "x".repeat(65) });
  sender.postMessage({ view: PROJECT_VIEW });
  expect(screen.getByText("Finance board")).toBeTruthy();
  expect(callsTo(fetchMock, LIST)).toHaveLength(1);
});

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
  risk_count: 0,
  issue_count: 0,
};

// One tab with its own live client, its own purges and the project page of a Portfolio viewer.
function pageTab() {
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
    <ProjectPurgeContext.Provider value={new ProjectPurges()}>
      <LiveContext.Provider value={client}>
        <ProjectOverview projectId={PROJECT_ID} me={VIEWER} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </LiveContext.Provider>
    </ProjectPurgeContext.Provider>,
  );
  return server;
}

test("AT-107.33: a mark change refetch removes the value from the project page in both tabs before the reread", async () => {
  let open: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    open = resolve;
  });
  let reads = 0;
  const fetchMock = stubApi({
    [READ]: async () => {
      if (++reads <= 4) {
        return json({ ...VIEW, custom_values: [SPONSOR] });
      }
      await gate; // each tab rereads. Both answers wait, and neither holds the value.
      return json({ ...VIEW, custom_values: [] });
    },
  });
  const first = pageTab();
  const second = pageTab();
  await waitFor(() => expect(screen.getAllByText("Finance board")).toHaveLength(2));
  const socket = first.accept();
  second.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(4));
  // The server sends `view.refetch` to the first tab only. The purge reaches the second over the
  // channel, so both tabs drop the value at once.
  socket.frame({ type: "view.refetch", sub: socket.subOf(TOPIC) });
  expect(screen.queryAllByText("Finance board")).toHaveLength(0);
  open();
  await waitFor(() => expect(screen.getAllByRole("heading", { level: 2, name: "Website relaunch (P-7)" })).toHaveLength(2));
  expect(screen.queryAllByText("Finance board")).toHaveLength(0);
});
