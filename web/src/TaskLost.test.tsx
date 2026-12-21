// Packet 030 round 2 (AC10, RT-03 exception, AC-29 rules 3, 4 and 6): every answer that says
// the task is not found purges the page at once, through the same purge as subscription.closed.
// A `not_found` error of the task subscription purges too. Other error codes keep the draft.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { DiscussionPurgeContext } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { ActivityEntry, LinkDestination, Page, TaskDetail as Task } from "./taskApi";
import { EDITOR_CLOSED, TaskDetail } from "./TaskDetail";
import {
  CONTRIBUTOR,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  callsTo,
  confirmedDiscussion,
  deferred,
  json,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000032";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const MORE = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50&cursor=next`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;
const ADD = `POST /api/v1/tasks/${TASK_ID}/assignees`;
const LINK = `POST /api/v1/tasks/${TASK_ID}/project-link`;
const TEAMS = "GET /api/v1/teams?limit=200";
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;
const TOPIC = `task:${TASK_ID}`;
const ORG_ID = "0190a000-0000-7000-8000-000000000002";
const NOT_FOUND = () => json({ type: "not_found", title: "Not found.", status: 404 }, 404);
const FOUND_TEXT = "This task was not found.";
// Every text of the task and of the draft. None may show after the purge
const SECRETS = ["Secret plan", "Secret notes", "Ada Lovelace", "Website relaunch", "Secret draft", "Created the task"];

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-32",
    title: "Secret plan",
    description: "Secret notes",
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    team: PLATFORM,
    assignees: [ADA],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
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

function activity(next: string | null = null): Page<ActivityEntry> {
  return { items: [CREATED], total: 2, next_cursor: next };
}

const DESTINATION: LinkDestination = {
  project: { id: ORG_ID, display_id: "P-2", name: "Intranet refresh" },
  visibility: "organisation",
  owner: ADA,
  people: [],
  teams: [],
  preview_token: "token-organisation",
};

// Packet 077: the options with the preview fields.
const LINK_OPTIONS = {
  team: PLATFORM,
  detach: false,
  destinations: [DESTINATION],
  total: 1,
  detach_preview_token: null,
  detail_revision: 1,
  description: null,
  comments: [],
  comment_total: 0,
  comments_next_cursor: null,
};

// Answers in order. The last answer repeats. A function answer runs at its turn.
function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return (init) => {
    const body = bodies[Math.min(index++, bodies.length - 1)];
    return typeof body === "function" ? (body as Handler)(init) : json(body);
  };
}

function stub(extra: Record<string, Handler> = {}) {
  return stubApi({
    [TASK]: answers(task()),
    [ACTIVITY]: answers(activity()),
    [TEAMS]: answers({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
    [CANDIDATES]: answers({ items: [ADA, BEA], total: 2, next_cursor: null }),
    [OPTIONS]: answers(LINK_OPTIONS),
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

function renderLive() {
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
    <LiveContext.Provider value={client}>
      <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  return server;
}

// The page shows its first answer, the connection opens and the server confirms the
// subscription. The page then loads again. Without `live`, the page has no client
async function openPage(fetchMock: ReturnType<typeof stubApi>, live = true) {
  const server = live ? renderLive() : null;
  if (!live) {
    render(
      <DiscussionPurgeContext.Provider value={confirmedDiscussion(TASK_ID)}>
        <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </DiscussionPurgeContext.Provider>,
    );
  }
  await screen.findByRole("heading", { level: 2, name: "Secret plan (T-32)" });
  if (server !== null) {
    server.accept();
    await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
    await waitFor(() => expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(2));
  }
  return server;
}

async function openEditor() {
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Secret draft" } });
  return form;
}

function frame(server: FakeServer) {
  server.last.frame({ type: "task.changed", sub: server.last.subOf(TOPIC), task_id: TASK_ID, change: "detail" });
}

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));

// Nothing of the task and nothing of the draft is on the page
function expectPurged() {
  const text = document.body.textContent ?? "";
  for (const secret of SECRETS) {
    expect(text, secret).not.toContain(secret);
  }
  expect(screen.queryByDisplayValue("Secret draft")).toBeNull();
  expect(screen.queryByRole("form", { name: "Edit task" })).toBeNull();
}

// Finding 1 (a): the task read answers 404 while the activity read is still pending. The task and
// the editor go at once, before the activity answers. The later activity answer changes nothing
test("a task 404 purges at once while the activity read is pending", async () => {
  const held = deferred();
  const fetchMock = stub({
    [TASK]: answers(task(), task(), NOT_FOUND),
    [ACTIVITY]: answers(activity(), activity(), () => held.promise),
  });
  const server = await openPage(fetchMock);
  await openEditor();
  frame(server!);
  await screen.findByText(FOUND_TEXT);
  expectPurged();
  expect(screen.getByText(EDITOR_CLOSED)).toBeTruthy();
  held.resolve(json(activity()));
  await wait(50);
  expectPurged();
});

// Finding 1 (b): an activity 404 with a task 200 means the same loss. In both answer orders, the
// task, the activity and the editor go
test.each(["task first", "activity first"])("an activity 404 with a task 200 purges (%s)", async (order) => {
  const taskRead = deferred();
  const activityRead = deferred();
  const fetchMock = stub({
    [TASK]: answers(task(), task(), () => taskRead.promise),
    [ACTIVITY]: answers(activity(), activity(), () => activityRead.promise),
  });
  const server = await openPage(fetchMock);
  await openEditor();
  frame(server!);
  await waitFor(() => expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(3));
  if (order === "task first") {
    taskRead.resolve(json(task({ title: "Secret plan", change_revision: 2 })));
    await wait(20);
    activityRead.resolve(NOT_FOUND());
  } else {
    activityRead.resolve(NOT_FOUND());
    await screen.findByText(FOUND_TEXT);
    expectPurged();
    taskRead.resolve(json(task({ change_revision: 2 })));
  }
  await screen.findByText(FOUND_TEXT);
  await wait(50);
  expectPurged();
  expect(screen.getByText(EDITOR_CLOSED)).toBeTruthy();
});

// Finding 1 (c): a save starts, a live reload answers 404, then the save answers 200 with a task.
// Nothing of the task shows again, and the save answer starts no reload
test("a save that answers 200 after a 404 reload shows nothing and reloads nothing", async () => {
  const held = deferred();
  const fetchMock = stub({ [TASK]: answers(task(), task(), NOT_FOUND), [PATCH]: () => held.promise });
  const server = await openPage(fetchMock);
  const form = await openEditor();
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await waitFor(() => expect(callsTo(fetchMock, PATCH)).toHaveLength(1));
  frame(server!);
  await screen.findByText(FOUND_TEXT);
  held.resolve(json(task({ title: "Saved secret", detail_revision: 2, change_revision: 2 })));
  await wait(400);
  expectPurged();
  expect(document.body.textContent).not.toContain("Saved secret");
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
});

// Finding 1, generalising check: every other answer of this task that says not-found reaches the
// same purge at once, with no extra read. The page needs no live client for these
test.each([
  ["Load more activity", MORE],
  ["the assignee candidates", CANDIDATES],
  ["the project-link options", OPTIONS],
  ["Save of the editor", PATCH],
  ["Add assignee", ADD],
])("a 404 of %s purges the page at once", async (name, route) => {
  const fetchMock = stub({
    [ACTIVITY]: answers(activity("next")),
    [route]: NOT_FOUND,
  });
  if (route === CANDIDATES || route === OPTIONS) {
    render(
      <DiscussionPurgeContext.Provider value={confirmedDiscussion(TASK_ID)}>
        <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </DiscussionPurgeContext.Provider>,
    );
  } else {
    await openPage(fetchMock, false);
    if (route === PATCH) {
      const form = await openEditor();
      fireEvent.click(within(form).getByRole("button", { name: "Save" }));
    } else if (route === ADD) {
      await openEditor();
      fireEvent.change(await screen.findByLabelText("Add assignee"), { target: { value: BEA.id } });
      fireEvent.click(screen.getByRole("button", { name: "Add" }));
    } else {
      await openEditor();
      fireEvent.click(await screen.findByRole("button", { name: /more/i }));
    }
  }
  await screen.findByText(FOUND_TEXT);
  expectPurged();
  await wait(50);
  expect(callsTo(fetchMock, TASK), name).toHaveLength(1);
});

// Finding 1, generalising check: a 404 of the project-link write is also the denial answer of the
// move (DEC-37.8). It does not purge. The reload decides, and a readable task keeps the draft
test("a 404 of the project-link write keeps the draft, and the reload decides", async () => {
  const fetchMock = stub({ [LINK]: NOT_FOUND });
  await openPage(fetchMock, false);
  await openEditor();
  fireEvent.click(await screen.findByRole("button", { name: "Change project" }));
  const link = screen.getByRole("form", { name: "Change project" });
  fireEvent.change(within(link).getByLabelText("Move to"), { target: { value: ORG_ID } });
  fireEvent.click(within(link).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  await wait(50);
  expect(screen.getByDisplayValue("Secret draft")).toBeTruthy();
  expect(screen.queryByText(FOUND_TEXT)).toBeNull();
});

// Finding 2 (a): access ends during an outage. After the reconnect, the subscribe answer is
// `error {code: not_found}`. The page purges at once, also when the REST reload then fails
test.each([
  ["a 500", () => json({ type: "error" }, 500)],
  ["a network error", () => Promise.reject(new TypeError("network"))],
])("a not_found error at subscribe purges at once, also when the reload gets %s", async (_name, failure) => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), failure) });
  const server = await openPage(fetchMock);
  await openEditor();
  server!.last.serverClose(1012);
  await waitFor(() => expect(server!.sockets).toHaveLength(2), { timeout: 3000 });
  server!.last.open();
  server!.last.frame({ type: "error", sub: server!.last.subOf(TOPIC), code: "not_found" });
  expectPurged();
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  await wait(50);
  expectPurged();
});

// Finding 2 (b): a `limit` error keeps the draft and the task
test("a limit error at subscribe keeps the task and the draft", async () => {
  const fetchMock = stub({ [TASK]: answers(task(), () => json({ type: "error" }, 500)) });
  const server = renderLive();
  await screen.findByRole("heading", { level: 2, name: "Secret plan (T-32)" });
  await openEditor();
  server.last.open();
  server.last.frame({ type: "error", sub: server.last.subOf(TOPIC), code: "limit" });
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(2));
  await wait(50);
  expect(screen.getByDisplayValue("Secret draft")).toBeTruthy();
  expect(screen.getByRole("heading", { level: 2, name: "Secret plan (T-32)" })).toBeTruthy();
});

// ---- Round 3 (Codex review of 80732a0) ----

// The texts of the status lines and the alerts of the page
function regionTexts(role: "status" | "alert"): string[] {
  return screen
    .queryAllByRole(role)
    .map((element) => element.textContent ?? "")
    .filter((text) => text !== "");
}

// Finding 1 (a) and (b): with the editor closed, a notice or an alert of an earlier write stays
// on the page. A not-found purge clears both and shows only the non-disclosing texts
test.each([
  ["a notice of a successful add", () => json(task({ assignees: [ADA, BEA], change_revision: 2 })), "Bea Builder added."],
  ["an alert of a failed add", () => json({ type: "forbidden", status: 403 }, 403), "You cannot change the assignees of this task."],
])("a not-found purge clears %s", async (_name, addAnswer, earlier) => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), task(), NOT_FOUND), [ADD]: addAnswer });
  const server = await openPage(fetchMock);
  fireEvent.change(await screen.findByLabelText("Add assignee"), { target: { value: BEA.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  await screen.findByText(earlier);
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3)); // the reload after the add
  frame(server!);
  await screen.findByText(FOUND_TEXT);
  expect(regionTexts("status")).toEqual(["This task is no longer available."]);
  expect(regionTexts("alert")).toEqual([FOUND_TEXT]);
  expect(document.body.textContent).not.toContain("Bea Builder");
  expectPurged();
});

// Finding 1 (c): the subscription.closed purge gives the same texts as a not-found purge
test("subscription.closed clears an earlier notice in the same way", async () => {
  const fetchMock = stub({
    [TASK]: answers(task(), task(), task(), NOT_FOUND),
    [ADD]: () => json(task({ assignees: [ADA, BEA], change_revision: 2 })),
  });
  const server = await openPage(fetchMock);
  fireEvent.change(await screen.findByLabelText("Add assignee"), { target: { value: BEA.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add" }));
  await screen.findByText("Bea Builder added.");
  await waitFor(() => expect(callsTo(fetchMock, TASK)).toHaveLength(3));
  server!.last.frame({ type: "subscription.closed", sub: server!.last.subOf(TOPIC), reason: "access" });
  await screen.findByText(FOUND_TEXT);
  expect(regionTexts("status")).toEqual(["This task is no longer available."]);
  expect(regionTexts("alert")).toEqual([FOUND_TEXT]);
});

// Finding 2: a frame opens the 300 ms window. A reload of a focus answers 404 before the window
// ends. The purge drops the window, so no further task or activity read goes out
test("a not-found purge drops the waiting window of a frame", async () => {
  const fetchMock = stub({ [TASK]: answers(task(), task(), NOT_FOUND) });
  const server = await openPage(fetchMock);
  frame(server!);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText(FOUND_TEXT);
  await wait(450);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
  expect(callsTo(fetchMock, ACTIVITY)).toHaveLength(3);
});
