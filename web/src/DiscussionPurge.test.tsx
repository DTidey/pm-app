// Packet 077 AC11 and AC12: the comment list of the project-link preview (AT-105) and the
// hidden-comment purge of the discussion (spec 065 sections b and f, AC-29 rules 3 to 5, AT-87).
// Each tab has a real LiveClient on a fake socket and its own DiscussionPurges. A fake
// BroadcastChannel bus joins the tabs, as the browser does.
import { act, cleanup, fireEvent, render, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { DISCUSSION_VIEW, DiscussionPurgeContext, DiscussionPurges, PURGE_CHANNEL, isDiscussionPurge } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import { SESSION_CHANNEL, openSessionSignal } from "./sessionSignal";
import type { PreviewCommentPage, ProjectLinkOptions, TaskComment, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { PREVIEW_CHANGED_MESSAGE } from "./TaskProjectLink";
import {
  CONTRIBUTOR,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000077";
const OTHER_TASK = "0190c000-0000-7000-8000-000000000078";
const ORG_ID = "0190a000-0000-7000-8000-000000000002";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const SECRET = "Words that the administrator hid";
const NEXT = "cursor-2";

const paths = (taskId: string) => ({
  task: `GET /api/v1/tasks/${taskId}`,
  activity: `GET /api/v1/tasks/${taskId}/activity?limit=50`,
  candidates: `GET /api/v1/tasks/${taskId}/assignee-candidates?limit=200`,
  options: `GET /api/v1/tasks/${taskId}/project-link-options`,
  page: `GET /api/v1/tasks/${taskId}/project-link-comments?limit=200&cursor=${NEXT}`,
  link: `POST /api/v1/tasks/${taskId}/project-link`,
});
const P = paths(TASK_ID);
const TOPIC = `task:${TASK_ID}`;

function task(id = TASK_ID, extra: Partial<Task> = {}): Task {
  return {
    id,
    display_id: id === TASK_ID ? "T-77" : "T-78",
    title: id === TASK_ID ? "Discussed task" : "Quiet task",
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
    ...extra,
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

const HIDDEN = comment({ hidden: true, body: null });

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
    comments_next_cursor: null,
    ...extra,
  };
}

function page(items: TaskComment[], total: number): PreviewCommentPage {
  return { items, total, next_cursor: null };
}

// A fake BroadcastChannel bus: a post reaches every other open channel of the same name.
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
    for (const other of FakeChannel.channels) {
      if (other !== this && !other.closed && other.name === this.name) {
        other.onmessage?.(new MessageEvent("message", { data }));
      }
    }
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

function purgeChannels(): FakeChannel[] {
  return FakeChannel.channels.filter((each) => !each.closed && each.name === PURGE_CHANNEL);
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

function routes(taskId: string, optionsHandler: Handler): Record<string, Handler> {
  const own = paths(taskId);
  return {
    [own.task]: () => json(task(taskId)),
    [own.activity]: () => json({ items: [], total: 0, next_cursor: null }),
    [own.candidates]: () => json({ items: [], total: 0, next_cursor: null }),
    [own.options]: optionsHandler,
  };
}

// One tab: its own live client, its own purges and its own page.
function renderTab(taskId = TASK_ID) {
  const server = new FakeServer();
  const purges = new DiscussionPurges();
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
  const onSignedOut = vi.fn();
  const page = (id: string) => (
    <DiscussionPurgeContext.Provider value={purges}>
      <LiveContext.Provider value={client}>
        <TaskDetail taskId={id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />
      </LiveContext.Provider>
    </DiscussionPurgeContext.Provider>
  );
  const view = render(page(taskId));
  // Round 4: the same tab and connection show another task
  const show = (id: string) => view.rerender(page(id));
  return { server, purges, view, onSignedOut, taskId, client, show };
}

type Tab = ReturnType<typeof renderTab>;

async function openPreview(tab: Tab): Promise<HTMLElement> {
  const scope = within(tab.view.container);
  fireEvent.click(await scope.findByRole("button", { name: "Change project" }));
  const form = scope.getByRole("form", { name: "Change project" });
  // By role: three mounted tabs share the element IDs, so a label lookup can find another tab
  fireEvent.change(within(form).getByRole("combobox"), { target: { value: ORG_ID } });
  return form;
}

function text(tab: Tab): string {
  return tab.view.container.textContent ?? "";
}

// Open the socket of a tab and confirm its subscription.
function connect(tab: Tab): { socket: FakeSocket; sub: string } {
  const socket = tab.server.accept();
  return { socket, sub: socket.subOf(`task:${tab.taskId}`) };
}

// Round 4: a tab with a confirmed task subscription. Only such a tab shows discussion data.
function renderConnected(taskId = TASK_ID) {
  const tab = renderTab(taskId);
  return { ...tab, ...connect(tab) };
}

// AC11 (AT-105): the preview lists the comments of the options snapshot, with the author, the time
// and the "edited" marker. A hidden comment is a placeholder, also when the answer holds a body.
// The description is the one of the preview
test("AT-105: the preview lists the comments without a hidden body", async () => {
  const shown = [comment({ id: "c1", body: "Plain words", edited_at: "2026-12-21T10:00:00Z" })];
  stubApi(routes(TASK_ID, () => json(options([...shown, comment({ id: "c2", hidden: true, body: SECRET })]))));
  const tab = renderConnected();
  const form = await openPreview(tab);
  const list = within(form).getByRole("list", { name: "Comments that become visible" });
  const items = within(list).getAllByRole("listitem");
  expect(items[0].textContent).toContain("Plain words");
  expect(items[0].textContent).toContain("(edited)");
  expect(items[1].textContent).toContain("Hidden comment.");
  expect(form.textContent).not.toContain(SECRET);
  expect(within(form).getByText("Preview notes")).toBeTruthy();
});

// AC11: a task with no comments says so
test("the preview says when there are no comments", async () => {
  stubApi(routes(TASK_ID, () => json(options([]))));
  const form = await openPreview(renderConnected());
  expect(within(form).getByText("No comments.")).toBeTruthy();
});

// Round 2, finding 3 (AT-105): with more comments than one page, Move task stays off while the
// later pages load. Then every comment shows, and the move sends the token
test("AT-105: Move task waits until every preview comment is loaded", async () => {
  const first = Array.from({ length: 200 }, (_, n) => comment({ id: `c${n}`, body: `Comment ${n}` }));
  const later = deferred();
  const fetchMock = stubApi({
    ...routes(TASK_ID, () => json(options(first, { comment_total: 201, comments_next_cursor: NEXT }))),
    [P.page]: () => later.promise,
    [P.link]: () => json(task(TASK_ID, { project: { id: ORG_ID, display_id: "P-2", name: "Intranet refresh" } })),
  });
  const tab = renderConnected();
  const form = await openPreview(tab);
  const move = within(form).getByRole("button", { name: "Move task" });
  expect(move).toHaveProperty("disabled", true);
  expect(within(form).getByText("Loading the comments of the preview.")).toBeTruthy();
  expect(within(form).getByText("200 of 201 comments are loaded.")).toBeTruthy();
  fireEvent.click(move);
  expect(callsTo(fetchMock, P.link)).toHaveLength(0);
  await act(async () => later.resolve(json(page([comment({ id: "c200", body: "Comment 200" })], 201))));
  await waitFor(() => expect(move).toHaveProperty("disabled", false));
  expect(within(form).getByText("Comment 200")).toBeTruthy();
  expect(within(form).queryByText("Loading the comments of the preview.")).toBeNull();
  fireEvent.click(move);
  await waitFor(() => expect(callsTo(fetchMock, P.link)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, P.link)[0])).toEqual({ project_id: ORG_ID, preview_token: "token-a" });
});

// Round 2, finding 3: a comment between the pages gives 409 on the next page. The preview loads
// again from the options and shows the new comment
test("a changed discussion between pages restarts the preview", async () => {
  let optionsCalls = 0;
  const fetchMock = stubApi({
    ...routes(TASK_ID, () => {
      optionsCalls += 1;
      return optionsCalls === 1
        ? json(options([comment({ id: "c0", body: "First" })], { comment_total: 2, comments_next_cursor: NEXT }))
        : json(options([comment({ id: "c0", body: "First" }), comment({ id: "c9", body: "Late comment" })]));
    }),
    [P.page]: () => json({ type: "link_preview_changed", title: "x", status: 409 }, 409),
  });
  const tab = renderConnected();
  await waitFor(() => expect(callsTo(fetchMock, P.page)).toHaveLength(1));
  const form = await openPreview(tab);
  expect(await within(form).findByText("Late comment")).toBeTruthy();
  expect(optionsCalls).toBe(2);
  expect(within(form).getByRole("button", { name: "Move task" })).toHaveProperty("disabled", false);
});

// Round 2, finding 6 (AC-11): `If-Match` is the revision of the options snapshot, which the token
// binds, also when the loaded task is older
test("the move sends the revision of the preview", async () => {
  const fetchMock = stubApi({
    ...routes(TASK_ID, () => json(options([], { detail_revision: 2, description: "Newer notes" }))),
    [P.link]: () => json(task(TASK_ID, { detail_revision: 3 })),
  });
  const form = await openPreview(renderConnected());
  expect(within(form).getByText("Newer notes")).toBeTruthy();
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  await waitFor(() => expect(callsTo(fetchMock, P.link)).toHaveLength(1));
  expect(headersOf(callsTo(fetchMock, P.link)[0])["If-Match"]).toBe('"2"');
});

// AC11: a changed preview gets its own message, and the form comes back for a fresh confirmation
test("a changed preview asks for a fresh confirmation", async () => {
  const fetchMock = stubApi({
    ...routes(TASK_ID, () => json(options([comment()]))),
    [P.link]: () => json({ type: "link_preview_changed", title: "x", status: 409 }, 409),
  });
  const tab = renderConnected();
  const form = await openPreview(tab);
  fireEvent.click(within(form).getByRole("button", { name: "Move task" }));
  expect(await within(tab.view.container).findByText(PREVIEW_CHANGED_MESSAGE)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, P.options).length).toBeGreaterThanOrEqual(2));
});

test("AT-87: a task page loads no preview before its subscribed", async () => {
  const fetchMock = stubApi(routes(TASK_ID, () => json(options([comment()]))));
  const tab = renderTab();
  await within(tab.view.container).findByRole("heading", { level: 2, name: "Discussed task (T-77)" });
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(callsTo(fetchMock, P.options)).toHaveLength(0);
  expect(within(tab.view.container).queryByRole("button", { name: "Change project" })).toBeNull();
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(false);
  connect(tab);
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(true);
  const form = await openPreview(tab);
  // Packet 119: `subscribed` reloads the task, and the choices load again for the new task load.
  // The form can open between the two options answers, so the test waits for the preview.
  expect(await within(form).findByText(SECRET)).toBeTruthy();
  expect(form.textContent).toContain(SECRET);
});

// Round 2, finding 1, and round 3, finding 1, generalising check: every live state change of
// the paths in useLiveTask.ts purges. A detail change does not. A close holds the preview until
// the next `subscribed`, and that `subscribed` posts the purge to the other tabs
test("every live state change purges the discussion", async () => {
  const fetchMock = stubApi(routes(TASK_ID, () => json(options([comment()]))));
  const tab = renderTab();
  await within(tab.view.container).findByRole("heading", { level: 2, name: "Discussed task (T-77)" });
  const g = () => tab.purges.generation(TASK_ID);
  const posted = () => purgeChannels()[0].posted.length;
  const { socket, sub } = connect(tab); // path 3: the first subscribed, posted
  expect([g(), posted()]).toEqual([1, 1]);
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "detail" });
  expect(g()).toBe(1);
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" }); // path 1
  expect([g(), posted()]).toEqual([2, 2]);
  socket.frame({ type: "view.refetch", sub }); // path 2
  expect([g(), posted()]).toEqual([3, 3]);
  socket.frame({ type: "subscription.closed", sub, reason: "access" }); // path 4, this tab
  expect([g(), posted()]).toEqual([4, 3]);
  // The reload after the closure answers ok, so the page renews its subscription (path 3)
  await waitFor(() => expect(socket.sent.filter((m) => m.type === "subscribe")).toHaveLength(2));
  const renewed = socket.subOf(TOPIC);
  socket.frame({ type: "subscribed", sub: renewed });
  expect([g(), posted()]).toEqual([5, 4]);
  socket.frame({ type: "error", sub: renewed, code: "limit" }); // path 4, another error code
  expect([g(), posted()]).toEqual([6, 4]);
  const optionsBefore = callsTo(fetchMock, P.options).length;
  socket.serverClose(1011); // path 5: a close holds the preview
  expect([g(), posted(), !tab.purges.canShowDiscussion(TASK_ID)]).toEqual([7, 4, true]);
  act(() => window.dispatchEvent(new Event("focus"))); // a task reload loads no preview while held
  await waitFor(() => expect(tab.server.sockets).toHaveLength(2), { timeout: 3000 });
  expect(callsTo(fetchMock, P.options)).toHaveLength(optionsBefore);
  tab.server.accept(); // path 3 after a reconnect ends the hold and posts
  expect([g(), posted(), !tab.purges.canShowDiscussion(TASK_ID)]).toEqual([8, 5, false]);
  await waitFor(() => expect(callsTo(fetchMock, P.options).length).toBeGreaterThan(optionsBefore));
  purgeChannels()[0].deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID }); // path 6
  expect([g(), posted()]).toEqual([9, 5]);
});

// Round 3, finding 1: a socket close drops the cached preview at once, before any reconnect, and
// a late options answer from before the close changes nothing
test("a socket close drops the cached preview before any reconnect", async () => {
  const slow = deferred();
  let mode: "normal" | "slow" = "normal";
  stubApi(
    routes(TASK_ID, () => {
      const now = mode;
      mode = "normal";
      return now === "slow" ? slow.promise : json(options([comment()]));
    }),
  );
  const tab = renderTab();
  const { socket, sub } = connect(tab);
  await openPreview(tab);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  mode = "slow";
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(mode).toBe("normal"));
  socket.serverClose(1011);
  expect(text(tab)).not.toContain(SECRET);
  await act(async () => slow.resolve(json(options([comment()]))));
  expect(text(tab)).not.toContain(SECRET);
  expect(within(tab.view.container).queryByRole("form", { name: "Change project" })).toBeNull();
});

// Round 3, finding 1 (AT-87): two tabs of one reader both miss a hide, because both sockets
// close. Tab 1 reconnects, and its `subscribed` purge reaches tab 2. Tab 2 got 4003 and waits for
// focus. It shows no hidden body, it ignores a late options answer, and it loads nothing while it
// is not connected
test("AT-87: a tab that stays disconnected drops the hidden body", async () => {
  const slow = deferred();
  let hidden = false;
  let mode: "normal" | "slow" = "normal";
  const fetchMock = stubApi(
    routes(TASK_ID, () => {
      const now = mode;
      mode = "normal";
      return now === "slow" ? slow.promise : json(options([hidden ? HIDDEN : comment()]));
    }),
  );
  const tab1 = renderTab();
  const tab2 = renderTab();
  const one = connect(tab1);
  const two = connect(tab2);
  await openPreview(tab1);
  await openPreview(tab2);
  await waitFor(() => expect(text(tab2)).toContain(SECRET));
  mode = "slow"; // tab 2 alone asks again, and the answer is late
  two.socket.frame({ type: "task.changed", sub: two.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(mode).toBe("normal"));
  // Both sockets close. The administrator hides the comment in the gap: no frame reaches a tab
  one.socket.serverClose(1011);
  two.socket.serverClose(4003);
  hidden = true;
  expect(text(tab2)).not.toContain(SECRET);
  const held = tab2.purges.generation(TASK_ID);
  const optionsBefore = callsTo(fetchMock, P.options).length;
  await waitFor(() => expect(tab1.server.sockets).toHaveLength(2), { timeout: 3000 });
  tab1.server.accept(); // tab 1 reconnects. Its subscribed purge reaches tab 2
  expect(tab2.purges.generation(TASK_ID)).toBe(held + 1);
  expect(tab2.purges.canShowDiscussion(TASK_ID)).toBe(false);
  await act(async () => slow.resolve(json(options([comment()]))));
  const form1 = await within(tab1.view.container).findByRole("form", { name: "Change project" });
  await waitFor(() => expect(within(form1).getByText("Hidden comment.")).toBeTruthy());
  expect(text(tab1)).not.toContain(SECRET);
  expect(text(tab2)).not.toContain(SECRET);
  expect(tab2.server.sockets).toHaveLength(1); // 4003: no reconnect without focus
  // Tab 2 shows no preview and no control while it is held: it loaded nothing
  expect(callsTo(fetchMock, P.options).length).toBeGreaterThan(optionsBefore);
  expect(within(tab2.view.container).queryByRole("form", { name: "Change project" })).toBeNull();
  expect(within(tab2.view.container).queryByRole("button", { name: "Change project" })).toBeNull();
  expect(tab2.onSignedOut).not.toHaveBeenCalled();
});

// Round 2, finding 2 (spec 065 "New test (I3-06)", AT-87): reader B has the task page and a
// cached preview open in two tabs. An administrator hides a comment. Only tab 1 gets the comments
// frame. Tab 2 drops the body at once and ignores its slow, earlier answers of the options and of
// a preview comment page. An unaffected sibling tab on another task, with /me failing, keeps its
// data and stays signed in
test("AT-87: two tabs drop a hidden body, and a sibling tab stays signed in", async () => {
  const slowOptions = deferred();
  const slowPage = deferred();
  let hidden = false;
  let mode: "normal" | "next-page" | "slow" = "normal";
  const optionsAnswer = () => {
    const now = mode;
    mode = "normal";
    if (now === "slow") return slowOptions.promise;
    if (now === "next-page") return json(options([comment()], { comment_total: 2, comments_next_cursor: NEXT }));
    return json(options([hidden ? HIDDEN : comment()]));
  };
  const fetchMock = stubApi({
    ...routes(TASK_ID, optionsAnswer),
    ...routes(OTHER_TASK, () => json(options([comment({ task_id: OTHER_TASK, body: "Other words" })]))),
    [P.page]: () => slowPage.promise,
    "GET /api/v1/me": () => json({}, 500),
  });
  const tab1 = renderTab();
  const tab2 = renderTab();
  const sibling = renderTab(OTHER_TASK);
  const one = connect(tab1);
  const two = connect(tab2);
  connect(sibling);
  const siblingStart = sibling.purges.generation(OTHER_TASK);
  await openPreview(tab1);
  await openPreview(tab2);
  await openPreview(sibling);
  await waitFor(() => expect(text(tab2)).toContain(SECRET));
  // Tab 2 alone reloads twice (detail frames on its own socket). The first reload answers with a
  // next page, whose request is slow. The second options request is slow
  const pages = () => callsTo(fetchMock, P.page).length;
  mode = "next-page";
  two.socket.frame({ type: "task.changed", sub: two.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(pages()).toBe(1));
  expect(text(tab2)).toContain(SECRET); // the first page of the cached preview
  const optionsBefore = callsTo(fetchMock, P.options).length;
  mode = "slow";
  two.socket.frame({ type: "task.changed", sub: two.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(callsTo(fetchMock, P.options).length).toBe(optionsBefore + 1));
  // The administrator hides the comment. Only tab 1 gets the frame
  hidden = true;
  one.socket.frame({ type: "task.changed", sub: one.sub, task_id: TASK_ID, change: "comments" });
  expect(text(tab1)).not.toContain(SECRET);
  expect(text(tab2)).not.toContain(SECRET);
  expect(tab2.purges.generation(TASK_ID)).toBeGreaterThan(0);
  await act(async () => slowOptions.resolve(json(options([comment()]))));
  await act(async () => slowPage.resolve(json(page([comment({ id: "late" })], 2))));
  for (const tab of [tab1, tab2]) {
    const form = await within(tab.view.container).findByRole("form", { name: "Change project" });
    await waitFor(() => expect(within(form).getByText("Hidden comment.")).toBeTruthy());
    expect(text(tab)).not.toContain(SECRET);
  }
  // The sibling tab: no purge of its task, its preview stays, no /me read, no sign-out
  expect(sibling.purges.generation(OTHER_TASK)).toBe(siblingStart);
  expect(text(sibling)).toContain("Other words");
  expect(sibling.onSignedOut).not.toHaveBeenCalled();
  expect(callsTo(fetchMock, "GET /api/v1/me")).toHaveLength(0);
});

// Round 4 (AT-87): the socket closes with 4003 and waits until the tab wakes. A task opened in that wait
// loads no preview. The `subscribed` of that task after the reconnect allows it
test("AT-87: a task opened while the socket waits after 4003 loads no preview", async () => {
  const fetchMock = stubApi({
    ...routes(TASK_ID, () => json(options([comment()]))),
    ...routes(OTHER_TASK, () => json(options([comment({ task_id: OTHER_TASK, body: "Other words" })]))),
  });
  const tab = renderTab(OTHER_TASK);
  const first = connect(tab);
  first.socket.serverClose(4003);
  tab.show(TASK_ID);
  await within(tab.view.container).findByRole("heading", { level: 2, name: "Discussed task (T-77)" });
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(callsTo(fetchMock, P.options)).toHaveLength(0);
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(false);
  expect(tab.server.sockets).toHaveLength(1); // 4003: no reconnect before the tab wakes
  act(() => window.dispatchEvent(new Event("online")));
  await waitFor(() => expect(tab.server.sockets).toHaveLength(2), { timeout: 3000 });
  const socket = tab.server.last;
  socket.open();
  await waitFor(() => expect(() => socket.subOf(TOPIC)).not.toThrow());
  expect(callsTo(fetchMock, P.options)).toHaveLength(0);
  socket.frame({ type: "subscribed", sub: socket.subOf(TOPIC) });
  const form = await openPreview(tab);
  expect(form.textContent).toContain(SECRET);
});

// Round 4 (AT-87): a `limit` error ends the subscription. The preview goes, it does not load
// again, and a late options answer from before changes nothing
test("AT-87: after a limit error the preview does not load again", async () => {
  const slow = deferred();
  let mode: "normal" | "slow" = "normal";
  const fetchMock = stubApi(
    routes(TASK_ID, () => {
      const now = mode;
      mode = "normal";
      return now === "slow" ? slow.promise : json(options([comment()]));
    }),
  );
  const tab = renderConnected();
  await openPreview(tab);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  mode = "slow";
  tab.socket.frame({ type: "task.changed", sub: tab.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(mode).toBe("normal"));
  const optionsBefore = callsTo(fetchMock, P.options).length;
  tab.socket.frame({ type: "error", sub: tab.sub, code: "limit" });
  expect(text(tab)).not.toContain(SECRET);
  await act(async () => slow.resolve(json(options([comment()]))));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(text(tab)).not.toContain(SECRET);
  expect(callsTo(fetchMock, P.options)).toHaveLength(optionsBefore);
  expect(within(tab.view.container).queryByRole("button", { name: "Change project" })).toBeNull();
});

type Live = Tab & { socket: FakeSocket; sub: string };
interface LiveCase {
  name: string;
  step: (live: Live) => Promise<void> | void;
  shows: boolean;
}

// The cases after a confirmed subscription of TASK_ID. `shows`: the page may show the preview
const LIVE_CASES: LiveCase[] = [
  { name: "subscribed", step: () => undefined, shows: true },
  ...[1006, 1011, 4001, 4003].map((code) => ({
    name: `close ${code}`,
    step: (live: Live) => live.socket.serverClose(code),
    shows: false,
  })),
  { name: "client close", step: (live: Live) => act(() => live.client.dispose()), shows: false },
  ...["limit", "not_found", "internal"].map((code) => ({
    name: `error ${code}`,
    step: (live: Live) => live.socket.frame({ type: "error", sub: live.sub, code }),
    shows: false,
  })),
  {
    name: "access closure",
    step: (live: Live) => live.socket.frame({ type: "subscription.closed", sub: live.sub, reason: "access" }),
    shows: false,
  },
  {
    name: "renew after an access closure",
    step: async (live: Live) => {
      live.socket.frame({ type: "subscription.closed", sub: live.sub, reason: "access" });
      await waitFor(() => expect(live.socket.sent.filter((m) => m.type === "subscribe")).toHaveLength(2));
      live.socket.frame({ type: "subscribed", sub: live.socket.subOf(TOPIC) });
    },
    shows: true,
  },
  { name: "task switch", step: (live: Live) => live.show(OTHER_TASK), shows: false },
  {
    name: "comments frame",
    step: (live: Live) => live.socket.frame({ type: "task.changed", sub: live.sub, task_id: TASK_ID, change: "comments" }),
    shows: true,
  },
  { name: "view.refetch", step: (live: Live) => live.socket.frame({ type: "view.refetch", sub: live.sub }), shows: true },
  {
    name: "purge message",
    step: () => purgeChannels()[0].deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID }),
    shows: true,
  },
];

// Round 4 (AT-87, AC-29): one rule for every live state. A new page shows no preview. After the
// `subscribed` of the task, each case shows the preview only when the subscription still holds
test.each(LIVE_CASES)("the preview follows the subscription: $name", async ({ step, shows }) => {
  stubApi({
    ...routes(TASK_ID, () => json(options([comment()]))),
    ...routes(OTHER_TASK, () => json(options([]))),
  });
  const tab = renderTab();
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(false); // the initial open
  const live = { ...tab, ...connect(tab) };
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(true);
  await openPreview(live);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  await step(live);
  expect(tab.purges.canShowDiscussion(TASK_ID)).toBe(shows);
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  if (!shows) {
    expect(text(tab)).not.toContain(SECRET);
  }
});

// Round 5 (AC-12): a 404 of an older options request arrives after a newer refresh succeeded.
// It is not current, so it does not purge the page. The task and the preview stay
test("a late 404 of an older preview request changes nothing", async () => {
  const slow = deferred();
  let calls = 0;
  stubApi(
    routes(TASK_ID, () => {
      calls += 1;
      return calls === 2 ? slow.promise : json(options([comment({ body: "Plain words" })]));
    }),
  );
  const tab = renderConnected();
  await openPreview(tab);
  await waitFor(() => expect(text(tab)).toContain("Plain words"));
  tab.socket.frame({ type: "task.changed", sub: tab.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(calls).toBe(2));
  tab.socket.frame({ type: "task.changed", sub: tab.sub, task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(calls).toBe(3));
  const form = await within(tab.view.container).findByRole("form", { name: "Change project" });
  await waitFor(() => expect(within(form).getByText("Plain words")).toBeTruthy());
  await act(async () => slow.resolve(json({ type: "not_found", title: "x", status: 404 }, 404)));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(within(tab.view.container).getByRole("heading", { level: 2, name: "Discussed task (T-77)" })).toBeTruthy();
  expect(text(tab)).toContain("Plain words");
  expect(text(tab)).not.toContain("This task is no longer available.");
});

// AC12 (spec 065 section f, round 7): a purge never goes over the session channel, so a sibling
// tab that the purge does not affect stays signed in, also when /me fails
test("a purge leaves the session channel and /me alone", async () => {
  const fetchMock = stubApi({ ...routes(TASK_ID, () => json(options([comment()]))), "GET /api/v1/me": () => json({}, 500) });
  const tab = renderConnected();
  await openPreview(tab);
  const sessionSignals = vi.fn();
  const session = openSessionSignal(sessionSignals);
  const { socket, sub } = tab;
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" });
  purgeChannels()[0].deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID });
  session.close();
  const sessionPosts = FakeChannel.channels.filter((each) => each.name === SESSION_CHANNEL);
  expect(sessionPosts.flatMap((each) => each.posted)).toEqual([]);
  expect(sessionSignals).not.toHaveBeenCalled();
  expect(callsTo(fetchMock, "GET /api/v1/me")).toHaveLength(0);
  expect(tab.onSignedOut).not.toHaveBeenCalled();
});

// AC12: a message for another task, a malformed message and a session message change nothing. A
// received purge is not posted again
test("only a purge message of this task purges", async () => {
  stubApi(routes(TASK_ID, () => json(options([comment()]))));
  const tab = renderConnected();
  await openPreview(tab);
  const channel = purgeChannels()[0];
  const start = tab.purges.generation(TASK_ID);
  const postedBefore = channel.posted.length;
  for (const data of [{ view: DISCUSSION_VIEW, task_id: OTHER_TASK }, { view: "board", task_id: TASK_ID }, "session-end"]) {
    channel.deliver(data);
  }
  expect(tab.purges.generation(TASK_ID)).toBe(start);
  expect(text(tab)).toContain(SECRET);
  channel.deliver({ view: DISCUSSION_VIEW, task_id: TASK_ID });
  expect(tab.purges.generation(TASK_ID)).toBe(start + 1);
  expect(channel.posted).toHaveLength(postedBefore); // a received purge is not posted again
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
