// Packet 077 AC11 and AC12: the comment list of the project-link preview (AT-105) and the
// hidden-comment purge of the discussion (spec 065 sections b and f, AC-29 rules 3 to 5, AT-87).
// A real LiveClient on a fake socket, and a fake BroadcastChannel for the other tab.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { DISCUSSION_VIEW, PURGE_CHANNEL, discussionGeneration, isDiscussionPurge } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { SESSION_CHANNEL, openSessionSignal } from "./sessionSignal";
import type { ProjectLinkOptions, TaskComment, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { PREVIEW_CHANGED_MESSAGE } from "./TaskProjectLink";
import { CONTRIBUTOR, type Handler, PLATFORM, PROJECT_ID, callsTo, deferred, json, stubApi } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000077";
const OTHER_TASK = "0190c000-0000-7000-8000-000000000078";
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;
const LINK = `POST /api/v1/tasks/${TASK_ID}/project-link`;
const TOPIC = `task:${TASK_ID}`;
const ORG_ID = "0190a000-0000-7000-8000-000000000002";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const SECRET = "Words that the administrator hid";

function task(): Task {
  return {
    id: TASK_ID,
    display_id: "T-77",
    title: "Discussed task",
    description: "Task notes",
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Private budget" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: ADA,
  };
}

function comment(extra: Partial<TaskComment> = {}): TaskComment {
  return {
    id: "0190e000-0000-7000-8000-000000000001",
    task_id: TASK_ID,
    author: ADA,
    created_at: "2026-12-21T09:30:00.000000Z",
    edited_at: null,
    hidden: false,
    body: SECRET,
    revision: 1,
    moderation: null,
    ...extra,
  };
}

function options(comments: TaskComment[], extra: Partial<ProjectLinkOptions> = {}): ProjectLinkOptions {
  return {
    team: PLATFORM,
    detach: false,
    destinations: [
      {
        project: { id: ORG_ID, display_id: "P-2", name: "Intranet refresh" },
        visibility: "organisation",
        owner: ADA,
        people: [],
        teams: [],
        preview_token: "token-a",
      },
    ],
    total: 1,
    detach_preview_token: null,
    detail_revision: 1,
    description: "Preview notes",
    comments,
    comment_total: comments.length,
    ...extra,
  };
}

const HIDDEN = comment({ hidden: true, body: null });

// A fake BroadcastChannel: `deliver` is a message from another tab, `posted` what this tab sent.
class FakeChannel {
  static channels: FakeChannel[] = [];
  readonly posted: unknown[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  onmessageerror: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(data: unknown): void {
    this.posted.push(data);
  }
  close(): void {
    this.closed = true;
  }
  deliver(data: unknown): void {
    act(() => {
      this.onmessage?.(new MessageEvent("message", { data }));
    });
  }
}

function purgeChannel(): FakeChannel {
  const open = FakeChannel.channels.filter((each) => !each.closed && each.name === PURGE_CHANNEL);
  expect(open).toHaveLength(1);
  return open[0];
}

let clients: LiveClient[] = [];

beforeEach(() => {
  FakeChannel.channels = [];
  vi.stubGlobal("BroadcastChannel", FakeChannel);
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function stub(extra: Record<string, Handler> = {}) {
  return stubApi({
    [TASK]: () => json(task()),
    [ACTIVITY]: () => json({ items: [], total: 0, next_cursor: null }),
    [CANDIDATES]: () => json({ items: [], total: 0, next_cursor: null }),
    [OPTIONS]: () => json(options([comment()])),
    ...extra,
  });
}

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

async function openPreview(): Promise<HTMLElement> {
  fireEvent.click(await screen.findByRole("button", { name: "Change project" }));
  const form = screen.getByRole("form", { name: "Change project" });
  fireEvent.change(within(form).getByLabelText("Move to"), { target: { value: ORG_ID } });
  return form;
}

// AC11 (AT-105): the preview lists the comments of the options snapshot, with the author, the time
// and the "edited" marker. A hidden comment is a placeholder, also when the answer holds a body.
// The description is the one of the preview. More comments than shown are named
test("AT-105: the preview lists the comments without a hidden body", async () => {
  stub({
    [OPTIONS]: () =>
      json(
        options(
          [
            comment({ id: "c1", body: "Plain words", edited_at: "2026-12-21T10:00:00Z" }),
            comment({ id: "c2", hidden: true, body: SECRET }),
          ],
          { comment_total: 3 },
        ),
      ),
  });
  renderLive();
  const form = await openPreview();
  const list = within(form).getByRole("list", { name: "Comments that become visible" });
  const items = within(list).getAllByRole("listitem");
  expect(items[0].textContent).toContain("Plain words");
  expect(items[0].textContent).toContain("(edited)");
  expect(items[1].textContent).toContain("Hidden comment.");
  expect(form.textContent).not.toContain(SECRET);
  expect(within(form).getByText("Preview notes")).toBeTruthy();
  expect(within(form).getByText("The list shows the first 2 of 3 comments.")).toBeTruthy();
});

// AC11: a task with no comments says so
test("the preview says when there are no comments", async () => {
  stub({ [OPTIONS]: () => json(options([])) });
  renderLive();
  const form = await openPreview();
  expect(within(form).getByText("No comments.")).toBeTruthy();
});

// AC11 (spec 065 section b): a changed preview gets its own message, and the form comes back with
// the new preview for a fresh confirmation
test("a changed preview asks for a fresh confirmation", async () => {
  const fetchMock = stub({
    [LINK]: () => json({ type: "link_preview_changed", title: "x", status: 409 }, 409),
  });
  renderLive();
  const form = await openPreview();
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await screen.findByText(PREVIEW_CHANGED_MESSAGE)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, OPTIONS).length).toBeGreaterThanOrEqual(2));
  expect(await screen.findByRole("form", { name: "Change project" })).toBeTruthy();
});

// AC12 (spec 065 "New test (I3-06)", AT-87): reader B has the task page and a cached preview open
// in two tabs. An administrator hides a comment. This tab gets `task.changed {comments}`: the
// preview goes at once, the other tab gets the purge message, and the reload shows the
// placeholder. A slow options answer from before the purge arrives late and changes nothing
test("AT-87: a comments frame purges the preview in this tab and the other, also against a late answer", async () => {
  const slow = deferred();
  let calls = 0;
  stub({
    [OPTIONS]: () => {
      calls += 1;
      if (calls === 1) return json(options([comment()]));
      if (calls === 2) return slow.promise;
      return json(options([HIDDEN]));
    },
  });
  const server = renderLive();
  const form = await openPreview();
  expect(form.textContent).toContain(SECRET);
  const socket = server.accept(); // `subscribed` reloads the task, and the options ask again
  await waitFor(() => expect(calls).toBe(2));
  const sub = socket.subOf(TOPIC);
  const before = discussionGeneration(TASK_ID);
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" });
  expect(discussionGeneration(TASK_ID)).toBe(before + 1);
  expect(document.body.textContent).not.toContain(SECRET);
  expect(purgeChannel().posted).toEqual([{ view: DISCUSSION_VIEW, task_id: TASK_ID }]);
  await waitFor(() => expect(calls).toBe(3));
  await act(async () => slow.resolve(json(options([comment()]))));
  const again = await screen.findByRole("form", { name: "Change project" });
  await waitFor(() => expect(within(again).getByText("Hidden comment.")).toBeTruthy());
  expect(document.body.textContent).not.toContain(SECRET);
});

// AC12: the purge message of another tab purges this tab's preview of the same task. A message
// for another task, a malformed message and a session message change nothing here
test("the purge message of another tab purges only that task", async () => {
  let calls = 0;
  stub({
    [OPTIONS]: () => {
      calls += 1;
      return json(options(calls === 1 ? [comment()] : [HIDDEN]));
    },
  });
  renderLive();
  const form = await openPreview();
  expect(form.textContent).toContain(SECRET);
  const channel = purgeChannel();
  channel.deliver({ view: DISCUSSION_VIEW, task_id: OTHER_TASK });
  channel.deliver({ view: "board", task_id: TASK_ID });
  channel.deliver("session-end");
  expect(screen.getByRole("form", { name: "Change project" }).textContent).toContain(SECRET);
  expect(calls).toBe(1);
  channel.deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID });
  expect(document.body.textContent).not.toContain(SECRET);
  const again = await screen.findByRole("form", { name: "Change project" });
  expect(within(again).getByText("Hidden comment.")).toBeTruthy();
  expect(channel.posted).toEqual([]); // a received purge is not sent on again
});

// AC12 (spec 065 section f, round 7): a purge never goes over the session channel, so a sibling
// tab that the purge does not affect stays signed in, also when /me fails
test("a purge leaves the session channel and /me alone", async () => {
  const fetchMock = stub({ "GET /api/v1/me": () => json({}, 500) });
  const server = renderLive();
  await openPreview();
  const sessionSignals = vi.fn();
  const session = openSessionSignal(sessionSignals);
  const socket = server.accept();
  socket.frame({ type: "task.changed", sub: socket.subOf(TOPIC), task_id: TASK_ID, change: "comments" });
  purgeChannel().deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID });
  session.close();
  const sessionPosts = FakeChannel.channels.filter((each) => each.name === SESSION_CHANNEL);
  expect(sessionPosts.flatMap((each) => each.posted)).toEqual([]);
  expect(sessionSignals).not.toHaveBeenCalled();
  expect(callsTo(fetchMock, "GET /api/v1/me")).toHaveLength(0);
  expect(screen.getByRole("heading", { level: 2, name: "Discussed task (T-77)" })).toBeTruthy();
});

// AC12 (spec 065 section b, round 6): a `view.refetch` and the first `subscribed` after a reconnect
// purge too, because the frames of a fold or a gap are lost. Another change type does not
test("a view.refetch and a reconnect purge, a detail change does not", async () => {
  stub();
  const server = renderLive();
  await openPreview();
  const socket = server.accept();
  const sub = socket.subOf(TOPIC);
  const start = discussionGeneration(TASK_ID);
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "detail" });
  expect(discussionGeneration(TASK_ID)).toBe(start);
  socket.frame({ type: "view.refetch", sub });
  expect(discussionGeneration(TASK_ID)).toBe(start + 1);
  socket.serverClose(1011);
  await waitFor(() => expect(server.sockets).toHaveLength(2), { timeout: 3000 });
  server.accept();
  expect(discussionGeneration(TASK_ID)).toBe(start + 2);
});

// AC12 adversarial: only a well-formed purge message counts
test("the purge message shape", () => {
  expect(isDiscussionPurge({ view: DISCUSSION_VIEW, task_id: TASK_ID })).toBe(true);
  for (const data of [
    null,
    "task-discussion",
    { view: DISCUSSION_VIEW },
    { view: DISCUSSION_VIEW, task_id: "" },
    { view: DISCUSSION_VIEW, task_id: 7 },
    { view: DISCUSSION_VIEW, task_id: "x".repeat(65) },
    { view: "session-end", task_id: TASK_ID },
  ]) {
    expect(isDiscussionPurge(data)).toBe(false);
  }
});
