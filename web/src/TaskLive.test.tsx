// Packet 030 AC5 to AC12: the live task page and the open-editor notice, with a real LiveClient on
// a fake socket (RT-01, RT-03, RT-07, AC-29).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import type { ActivityEntry, Page, TaskDetail as Task } from "./taskApi";
import { EDITOR_CLOSED, TASK_GONE, TaskDetail } from "./TaskDetail";
import { CONFLICT_MESSAGE } from "./TaskEditForm";
import {
  CONTRIBUTOR,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000030";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;
const TEAMS = "GET /api/v1/teams?limit=200";
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const LINK_OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `task:${TASK_ID}`;
const MARKER = "X-PM-Interaction";
const NOT_FOUND = () => json({ type: "not_found", title: "Not found.", status: 404 }, 404);

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-30",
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
  occurred_at: "2026-12-15T09:30:15.123456Z",
  actor: ADA,
  action: "task.created",
  state: "todo",
  team: { id: PLATFORM.id, name: "Platform" },
  project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
};

function activity(items: ActivityEntry[] = [CREATED]): Page<ActivityEntry> {
  return { items, total: items.length, next_cursor: null };
}

// Answers in order. The last answer repeats. A function answer runs at its turn.
function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return (init) => {
    const body = bodies[Math.min(index++, bodies.length - 1)];
    return typeof body === "function" ? (body as Handler)(init) : json(body);
  };
}

const teams = { items: [PLATFORM].map((t) => ({ ...t, retired: false })), total: 1, next_cursor: null };

function stub(extra: Record<string, Handler> = {}) {
  return stubApi({
    [TASK]: answers(task()),
    [ACTIVITY]: answers(activity()),
    [TEAMS]: answers(teams),
    [CANDIDATES]: answers({ items: [ADA, BEA], total: 2, next_cursor: null }),
    [LINK_OPTIONS]: answers({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ...extra,
  });
}

let clients: LiveClient[] = [];

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function newClient(server: FakeServer) {
  const signals = { onSessionEnded: vi.fn(), onCheckSession: vi.fn() };
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    ...signals,
  });
  clients.push(client);
  client.start();
  return { client, signals };
}

function renderLive(withBoard = false) {
  const server = new FakeServer();
  const { client, signals } = newClient(server);
  const onSignedOut = vi.fn<() => void>();
  const view = render(
    <LiveContext.Provider value={client}>
      {withBoard && <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />}
      <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />
    </LiveContext.Provider>,
  );
  return { server, client, signals, onSignedOut, view };
}

// The page shows its first answer, the connection opens and the server confirms the task
// subscription. The page then loads again (RT-07).
async function liveTask(fetchMock: ReturnType<typeof stubApi>) {
  const live = renderLive();
  await screen.findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  live.server.accept();
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  await waitFor(() => expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(2));
  return { ...live, sub: live.server.last.subOf(TOPIC) };
}

function changed(socket: FakeSocket, sub: string, change = "detail", taskId = TASK_ID) {
  socket.frame({ type: "task.changed", sub, task_id: taskId, change });
}

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));

async function openEditor(draft = "My draft") {
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  const title = within(form).getByLabelText("Title") as HTMLInputElement;
  title.focus();
  fireEvent.change(title, { target: { value: draft } });
  return { form, title };
}

// The polite region of the editor notice. It is always in the form.
function notice(form: HTMLElement): string {
  const regions = within(form).getAllByRole("status");
  return regions.map((region) => region.textContent ?? "").join("");
}

// AC6 (RT-07): the page subscribes to its topic through the live client. The first load is a user
// action, and the load after `subscribed` is background traffic. The unmount unsubscribes
test("the page subscribes to its task topic, reloads after subscribed and unsubscribes on unmount", async () => {
  const fetchMock = stub();
  const { server, view, sub } = await liveTask(fetchMock);
  expect(server.last.sent).toContainEqual({ type: "subscribe", sub, topic: TOPIC });
  expect(headersOf(callsTo(fetchMock, TASK)[0])[MARKER]).toBe("user");
  expect(headersOf(callsTo(fetchMock, TASK)[1])[MARKER]).toBeUndefined();
  expect(headersOf(callsTo(fetchMock, ACTIVITY)[1])[MARKER]).toBeUndefined();
  view.unmount();
  expect(server.last.sent).toContainEqual({ type: "unsubscribe", sub });
});

// AC7 (RT-01, AT-62.5, AT-62.19, AT-62.20): two frames in one window give one background reload.
// The page shows the new title, status, assignees and activity without a manual refresh
test("a task.changed frame reloads the page once and shows the new values, without the marker", async () => {
  const moved: ActivityEntry = {
    id: "a2",
    occurred_at: "2026-12-15T09:31:00.000000Z",
    actor: BEA,
    action: "task.workflow_changed",
    from_state: "blocked",
    to_state: "done",
  };
  const fresh = task({ title: "New title", status: "done", assignees: [ADA, BEA], change_revision: 5, updated_by: BEA });
  const fetchMock = stub({
    [TASK]: answers(task(), task(), fresh),
    [ACTIVITY]: answers(activity(), activity(), activity([moved, CREATED])),
  });
  const { server, sub } = await liveTask(fetchMock);
  changed(server.last, sub, "workflow");
  changed(server.last, sub, "detail");
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
  await screen.findByRole("heading", { level: 2, name: "New title (T-30)" });
  expect(screen.getByText("Done")).toBeTruthy();
  expect(within(screen.getByRole("region", { name: "Assignees" })).getByText("Bea Builder")).toBeTruthy();
  expect(within(screen.getByRole("region", { name: "Activity" })).getAllByText(/Bea Builder/).length).toBeGreaterThan(0);
  await wait(400);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
  expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(3);
  expect(headersOf(callsTo(fetchMock, TASK)[2])[MARKER]).toBeUndefined();
  expect(headersOf(callsTo(fetchMock, ACTIVITY)[2])[MARKER]).toBeUndefined();
});

// AC7 adversarial: a frame of another sub, a frame that names another task, an unknown type and a
// board frame on the task sub reload nothing
test("frames of another sub or another task reload nothing", async () => {
  const fetchMock = stub();
  const { server, sub } = await liveTask(fetchMock);
  changed(server.last, "s99", "detail");
  changed(server.last, sub, "detail", "0190c000-0000-7000-8000-0000000000ff");
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
  server.last.frame({ type: "task.changed", sub });
  await wait(400);
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
});

// AC7 (DEC-31.4, RT-01): the window starts at the first frame and does not restart on later
// frames, so a stream of frames cannot hold the reload. Packet 058: fake timers, as in the board
// test, so a slow runner cannot move the second frame out of the first window
test("the debounce window starts at the first frame and does not restart", async () => {
  const fetchMock = stub();
  const { server, sub } = await liveTask(fetchMock);
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  try {
    changed(server.last, sub);
    await vi.advanceTimersByTimeAsync(200);
    changed(server.last, sub);
    await vi.advanceTimersByTimeAsync(99);
    expect(callsTo(fetchMock, TASK)).toHaveLength(2);
    await vi.advanceTimersByTimeAsync(1);
    expect(callsTo(fetchMock, TASK)).toHaveLength(3);
    await vi.advanceTimersByTimeAsync(400);
    expect(callsTo(fetchMock, TASK)).toHaveLength(3); // the second frame joined the first window
  } finally {
    vi.useRealTimers();
  }
});

// AC8 (RT-03, AT-63.1 to AT-63.3, AT-31.6): another user edits the task while B types. The reload
// runs while B types. The draft and the focus stay. The form says who changed the task and lists
// the current values. The page shows the new values
test("the editor keeps the draft and the focus, and shows Changed by with the current values", async () => {
  const held = deferred();
  const theirs = task({ title: "Their title", description: "Their text", detail_revision: 2, change_revision: 4, updated_by: BEA });
  const fetchMock = stub({ [TASK]: answers(task(), task(), () => held.promise) });
  const { server, sub } = await liveTask(fetchMock);
  const { form, title } = await openEditor("My draft");
  expect(notice(form)).toBe("");
  changed(server.last, sub);
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  fireEvent.change(title, { target: { value: "My draft, longer" } });
  held.resolve(json(theirs));
  await screen.findByRole("heading", { level: 2, name: "Their title (T-30)" });
  expect(notice(form)).toBe("Changed by Bea Builder.");
  const current = screen.getByLabelText("Current values");
  expect(within(current).getByText("Current title").nextSibling?.textContent).toBe("Their title");
  expect(within(current).getByText("Current description").nextSibling?.textContent).toBe("Their text");
  expect(within(current).queryByText("Current responsible team")).toBeNull();
  expect(title.value).toBe("My draft, longer");
  expect(document.activeElement).toBe(title);
  expect((within(form).getByLabelText("Description") as HTMLTextAreaElement).value).toBe("First draft");
});

// AC8, AC9 (AT-63, the assignee-change case, D-05): an assignee change shows the notice and lists
// no current values. The save still sends the base detail revision and succeeds
test("an assignee change shows the notice, and the save with the base revision succeeds", async () => {
  const assigned = task({ assignees: [ADA, BEA], change_revision: 4, updated_by: BEA });
  const fetchMock = stub({
    [TASK]: answers(task(), task(), assigned),
    [PATCH]: () => json(task({ title: "My draft", detail_revision: 2, change_revision: 5, updated_by: ADA })),
  });
  const { server, sub } = await liveTask(fetchMock);
  const { form } = await openEditor("My draft");
  changed(server.last, sub);
  await waitFor(() => expect(notice(form)).toBe("Changed by Bea Builder."));
  expect(screen.queryByLabelText("Current values")).toBeNull();
  expect(within(screen.getByRole("region", { name: "Assignees" })).getByText("Bea Builder")).toBeTruthy();
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(headersOf(callsTo(fetchMock, PATCH)[0])["If-Match"]).toBe('"1"');
});

// AC5 (client), AC8: the notice uses change_revision only. A reload with the same counter shows
// no notice. A higher counter shows it, also when the activity has no new entry (a commit whose
// entry sorts before the editor opened)
test("the notice follows change_revision only, not the activity", async () => {
  const fetchMock = stub({
    [TASK]: answers(task(), task(), task(), task({ change_revision: 4, updated_by: BEA })),
  });
  const { server, sub } = await liveTask(fetchMock);
  const { form } = await openEditor();
  changed(server.last, sub);
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  await wait(50);
  expect(notice(form)).toBe("");
  changed(server.last, sub);
  await waitFor(() => expect(notice(form)).toBe("Changed by Bea Builder."));
  expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(4);
});

// AC8: a change of the same user in another tab names the user. An empty name is "Unnamed user"
test.each([
  [ADA, "Changed by Ada Lovelace."],
  [{ id: BEA.id, name: "" }, "Changed by Unnamed user."],
])("the notice names the last actor %#", async (actor, text) => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), task({ change_revision: 4, updated_by: actor })) });
  const { server, sub } = await liveTask(fetchMock);
  const { form } = await openEditor();
  changed(server.last, sub);
  await waitFor(() => expect(notice(form)).toBe(text));
});

// AC9 (AT-63.5, AT-63.6, AT-28, CON-01): after an edit of another user, the save gets the
// conflict answer. The draft stays, and the notice goes because the base is now the current task
test("after an edit of another user, the save conflicts, keeps the draft and ends the notice", async () => {
  const theirs = task({ title: "Their title", detail_revision: 2, change_revision: 4, updated_by: BEA });
  const fetchMock = stub({
    [TASK]: answers(task(), task(), theirs),
    [PATCH]: () => json({ type: "revision_conflict", title: "x", status: 409, current: theirs }, 409),
  });
  const { server, sub } = await liveTask(fetchMock);
  const { form, title } = await openEditor("My draft");
  changed(server.last, sub);
  await waitFor(() => expect(notice(form)).toBe("Changed by Bea Builder."));
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText(CONFLICT_MESSAGE);
  expect(headersOf(callsTo(fetchMock, PATCH)[0])["If-Match"]).toBe('"1"');
  expect(title.value).toBe("My draft");
  expect(notice(form)).toBe("");
});

// AC10 (AT-63.4, AT-63.7, AC-29 rules 3 and 4, AC-27 rule 19): subscription.closed purges at once.
// The waiting window is dropped. The task, the activity and the editor with its draft go. The
// notice names no task. One reload runs and shows the not-found answer
test("subscription.closed purges the page and the editor at once, then the reload shows not found", async () => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), NOT_FOUND) });
  const { server, sub } = await liveTask(fetchMock);
  await openEditor("Secret draft");
  changed(server.last, sub);
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  const main = document.body;
  expect(screen.queryByRole("form", { name: "Edit task" })).toBeNull();
  for (const text of ["Write docs", "First draft", "Ada Lovelace", "Website relaunch", "Secret draft"]) {
    expect(main.textContent).not.toContain(text);
  }
  expect(screen.queryByDisplayValue("Secret draft")).toBeNull();
  expect(screen.getByRole("heading", { level: 2, name: "Task" })).toBeTruthy();
  expect(screen.getByText(EDITOR_CLOSED).getAttribute("role")).toBe("status");
  await screen.findByText("This task was not found.");
  // Round 3 hand fix: the not-found purge keeps the editor notice.
  expect(screen.getByText(EDITOR_CLOSED).getAttribute("role")).toBe("status");
  expect(screen.queryByText(TASK_GONE, { exact: true })).toBeNull();
  await wait(400);
  expect(screen.getByText(EDITOR_CLOSED)).toBeTruthy();
  expect(callsTo(fetchMock, TASK)).toHaveLength(3); // the purge reload only, the window was dropped
  expect(main.textContent).not.toContain("Write docs");
});

// AC10 (AC-29 rule 4): a reload in flight at the purge applies nothing of its answer
test("a reload in flight at the purge applies nothing", async () => {
  const held = deferred();
  const fetchMock = stub({ [TASK]: answers(task(), task(), () => held.promise, NOT_FOUND) });
  const { server, sub } = await liveTask(fetchMock);
  changed(server.last, sub);
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  expect(screen.getByText(TASK_GONE)).toBeTruthy();
  await screen.findByText("This task was not found.");
  held.resolve(json(task({ title: "Late secret", change_revision: 9 })));
  await wait(50);
  expect(document.body.textContent).not.toContain("Late secret");
});

// AC10 (AC-29 rule 4): a save that answers after the purge reports nothing and shows nothing
test("a save that answers after the purge reports nothing and shows nothing", async () => {
  const held = deferred();
  const fetchMock = stub({ [TASK]: answers(task(), task(), NOT_FOUND), [PATCH]: () => held.promise });
  const { server, sub } = await liveTask(fetchMock);
  const { form } = await openEditor("My draft");
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(callsTo(fetchMock, PATCH)).toHaveLength(1));
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  await screen.findByText("This task was not found.");
  held.resolve(json(task({ title: "Saved secret", detail_revision: 2, change_revision: 4 })));
  await wait(50);
  expect(document.body.textContent).not.toContain("Saved secret");
  expect(screen.queryByText("Saved.")).toBeNull();
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
});

// AC10: after subscription.closed, an ok reload (the user can read the task again) shows the task,
// and the page subscribes again with a new sub
test("after subscription.closed and an ok reload, the page subscribes again", async () => {
  const fetchMock = stub();
  const { server, sub } = await liveTask(fetchMock);
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  await screen.findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  await waitFor(() => expect(server.last.subOf(TOPIC)).not.toBe(sub));
  const renewed = server.last.subOf(TOPIC);
  server.last.frame({ type: "subscribed", sub: renewed });
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(4));
});

// AC10 (RT-03 exception): a live reload that answers not-found closes the editor with the same
// notice and discards the draft
test("a not-found reload after a frame closes the editor and discards the draft", async () => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), NOT_FOUND) });
  const { server, sub } = await liveTask(fetchMock);
  await openEditor("Secret draft");
  changed(server.last, sub);
  await screen.findByText("This task was not found.");
  expect(screen.getByText(EDITOR_CLOSED)).toBeTruthy();
  expect(screen.queryByRole("form", { name: "Edit task" })).toBeNull();
  expect(screen.queryByDisplayValue("Secret draft")).toBeNull();
  expect(document.body.textContent).not.toContain("Write docs");
});

// AC10: an error at subscribe is not proof of an access loss. One reload runs, and the draft stays
// when the task is still readable. The page does not subscribe again on the same connection
test("an error at subscribe reloads once and keeps the draft of a readable task", async () => {
  const fetchMock = stub();
  const { server } = renderLive();
  await screen.findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  const { title } = await openEditor("My draft");
  server.last.open();
  const sub = server.last.subOf(TOPIC);
  server.last.frame({ type: "error", sub, code: "limit" });
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  await wait(50);
  expect(title.value).toBe("My draft");
  expect(server.last.sent.filter((message) => message.type === "subscribe")).toHaveLength(1);
});

// AC10 (AC-29 rule 2): view.refetch reloads, and an older reload in flight applies nothing
test("view.refetch reloads, and the older reload in flight applies nothing", async () => {
  const held = deferred();
  const fetchMock = stub({
    [TASK]: answers(task(), task(), () => held.promise, task({ title: "Refetched", change_revision: 4 })),
  });
  const { server, sub } = await liveTask(fetchMock);
  changed(server.last, sub);
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  server.last.frame({ type: "view.refetch", sub });
  await screen.findByRole("heading", { level: 2, name: "Refetched (T-30)" });
  held.resolve(json(task({ title: "Older answer" })));
  await wait(50);
  expect(screen.queryByText(/Older answer/)).toBeNull();
});

// AC11 (AT-65.2, RT-07): a close drops the window of the old connection. After the reconnect and
// `subscribed`, one background reload shows the saved state
test("a reconnect drops the window of the old connection and reloads once after subscribed", async () => {
  const saved = task({ title: "Saved state", status: "done", change_revision: 6, updated_by: BEA });
  const fetchMock = stub({ [TASK]: answers(task(), task(), saved) });
  const { server, sub } = await liveTask(fetchMock);
  const { form, title } = await openEditor("My draft");
  changed(server.last, sub);
  server.last.serverClose(1012);
  await wait(1100); // the window passed, and the first retry starts after 1 second
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
  expect(server.sockets).toHaveLength(2);
  server.accept();
  await screen.findByRole("heading", { level: 2, name: "Saved state (T-30)" });
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
  expect(headersOf(callsTo(fetchMock, TASK)[2])[MARKER]).toBeUndefined();
  expect(notice(form)).toBe("Changed by Bea Builder.");
  expect(title.value).toBe("My draft");
});

// AC11 (AT-65.7, AT-65.8): a long outage with refused attempts and many changes ends with one load
// of the saved state. No change comes from a replay
test("a long outage with many changes ends with one load of the saved state", async () => {
  const people = Array.from({ length: 30 }, (_, n) => ({ id: `0190d000-0000-7000-8000-0000000001${String(n).padStart(2, "0")}`, name: `Person ${n}` }));
  const saved = task({ title: "After the outage", assignees: people, change_revision: 40, updated_by: BEA });
  const fetchMock = stub({ [TASK]: answers(task(), task(), saved) });
  const { server, signals } = await liveTask(fetchMock);
  server.last.serverClose(1012);
  for (let attempt = 0; attempt < 3; attempt++) {
    await waitFor(() => expect(server.sockets).toHaveLength(attempt + 2), { timeout: 5000 });
    server.last.serverClose(1006); // the restarting server refuses the handshake
  }
  await waitFor(() => expect(signals.onCheckSession).toHaveBeenCalledTimes(3));
  await waitFor(() => expect(server.sockets).toHaveLength(5), { timeout: 10000 });
  server.accept();
  await screen.findByRole("heading", { level: 2, name: "After the outage (T-30)" });
  expect(within(screen.getByRole("region", { name: "Assignees" })).getByText("Person 29")).toBeTruthy();
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
}, 20000);

// AC11 (AT-65.9): the board and the task page share one client. After a reconnect, both views
// reload and match the saved state
test("the board and the task page both reload after a reconnect", async () => {
  const fetchMock = stub({
    [TASK]: answers(task(), task(), task({ title: "Saved task", change_revision: 4 })),
    [BOARD]: answers(board([card(1, "todo")]), board([card(1, "todo")]), board([card(1, "done")])),
  });
  const { server } = renderLive(true);
  await screen.findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  server.last.serverClose(1012);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  server.accept();
  await screen.findByRole("heading", { level: 2, name: "Saved task (T-30)" });
  await waitFor(() => expect(screen.getByRole("heading", { name: "Done (1)" })).toBeTruthy());
  expect(callsTo(fetchMock, BOARD)).toHaveLength(3);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
});

// AC12 (AT-31, KX-09): a purge and a live reload move no focus. A focused control that stays on
// the page keeps the focus
test("a live reload and a purge move no focus", async () => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), task({ title: "Moved on", change_revision: 4 }), NOT_FOUND) });
  const { server, sub } = await liveTask(fetchMock);
  const back = screen.getByRole("link", { name: "Back to board" });
  back.focus();
  changed(server.last, sub);
  await screen.findByRole("heading", { level: 2, name: "Moved on (T-30)" });
  expect(document.activeElement).toBe(back);
  server.last.frame({ type: "subscription.closed", sub, reason: "access" });
  await screen.findByText("This task was not found.");
  expect(document.activeElement).toBe(back);
});

// AC6: without a live client the page opens no subscription and works as before
test("a page without a live client subscribes to nothing", async () => {
  const fetchMock = stub();
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  await wait(400);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
});
