// Packet 086 AC8: the client purge of the custom field values after a project move (spec 065
// section f, CF-17, AC-29, AC-25 rule 23). Each tab has a real LiveClient on a fake socket, its own
// DiscussionPurges and its own FieldPurges. A fake BroadcastChannel bus joins the tabs. The task
// page shows the values through their activity entries until I3-15 adds the field section.
import type { ReactNode } from "react";
import { act, cleanup, render, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { DiscussionPurgeContext, DiscussionPurges } from "./discussionPurge";
import {
  FIELD_PURGE_CHANNEL,
  FIELD_VIEW,
  FieldPurgeContext,
  FieldPurges,
  isFieldPurge,
  withoutValueEntries,
  withoutValues,
} from "./fieldPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer, type FakeSocket } from "./liveTestSupport";
import type { ActivityEntry, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { useTaskPage } from "./useTaskPage";
import { CONTRIBUTOR, type Handler, PLATFORM, PROJECT_ID, callsTo, deferred, json, stubApi } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000086";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const SECRET = "Pre-move value 4417";
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const TOPIC = `task:${TASK_ID}`;

function task(value: string | null): Task {
  return {
    id: TASK_ID,
    display_id: "T-86",
    title: "Moved task",
    description: null,
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Intranet refresh" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: ADA,
    custom_fields: [
      {
        field_id: "0190f000-0000-7000-8000-000000000001",
        key: "f_abc123",
        tier: "project",
        label: "Budget code",
        help_text: null,
        type: "text",
        settings: {},
        display_order: 0,
        value,
      },
    ],
  };
}

const VALUE_ENTRY: ActivityEntry = {
  id: "0190e000-0000-7000-8000-000000000001",
  occurred_at: "2026-12-22T09:00:00Z",
  actor: ADA,
  action: "task.custom_values_changed",
  changes: [{ key: "f_abc123", label: "Budget code", values_shown: true, before: null, after: SECRET }],
};

// The task has no move choice, so the page shows no Change project form.
const NO_DESTINATIONS = {
  team: PLATFORM,
  detach: false,
  destinations: [],
  total: 0,
  detach_preview_token: null,
  detail_revision: 1,
  description: null,
  comments: [],
  comment_total: 0,
  comments_next_cursor: null,
  removed_fields: [],
};

function activityPage(entries: ActivityEntry[]) {
  return { items: entries, total: entries.length, next_cursor: null };
}

// A fake BroadcastChannel bus: a post reaches every other open channel of the same name.
class FakeChannel {
  static channels: FakeChannel[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(data: unknown): void {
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
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// The server state: before the move, the task holds the value and its entry. After it, neither.
function server(moved: { value: boolean }, slow?: Handler): Record<string, Handler> {
  return {
    [TASK]: () => json(task(moved.value ? null : SECRET)),
    [ACTIVITY]: slow ?? (() => json(activityPage(moved.value ? [] : [VALUE_ENTRY]))),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json(activityPage([])),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json(NO_DESTINATIONS),
  };
}

function renderTab() {
  const live = new FakeServer();
  const fields = new FieldPurges();
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: live.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  const view = render(
    <FieldPurgeContext.Provider value={fields}>
      <DiscussionPurgeContext.Provider value={new DiscussionPurges()}>
        <LiveContext.Provider value={client}>
          <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
        </LiveContext.Provider>
      </DiscussionPurgeContext.Provider>
    </FieldPurgeContext.Provider>,
  );
  return { live, fields, view };
}

type Tab = ReturnType<typeof renderTab>;

function text(tab: Tab): string {
  return tab.view.container.textContent ?? "";
}

function connect(tab: Tab): { socket: FakeSocket; sub: string } {
  const socket = tab.live.accept();
  return { socket, sub: socket.subOf(TOPIC) };
}

// AC8 (CF-17, AC-29, AT-123): the task topic event of the move clears the value entry at once,
// before the refetch answers, in this tab and in a second tab. The refetch then shows the moved
// task without the value.
test("AT-123: a move clears the values in every tab before the refetch", async () => {
  const moved = { value: false };
  const fetchMock = stubApi(server(moved));
  const one = renderTab();
  const two = renderTab();
  const first = connect(one);
  connect(two);
  await waitFor(() => expect(text(one)).toContain(SECRET));
  await waitFor(() => expect(text(two)).toContain(SECRET));
  const reads = callsTo(fetchMock, TASK).length;
  moved.value = true;
  act(() => first.socket.frame({ type: "task.changed", sub: first.sub, task_id: TASK_ID, change: "scope" }));
  expect(text(one)).not.toContain(SECRET);
  expect(text(two)).not.toContain(SECRET);
  expect(callsTo(fetchMock, TASK)).toHaveLength(reads); // the purge comes before the refetch
  await waitFor(() => expect(callsTo(fetchMock, TASK).length).toBeGreaterThan(reads));
  expect(text(one)).not.toContain(SECRET);
  expect(two.fields.generation(TASK_ID)).toBe(1);
});

// AC8 (spec 065 section f): an answer to a request sent before the purge changes nothing, also
// when it arrives late and holds the old value
test("a late answer from before the move shows no removed value", async () => {
  const moved = { value: false };
  const late = deferred();
  let slow = false;
  stubApi(
    server(moved, () => {
      if (slow) {
        slow = false;
        return late.promise;
      }
      return json(activityPage(moved.value ? [] : [VALUE_ENTRY]));
    }),
  );
  const tab = renderTab();
  const { socket, sub } = connect(tab);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  slow = true;
  act(() => socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "detail" }));
  await waitFor(() => expect(slow).toBe(false)); // the reload before the move is in flight
  moved.value = true;
  act(() => socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "scope" }));
  expect(text(tab)).not.toContain(SECRET);
  await act(async () => late.resolve(json(activityPage([VALUE_ENTRY]))));
  expect(text(tab)).not.toContain(SECRET);
  await waitFor(() => expect(text(tab)).toContain("Activity"));
  expect(text(tab)).not.toContain(SECRET);
});

// AC8 (spec 065 section f, reconnect): a move while the socket is down sends no frame. The next
// `subscribed` clears the values in this tab before its refetch.
test("a reconnect clears the values before its refetch", async () => {
  const moved = { value: false };
  const reload = deferred();
  let hold = false;
  stubApi(
    server(moved, () => (hold ? reload.promise : json(activityPage(moved.value ? [] : [VALUE_ENTRY])))),
  );
  const tab = renderTab();
  const { socket } = connect(tab);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  socket.serverClose(1011);
  moved.value = true;
  hold = true;
  await waitFor(() => expect(tab.live.sockets).toHaveLength(2), { timeout: 3000 });
  act(() => {
    tab.live.accept();
  });
  expect(text(tab)).not.toContain(SECRET);
  await act(async () => reload.resolve(json(activityPage([]))));
  expect(text(tab)).not.toContain(SECRET);
});

// AC8 adversarial: a detail change does not purge (the value stays until its refetch), and a
// purge message of another shape or of another task changes nothing
test("a detail frame and foreign messages do not purge", async () => {
  stubApi(server({ value: false }));
  const tab = renderTab();
  const { socket, sub } = connect(tab);
  await waitFor(() => expect(text(tab)).toContain(SECRET));
  act(() => socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "detail" }));
  expect(text(tab)).toContain(SECRET);
  const channel = FakeChannel.channels.find((each) => !each.closed && each.name === FIELD_PURGE_CHANNEL);
  act(() => {
    channel?.onmessage?.(new MessageEvent("message", { data: { view: FIELD_VIEW, task_id: "other" } }));
    channel?.onmessage?.(new MessageEvent("message", { data: { view: "task-discussion", task_id: TASK_ID } }));
    channel?.onmessage?.(new MessageEvent("message", { data: { view: FIELD_VIEW, task_id: "x".repeat(65) } }));
  });
  expect(text(tab)).toContain(SECRET);
  expect(tab.fields.generation(TASK_ID)).toBe(0);
});

// AC8: the helpers. A message names the view and a task ID only.
test("the purge helpers clear values and value entries only", () => {
  expect(isFieldPurge({ view: FIELD_VIEW, task_id: TASK_ID })).toBe(true);
  expect(isFieldPurge({ view: FIELD_VIEW, task_id: "" })).toBe(false);
  expect(isFieldPurge(null)).toBe(false);
  expect(withoutValues(task(SECRET)).custom_fields?.[0].value).toBeNull();
  // Packet 094: the names of a person field go with its value
  const person = task(null);
  const withPeople: Task = {
    ...person,
    custom_fields: person.custom_fields?.map((field) => ({
      ...field,
      type: "person",
      value: ["0190f000-0000-7000-8000-0000000000aa"],
      people: [{ id: "0190f000-0000-7000-8000-0000000000aa", name: SECRET, active: false }],
    })),
  };
  const purged = withoutValues(withPeople).custom_fields?.[0];
  expect([purged?.value, purged?.people]).toEqual([null, null]);
  expect(JSON.stringify(withoutValues(withPeople))).not.toContain(SECRET);
  const other: ActivityEntry = { ...VALUE_ENTRY, id: "e2", action: "task.comment_added" } as ActivityEntry;
  const cleared = withoutValueEntries(activityPage([VALUE_ENTRY, other]));
  expect(cleared.items.map((entry) => entry.action)).toEqual(["task.comment_added"]);
  expect(cleared.total).toBe(1);
});

// AC8 (round 2, useTaskPage `write`): a write that starts before a purge and answers after it
// shows no task from its answer. The pre-move value does not come back, also while the reload
// after the write is still in flight.
test("a write answer after a purge does not bring the value back", async () => {
  const reloadHeld = deferred();
  let reads = 0;
  stubApi({
    [TASK]: () => (++reads === 1 ? json(task(SECRET)) : reloadHeld.promise),
    [ACTIVITY]: () => json(activityPage([])),
  });
  const fields = new FieldPurges();
  const wrapper = ({ children }: { children: ReactNode }) => (
    <FieldPurgeContext.Provider value={fields}>{children}</FieldPurgeContext.Provider>
  );
  const { result } = renderHook(() => useTaskPage(TASK_ID, vi.fn()), { wrapper });
  await waitFor(() => expect(result.current.task?.kind).toBe("ok"));
  const answer = deferred();
  let written: unknown = "pending";
  let writing: Promise<void> = Promise.resolve();
  act(() => {
    writing = result.current
      .write(() => answer.promise.then(() => ({ kind: "ok" as const, data: task(SECRET) })))
      .then((value) => {
        written = value;
      });
  });
  act(() => fields.purge(TASK_ID, false));
  const shownValue = () => {
    const shown = result.current.task;
    return shown?.kind === "ok" ? shown.data.custom_fields?.[0].value : "none";
  };
  expect(shownValue()).toBeNull();
  await act(async () => answer.resolve(json({})));
  await waitFor(() => expect(reads).toBe(2)); // the reload after the write is in flight
  expect(shownValue()).toBeNull();
  await act(async () => reloadHeld.resolve(json(task(null))));
  await act(async () => writing);
  expect(shownValue()).toBeNull();
  expect(written).not.toBe("pending");
});
