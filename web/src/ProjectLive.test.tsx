// Packet 153 AC5: the live project page (`useLiveProject`) and the board header subscription.
// AT-62 (project page): a change of another user reaches the open page. AT-85 (counts part): a
// counts frame reloads the counts. AC-29: an access closure, a denial and a refetch purge the shown
// project in every tab over the `pm-purge` channel, before the reload answers.
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import { DISCUSSION_VIEW, PURGE_CHANNEL } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import { ProjectOverview } from "./ProjectOverview";
import { PROJECT_VIEW, ProjectPurgeContext, ProjectPurges } from "./projectPurge";
import {
  CONTRIBUTOR,
  OWNER,
  PROJECT_ID,
  VIEWER,
  board,
  callsTo,
  card,
  deferred,
  json,
  NOT_RATED_RAG,
  stubApi,
} from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project:${PROJECT_ID}`;
const OTHER_PROJECT = "0190a000-0000-7000-8000-000000000099";
const COUNTS = { todo: 2, in_progress: 1, blocked: 3, done: 4 };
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
  task_counts: COUNTS,
  rag: NOT_RATED_RAG,
};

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

function newClient(server: FakeServer): LiveClient {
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
  return client;
}

// One tab: its own live client, its own purges and the project page of a Portfolio viewer.
function renderTab() {
  const server = new FakeServer();
  const client = newClient(server);
  const purges = new ProjectPurges();
  render(
    <ProjectPurgeContext.Provider value={purges}>
      <LiveContext.Provider value={client}>
        <ProjectOverview projectId={PROJECT_ID} me={VIEWER} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </LiveContext.Provider>
    </ProjectPurgeContext.Provider>,
  );
  return { server };
}

function heading(name: string) {
  return screen.findByRole("heading", { level: 2, name });
}

function counts(): string[] {
  const table = screen.getByRole("table", { name: "Task counts" });
  return within(table)
    .getAllByRole("cell")
    .map((cell) => cell.textContent ?? "");
}

function changed(socket: FakeSocket, change: string, project = PROJECT_ID) {
  socket.frame({ type: "project.changed", sub: socket.subOf(TOPIC), project_id: project, change });
}

function wait(ms: number) {
  return act(() => new Promise((resolve) => setTimeout(resolve, ms)));
}

// The page shows its first answer, the connection opens and the server confirms the project
// subscription. The page then loads again (RT-07).
async function livePage(fetchMock: ReturnType<typeof stubApi>) {
  const tab = renderTab();
  await heading("Website relaunch (P-7)");
  const socket = tab.server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  return socket;
}

// Answers the reads in order. The last answer repeats.
function reads(...answers: object[]) {
  let index = 0;
  return () => json(answers[Math.min(index++, answers.length - 1)]);
}

// AC5 (AT-62 project page, RT-01): the page subscribes to its project topic. A `detail` frame
// opens one 300 ms window, so two frames give one reload, and the page shows the new name
test("AT-62: a detail change reloads the project page once after the window", async () => {
  const fetchMock = stubApi({ [READ]: reads(VIEW, VIEW, { ...VIEW, name: "Renamed" }) });
  const socket = await livePage(fetchMock);
  expect(socket.sent.filter((m) => m.type === "subscribe").map((m) => m.topic)).toEqual([TOPIC]);
  changed(socket, "detail");
  changed(socket, "detail");
  await heading("Renamed (P-7)");
  await wait(400);
  expect(callsTo(fetchMock, READ)).toHaveLength(3);
});

// AC5 (AT-85 counts part, AT-62): a counts frame reloads the counts of a viewer's page
test("AT-85: a counts change reloads the task counts", async () => {
  const fetchMock = stubApi({ [READ]: reads(VIEW, VIEW, { ...VIEW, task_counts: { ...COUNTS, todo: 3 } }) });
  const socket = await livePage(fetchMock);
  changed(socket, "counts");
  await waitFor(() => expect(counts()).toEqual(["3", "1", "3", "4"]));
});

// AC5 adversarial: a frame of another project, a change type that the page does not show yet and a
// board frame type reload nothing
test("a frame of another project or of an unknown change reloads nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  const socket = await livePage(fetchMock);
  changed(socket, "detail", OTHER_PROJECT);
  // Packet 162: `risks_issues` is a page change now. `fields` is not one yet (I4-16b).
  changed(socket, "fields");
  socket.frame({ type: "column.changed", sub: socket.subOf(TOPIC), column: "todo", change: "created" });
  await wait(400);
  expect(callsTo(fetchMock, READ)).toHaveLength(2);
});

// AC5 (AC-27 rule 19, AC-29): `subscription.closed {access}` purges the page in this tab and in
// another tab at once, before the reload answers. The reload then shows the denial. The purge
// message names only the view and the project
test("subscription.closed purges the page in every tab before the reload answers", async () => {
  const gone = deferred();
  let count = 0;
  const fetchMock = stubApi({ [READ]: () => (++count >= 5 ? gone.promise : json(VIEW)) });
  const first = renderTab();
  const second = renderTab();
  await waitFor(() => expect(screen.getAllByRole("heading", { level: 2, name: "Website relaunch (P-7)" })).toHaveLength(2));
  const socket = first.server.accept();
  second.server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(4));
  socket.frame({ type: "subscription.closed", sub: socket.subOf(TOPIC), reason: "access" });
  expect(screen.queryByText("Website relaunch (P-7)")).toBeNull();
  expect(screen.queryByRole("table", { name: "Task counts" })).toBeNull();
  const posted = FakeChannel.channels.filter((c) => c.name === PURGE_CHANNEL).flatMap((c) => c.posted);
  expect(posted).toEqual([{ view: PROJECT_VIEW, project_id: PROJECT_ID }]);
  gone.resolve(json({ detail: "not found" }, 404));
  await waitFor(() => expect(screen.getAllByText("This project was not found.")).toHaveLength(2));
  expect(screen.queryByText("Website relaunch (P-7)")).toBeNull();
});

// AC5 (AC-29 rule 2): `view.refetch` purges and reads again. The page keeps the subscription
test("view.refetch purges the page and shows only what the reload returns", async () => {
  const fetchMock = stubApi({ [READ]: reads(VIEW, VIEW, { ...VIEW, name: "After refetch" }) });
  const socket = await livePage(fetchMock);
  socket.frame({ type: "view.refetch", sub: socket.subOf(TOPIC) });
  expect(screen.queryByText("Website relaunch (P-7)")).toBeNull();
  await heading("After refetch (P-7)");
  expect(socket.sent.filter((m) => m.type === "subscribe")).toHaveLength(1);
});

// AC5 adversarial: a purge message of another project, a discussion purge and a crafted message on
// the shared channel change nothing on the page
test("a purge message of another project or of another view changes nothing", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  await livePage(fetchMock);
  const channel = FakeChannel.channels.find((c) => c.name === PURGE_CHANNEL && !c.closed);
  expect(channel).toBeDefined();
  for (const data of [
    { view: PROJECT_VIEW, project_id: OTHER_PROJECT },
    { view: DISCUSSION_VIEW, task_id: PROJECT_ID },
    { view: PROJECT_VIEW, project_id: 7 },
    "project-page",
  ]) {
    act(() => channel?.onmessage?.(new MessageEvent("message", { data })));
  }
  await wait(50);
  expect(screen.getByText("Website relaunch (P-7)")).toBeTruthy();
  expect(callsTo(fetchMock, READ)).toHaveLength(2);
});

// AC5: an `error {limit}` is no access loss. The page keeps its data
test("an error answer of another code keeps the page", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW) });
  const socket = await livePage(fetchMock);
  socket.frame({ type: "error", sub: socket.subOf(TOPIC), code: "limit" });
  await wait(50);
  expect(screen.getByText("Website relaunch (P-7)")).toBeTruthy();
  expect(FakeChannel.channels.flatMap((c) => c.posted)).toEqual([]);
});

// AC5 (spec 147 section h): the project board header subscribes to the project topic too. A
// `detail` change reloads the board, so the header shows the new name. A counts frame does not:
// the board has its own column frames
test("the board header reloads the board on a detail change only", async () => {
  const renamed = board([card(1, "todo")]);
  renamed.project = { ...renamed.project, name: "Renamed board" };
  let count = 0;
  const fetchMock = stubApi({
    [BOARD]: () => json(++count >= 3 ? renamed : board([card(1, "todo")])),
    [READ]: () => json(VIEW),
  });
  const server = new FakeServer();
  render(
    <LiveContext.Provider value={newClient(server)}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByText("T-1");
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(socket.sent.filter((m) => m.type === "subscribe").map((m) => m.topic)).toEqual([
    `project-board:${PROJECT_ID}`,
    TOPIC,
  ]);
  changed(socket, "counts");
  await wait(400);
  expect(callsTo(fetchMock, BOARD)).toHaveLength(2);
  changed(socket, "detail");
  await screen.findByRole("heading", { level: 2, name: /^Renamed board/ });
  // The header holds no project page data: it opens no purge channel
  expect(FakeChannel.channels.filter((c) => c.name === PURGE_CHANNEL)).toEqual([]);
});

// Round 2: the topics that the last socket subscribed to, in order.
function subscribed(socket: FakeSocket): unknown[] {
  return socket.sent.filter((m) => m.type === "subscribe").map((m) => m.topic);
}

// Round 2 (AC5, AC-29): after `subscription.closed {access}` or a `not_found` denial, the page reads
// again. When the read is ok, the page subscribes again on the same connection
test.each([
  ["subscription.closed", { type: "subscription.closed", reason: "access" }],
  ["error not_found", { type: "error", code: "not_found" }],
])("the page subscribes again after %s and an ok reload", async (_name, closing) => {
  const fetchMock = stubApi({ [READ]: reads(VIEW, VIEW, { ...VIEW, name: "Readable again" }) });
  const socket = await livePage(fetchMock);
  socket.frame({ ...closing, sub: socket.subOf(TOPIC) });
  await heading("Readable again (P-7)");
  await waitFor(() => expect(subscribed(socket)).toEqual([TOPIC, TOPIC]));
});

// Round 2 (AC5, RT-07): after a reconnect, the client subscribes the page again, and the page
// reloads on the new `subscribed`
test("the page subscribes again after a reconnect and reloads", async () => {
  const fetchMock = stubApi({ [READ]: reads(VIEW, VIEW, { ...VIEW, name: "After reconnect" }) });
  const tab = renderTab();
  await heading("Website relaunch (P-7)");
  tab.server.accept();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  tab.server.last.serverClose(1006);
  await waitFor(() => expect(tab.server.sockets).toHaveLength(2), { timeout: 3000 });
  const socket = tab.server.accept();
  expect(subscribed(socket)).toEqual([TOPIC]);
  await heading("After reconnect (P-7)");
});

function renderBoard() {
  const server = new FakeServer();
  render(
    <LiveContext.Provider value={newClient(server)}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  return server;
}

// The board shows, the connection opens and both subscriptions are confirmed.
async function liveBoard(fetchMock: ReturnType<typeof stubApi>) {
  const server = renderBoard();
  await screen.findByText("T-1");
  const socket = server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  return { server, socket };
}

// Round 2 (AC5, finding 2): the board header has no purge. After `subscription.closed {access}`
// or a `not_found` denial of the project topic, the board reads again, stays shown, and the header
// subscribes again. A later `detail` frame on the new subscription reloads the board
test.each([
  ["subscription.closed", { type: "subscription.closed", reason: "access" }],
  ["error not_found", { type: "error", code: "not_found" }],
])("the board header subscribes again after %s and an ok board reload", async (_name, closing) => {
  const renamed = board([card(1, "todo")]);
  renamed.project = { ...renamed.project, name: "Renamed board" };
  let count = 0;
  const fetchMock = stubApi({ [BOARD]: () => json(++count >= 4 ? renamed : board([card(1, "todo")])) });
  const { socket } = await liveBoard(fetchMock);
  const boardTopic = `project-board:${PROJECT_ID}`;
  socket.frame({ ...closing, sub: socket.subOf(TOPIC) });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  await waitFor(() => expect(subscribed(socket)).toEqual([boardTopic, TOPIC, TOPIC]));
  expect(screen.getByText("T-1")).toBeTruthy();
  socket.frame({ type: "subscribed", sub: socket.subOf(TOPIC) });
  changed(socket, "detail");
  await screen.findByRole("heading", { level: 2, name: /^Renamed board/ });
});

// Round 2 (AC5): `view.refetch` of the project topic reloads the board. The header subscription
// stays open, so no new subscribe goes out
test("the board header reloads the board on view.refetch and keeps its subscription", async () => {
  const fetchMock = stubApi({ [BOARD]: () => json(board([card(1, "todo")])) });
  const { socket } = await liveBoard(fetchMock);
  socket.frame({ type: "view.refetch", sub: socket.subOf(TOPIC) });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(3));
  await wait(50);
  expect(subscribed(socket)).toEqual([`project-board:${PROJECT_ID}`, TOPIC]);
});

// Round 2 (AC5, RT-07): after a reconnect, the client subscribes the board and the header again
test("the board header subscribes again after a reconnect", async () => {
  const fetchMock = stubApi({ [BOARD]: () => json(board([card(1, "todo")])) });
  const { server } = await liveBoard(fetchMock);
  server.last.serverClose(1006);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  const socket = server.accept();
  expect(subscribed(socket)).toEqual([`project-board:${PROJECT_ID}`, TOPIC]);
});
