// Packet 100 AC1, AC2 and AC7: the custom field section of the task page (KX-07, CF-06, CF-08,
// CF-11, AT-55, AT-56 display). Each of the nine editors writes through `PATCH` `custom_values`
// with `If-Match`. Each refusal of packet 086 shows next to its editor. A purge of the field
// values closes an open editor and discards its draft (AC-29 rules 3 to 5).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { DiscussionPurgeContext, DiscussionPurges } from "./discussionPurge";
import { FIELD_PURGE_CHANNEL, FIELD_VIEW, FieldPurgeContext, FieldPurges } from "./fieldPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { FieldValue, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { CONTRIBUTOR, type Handler, PLATFORM, PROJECT_ID, VIEWER, bodyOf, callsTo, deferred, headersOf, json, stubApi } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000100";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const GRACE = { id: "0190d000-0000-7000-8000-000000000002", name: "Grace Hopper" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;
const OPTIONS = [
  { id: "opt-high", label: "High", colour: "red", order: 0 },
  { id: "opt-low", label: "Low", colour: "green", order: 1 },
];

let n = 0;
function fieldValue(type: string, label: string, value: unknown, extra: Partial<FieldValue> = {}): FieldValue {
  n += 1;
  const settings: Record<string, unknown> = type.endsWith("select")
    ? { options: OPTIONS }
    : type === "person"
      ? { cardinality: "multiple" }
      : {};
  return {
    field_id: `0190f000-0000-7000-8000-0000000001${String(n).padStart(2, "0")}`,
    key: `f_${type.replace(/_/g, "").slice(0, 4)}${String(n).padStart(2, "0")}`.slice(0, 8),
    tier: "organisation",
    label,
    help_text: null,
    type,
    settings,
    display_order: n,
    value,
    people: type === "person" ? [] : null,
    ...extra,
  };
}

function task(fields: FieldValue[], revision = 3): Task {
  return {
    id: TASK_ID,
    display_id: "T-100",
    title: "Field task",
    description: null,
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Intranet refresh" },
    team: PLATFORM,
    assignees: [],
    detail_revision: revision,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: revision,
    updated_by: ADA,
    custom_fields: fields,
  };
}

const EMPTY_PAGE = { items: [], total: 0, next_cursor: null };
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

function routes(current: { task: Task }, extra: Record<string, Handler> = {}): Record<string, Handler> {
  return {
    [TASK]: () => json(current.task),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json(EMPTY_PAGE),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json(EMPTY_PAGE),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () => json(NO_DESTINATIONS),
    ...extra,
  };
}

function renderPage(purges = new FieldPurges(), me = CONTRIBUTOR) {
  return render(
    <FieldPurgeContext.Provider value={purges}>
      <TaskDetail taskId={TASK_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </FieldPurgeContext.Provider>,
  );
}

function section() {
  return within(screen.getByRole("region", { name: "Fields" }));
}

async function openEditor(label: string) {
  fireEvent.click(await screen.findByRole("button", { name: `Set ${label}` }));
  return within(screen.getByRole("form", { name: `Set ${label}` }));
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// AC1 (KX-07, CF-06, CF-08, AT-56 display): every field with its label, help text and value. An
// inactive person shows as inactive. An empty value shows "Not set". Values are plain text.
test("AT-56: the section lists each field with its label, help text and value", async () => {
  const fields = [
    fieldValue("text", "Code", "<b>A-1</b>", { help_text: "The budget code" }),
    fieldValue("single_select", "Priority", "opt-high"),
    fieldValue("multi_select", "Areas", ["opt-low", "opt-high"]),
    fieldValue("checkbox", "Signed off", false),
    fieldValue("number", "Points", 2.5, { settings: { unit: "days" } }),
    fieldValue("person", "Reviewers", [ADA.id, GRACE.id], {
      people: [
        { ...ADA, active: true },
        { ...GRACE, active: false },
      ],
    }),
    fieldValue("date", "Due", null),
  ];
  stubApi(routes({ task: task(fields) }));
  renderPage();
  await screen.findByRole("region", { name: "Fields" });
  const text = screen.getByRole("region", { name: "Fields" }).textContent ?? "";
  expect(text).toContain("<b>A-1</b>"); // CF-11: shown as text, never as HTML
  expect(screen.queryByText("A-1", { selector: "b" })).toBeNull();
  expect(text).toContain("The budget code");
  expect(text).toContain("High");
  expect(text).toContain("Low, High");
  expect(text).toContain("No");
  expect(text).toContain("2.5 days");
  expect(text).toContain("Ada Lovelace, Grace Hopper (inactive)");
  expect(section().getByText("Due").nextElementSibling?.textContent ?? section().getByText("Not set").textContent).toContain("Not set");
});

// AC1: a task without fields has no section. A Portfolio viewer never reads a task, but a reader
// without the write role gets no Set control.
test("a task without fields has no section, and a reader without the write role has no Set control", async () => {
  stubApi(routes({ task: task([]) }));
  const view = renderPage();
  await screen.findByRole("heading", { name: /Field task/ });
  expect(screen.queryByRole("region", { name: "Fields" })).toBeNull();
  view.unmount();
  stubApi(routes({ task: task([fieldValue("text", "Code", "A-1")]) }));
  renderPage(new FieldPurges(), VIEWER);
  await screen.findByRole("region", { name: "Fields" });
  expect(screen.queryByRole("button", { name: "Set Code" })).toBeNull();
});

interface EditCase {
  type: string;
  label: string;
  stored: unknown;
  edit: (form: ReturnType<typeof within>) => Promise<void>;
  sent: unknown;
}

const EDIT_CASES: EditCase[] = [
  { type: "text", label: "Code", stored: "A-1", sent: "B-2", edit: async (form) => {
    fireEvent.change(form.getByLabelText("Code"), { target: { value: "B-2" } });
  } },
  { type: "long_text", label: "Notes", stored: null, sent: "Line one", edit: async (form) => {
    fireEvent.change(form.getByLabelText("Notes"), { target: { value: "Line one" } });
  } },
  { type: "url", label: "Link", stored: null, sent: "https://example.org/a", edit: async (form) => {
    fireEvent.change(form.getByLabelText("Link"), { target: { value: "https://example.org/a" } });
  } },
  { type: "number", label: "Points", stored: 1, sent: 2.25, edit: async (form) => {
    fireEvent.change(form.getByLabelText("Points"), { target: { value: "2.25" } });
  } },
  { type: "date", label: "Due", stored: null, sent: "2027-01-05", edit: async (form) => {
    fireEvent.change(form.getByLabelText("Due"), { target: { value: "2027-01-05" } });
  } },
  { type: "single_select", label: "Priority", stored: "opt-high", sent: null, edit: async (form) => {
    fireEvent.change(form.getByLabelText("Priority"), { target: { value: "" } });
  } },
  { type: "multi_select", label: "Areas", stored: ["opt-high"], sent: ["opt-high", "opt-low"], edit: async (form) => {
    fireEvent.click(form.getByLabelText("Low"));
  } },
  { type: "checkbox", label: "Signed off", stored: null, sent: true, edit: async (form) => {
    fireEvent.click(form.getByLabelText("Signed off"));
  } },
];

// AC2 (AT-55, D-05, CON-01): each editor sends only its key in `custom_values`, with `If-Match` on
// the detail revision that it opened with. A cleared value sends null. The editor closes on save.
test.each(EDIT_CASES)("AT-55: the $type editor writes its value with If-Match", async (item) => {
  const field = fieldValue(item.type, item.label, item.stored);
  const current = { task: task([field]) };
  const fetchMock = stubApi(routes(current, { [PATCH]: () => json(task([{ ...field, value: item.sent }], 4)) }));
  renderPage();
  const form = await openEditor(item.label);
  await item.edit(form);
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  const [call] = callsTo(fetchMock, PATCH);
  expect(bodyOf(call)).toEqual({ custom_values: { [field.key]: item.sent } });
  expect(headersOf(call)["If-Match"]).toBe('"3"');
  expect(screen.queryByRole("form", { name: `Set ${item.label}` })).toBeNull();
});

// AC2 (AT-55): a number that does not parse goes as typed, so the server names the field. The
// refusal shows next to the editor, linked to the control, and the draft stays.
test("AT-55: field_value_not_valid shows next to its editor and keeps the draft", async () => {
  const field = fieldValue("number", "Points", null);
  stubApi(routes({ task: task([field]) }, {
    [PATCH]: () => json({ type: "field_value_not_valid", status: 422, key: field.key, label: "Points" }, 422),
  }));
  renderPage();
  const form = await openEditor("Points");
  fireEvent.change(form.getByLabelText("Points"), { target: { value: "12abc" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  const alert = await form.findByRole("alert");
  expect(alert.textContent).toContain("The value is not valid for Points");
  expect(alert.textContent).toContain("at most 6 decimal places");
  expect(form.getByLabelText("Points").getAttribute("aria-describedby")).toContain(alert.id);
  expect(form.getByLabelText<HTMLInputElement>("Points").value).toBe("12abc");
});

// AC2 (AC-25 rule 17): a retired or unknown key gets the same answer. The editor says that the
// field is not available, and names no other field.
test("field_key_not_available shows next to its editor", async () => {
  const field = fieldValue("text", "Code", null);
  stubApi(routes({ task: task([field]) }, {
    [PATCH]: () => json({ type: "field_key_not_available", status: 422, key: field.key }, 422),
  }));
  renderPage();
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "X" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  expect((await form.findByRole("alert")).textContent).toContain("This field is not available on this task");
});

// AC2 (CON-01, KX-07): a 409 keeps the draft, and the next save sends the revision of the current
// record. A 403 (LIF-03, or no edit authority) shows its own refusal.
test("a revision conflict keeps the draft and saves against the current revision", async () => {
  const field = fieldValue("text", "Code", "A-1");
  const answers = [
    () => json({ type: "revision_conflict", status: 409, current: task([{ ...field, value: "Z" }], 7) }, 409),
    () => json(task([{ ...field, value: "Mine" }], 8)),
  ];
  const fetchMock = stubApi(routes({ task: task([field]) }, { [PATCH]: () => (answers.shift() ?? answers[0])() }));
  renderPage();
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "Mine" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  expect((await form.findByRole("alert")).textContent).toContain("Your value is kept");
  expect(form.getByLabelText<HTMLInputElement>("Code").value).toBe("Mine");
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(headersOf(callsTo(fetchMock, PATCH)[1])["If-Match"]).toBe('"7"');
});

test("a forbidden save shows the refusal next to the editor", async () => {
  const field = fieldValue("checkbox", "Signed off", null);
  stubApi(routes({ task: task([field]) }, { [PATCH]: () => json({ type: "forbidden" }, 403) }));
  renderPage();
  const form = await openEditor("Signed off");
  fireEvent.click(form.getByLabelText("Signed off"));
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  expect((await form.findByRole("alert")).textContent).toContain("You cannot edit the fields of this task now");
});

// AC7 (AC-29 rules 3 to 5, AT-107 field part): a purge of the field values, also from another tab
// or a project move, closes the open editor and discards its draft at once.
test("AT-107: a field purge closes the open editor and discards its draft", async () => {
  const field = fieldValue("text", "Code", "A-1");
  stubApi(routes({ task: task([field]) }));
  const purges = new FieldPurges();
  renderPage(purges);
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "A-1 unsaved draft" } });
  act(() => purges.purge(TASK_ID, false));
  expect(screen.queryByRole("form", { name: "Set Code" })).toBeNull();
  expect(document.body.textContent).not.toContain("unsaved draft");
  expect(document.body.textContent).toContain("The field editor closed and its unsaved value was discarded");
});

// AC7 (purge generation): a write answer that arrives after the purge shows no value of it. The
// page reloads instead.
test("AT-107: a write answer from before a purge shows no value", async () => {
  const field = fieldValue("text", "Code", null);
  const current = { task: task([field]) };
  const gate = deferred();
  stubApi(routes(current, {
    [PATCH]: () => gate.promise,
  }));
  const purges = new FieldPurges();
  renderPage(purges);
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "Old answer" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  act(() => purges.purge(TASK_ID, false));
  gate.resolve(json(task([{ ...field, value: "Old answer" }], 4)));
  await waitFor(() => expect(document.body.textContent).toContain("The field editor closed"));
  await waitFor(() => expect(section().getByText("Not set")).toBeTruthy());
  expect(document.body.textContent).not.toContain("Old answer");
});

// AC7 (CF-09): a reload without the edited field (a retirement) closes the editor with a notice.
test("AT-57: a reload without the edited field closes its editor", async () => {
  const field = fieldValue("text", "Code", "A-1");
  const current = { task: task([field]) };
  stubApi(routes(current));
  renderPage();
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "A-1 draft" } });
  current.task = task([]);
  act(() => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(document.body.textContent).toContain("This field is no longer available"));
  expect(document.body.textContent).not.toContain("draft");
});

// AC2 (AT-55, AT-122 picker screen, round 2): the ninth editor. The person picker of the task page
// chooses a person, and the save sends the user ID in `custom_values` with `If-Match`.
test("AT-122: the person editor picks a person and writes the ID with If-Match", async () => {
  const field = fieldValue("person", "Reviewers", null);
  const fetchMock = stubApi(routes({ task: task([field]) }, {
    [`GET /api/v1/people?field_id=${field.field_id}&task_id=${TASK_ID}`]: () =>
      json({ items: [{ ...GRACE, teams: ["Platform"] }], next_cursor: null }),
    [PATCH]: () => json(task([{ ...field, value: [GRACE.id], people: [{ ...GRACE, active: true }] }], 4)),
  }));
  renderPage();
  const form = await openEditor("Reviewers");
  fireEvent.click(form.getByRole("button", { name: "Search" }));
  fireEvent.click(await form.findByRole("button", { name: "Choose Grace Hopper (Platform)" }));
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  const [call] = callsTo(fetchMock, PATCH);
  expect(bodyOf(call)).toEqual({ custom_values: { [field.key]: [GRACE.id] } });
  expect(headersOf(call)["If-Match"]).toBe('"3"');
});

// Packet 123 (CF-16, DEC-28.3): the picker on the task page shows no email address. One person of
// the answer carries an email anyway, so the screen must leave it out. The name and the team names
// show, as the control, also in the chosen list after the choice.
test("AT-122.15: the person picker on the task page shows no email address", async () => {
  const field = fieldValue("person", "Reviewers", null);
  const emails = ["grace@example.invalid", "ada@example.invalid"];
  stubApi(routes({ task: task([field]) }, {
    [`GET /api/v1/people?field_id=${field.field_id}&task_id=${TASK_ID}&q=a`]: () =>
      json({
        items: [
          { ...GRACE, teams: ["Platform"] },
          { ...ADA, teams: ["Data", "Platform"], email: emails[1] },
        ],
        next_cursor: null,
      }),
  }));
  renderPage();
  const form = await openEditor("Reviewers");
  fireEvent.change(form.getByLabelText("Search people for Reviewers"), { target: { value: "a" } });
  fireEvent.click(form.getByRole("button", { name: "Search" }));
  expect(await form.findByRole("button", { name: "Choose Grace Hopper (Platform)" })).toBeTruthy();
  expect(form.getByRole("button", { name: "Choose Ada Lovelace (Data, Platform)" })).toBeTruthy();
  const noEmail = () => {
    for (const email of [...emails, CONTRIBUTOR.email]) {
      expect(document.body.innerHTML).not.toContain(email);
    }
    expect(document.body.textContent).not.toContain("@");
  };
  noEmail();
  fireEvent.click(form.getByRole("button", { name: "Choose Ada Lovelace (Data, Platform)" }));
  expect(await form.findByRole("button", { name: "Remove Ada Lovelace" })).toBeTruthy();
  noEmail();
});

// Packet 123 (AC-25 rule 23, AC-22): the task page opens after a move from Intranet refresh (A) to
// Research (B). The answer holds the organisation field only, and the activity holds the removal
// entry. No label or value of the project field of A shows. The organisation field and the
// removal entry show, as the control.
test("AT-82.5: a task page opened after the move shows no value or label of a field of A", async () => {
  const org = fieldValue("text", "Org code", "Stays");
  const moved: Task = {
    ...task([org], 5),
    project: { id: "0190a000-0000-7000-8000-000000000082", display_id: "P-2", name: "Research" },
  };
  const removal = {
    id: "0190e000-0000-7000-8000-000000000001",
    occurred_at: "2026-12-24T10:00:00Z",
    actor: ADA,
    action: "task.custom_values_removed",
    project: { id: PROJECT_ID, display_id: "P-1", name: null },
  };
  stubApi(routes({ task: moved }, {
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json({ items: [removal], total: 1, next_cursor: null }),
  }));
  renderPage();
  await screen.findByRole("region", { name: "Fields" });
  expect(await section().findByText("Stays")).toBeTruthy();
  expect(section().getByText("Org code")).toBeTruthy();
  expect(await screen.findByText(/Removed the values of the fields of a project you cannot see\./)).toBeTruthy();
  for (const hidden of ["Intranet only", "Budget code", "Project value 7731", "Intranet refresh"]) {
    expect(document.body.textContent).not.toContain(hidden);
  }
});

// ---- Round 2: the purge paths through the live page (AC7, AT-107, CF-17) ----

const SECRET = "Project value 7731";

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

afterEach(() => {
  clients.forEach((client) => client.dispose());
  clients = [];
});

// The task page with a real LiveClient on a fake socket, its own purges and the channel bus.
function renderLive() {
  FakeChannel.channels = [];
  vi.stubGlobal("BroadcastChannel", FakeChannel);
  const live = new FakeServer();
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
  render(
    <FieldPurgeContext.Provider value={new FieldPurges()}>
      <DiscussionPurgeContext.Provider value={new DiscussionPurges()}>
        <LiveContext.Provider value={client}>
          <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
        </LiveContext.Provider>
      </DiscussionPurgeContext.Provider>
    </FieldPurgeContext.Provider>,
  );
  const socket = live.accept();
  return { socket, sub: socket.subOf(`task:${TASK_ID}`) };
}

// A project field with a value, and an open editor of it that holds a draft.
async function openProjectEditor(current: { task: Task }) {
  const field = fieldValue("text", "Budget code", SECRET, { tier: "project" });
  current.task = task([field]);
  stubApi(routes(current));
  const tab = renderLive();
  await waitFor(() => expect(section().getByText(SECRET)).toBeTruthy());
  const form = await openEditor("Budget code");
  fireEvent.change(form.getByLabelText("Budget code"), { target: { value: "unsaved draft" } });
  return tab;
}

function expectPurged() {
  expect(screen.queryByRole("form", { name: "Set Budget code" })).toBeNull();
  expect(document.body.textContent).not.toContain("unsaved draft");
  expect(document.body.textContent).not.toContain(SECRET);
  expect(document.body.textContent).toContain("The field editor closed and its unsaved value was discarded");
}

// AC7 (CF-17, scope item 6, packet 086 rule): the task topic event of a project move removes the
// project field value and closes its open editor at once, before the refetch answers.
test("AT-107: a project move frame removes the project field values and the open editor", async () => {
  const current = { task: task([]) };
  const { socket, sub } = await openProjectEditor(current);
  current.task = task([]); // the moved task holds no field of the old project
  act(() => socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "scope" }));
  expectPurged();
  await waitFor(() => expect(screen.queryByRole("region", { name: "Fields" })).toBeNull());
});

// AC7 (AC-29 rule 5): a purge message of another tab on `pm-purge-fields` removes the values and
// closes the open editor of this tab.
test("AT-107: a purge message of another tab closes the open editor", async () => {
  const current = { task: task([]) };
  await openProjectEditor(current);
  const other = new FakeChannel(FIELD_PURGE_CHANNEL);
  act(() => other.postMessage({ view: FIELD_VIEW, task_id: TASK_ID }));
  expectPurged();
});

// AC7 (AC-29 rules 2 to 4): a `view.refetch` after a field retirement removes the values and
// closes the open editor. The refetch shows only what the server returns.
test("AT-107: view.refetch removes the values and closes the open editor", async () => {
  const current = { task: task([]) };
  const { socket, sub } = await openProjectEditor(current);
  current.task = task([]); // the field retired
  act(() => socket.frame({ type: "view.refetch", sub }));
  expectPurged();
  await waitFor(() => expect(screen.queryByRole("region", { name: "Fields" })).toBeNull());
});

// ---- Round 3: stored options that the field no longer has, and a null write answer ----

// Spec 065 edge case: a stored removed option shows as "(removed option)". In the multi-select
// editor it is a checked row that the user can clear. The save then sends the other options only.
test("AT-55: a removed option of a multi-select shows as a row that the user can clear", async () => {
  const field = fieldValue("multi_select", "Areas", ["opt-gone", "opt-low"]);
  const fetchMock = stubApi(routes({ task: task([field]) }, { [PATCH]: () => json(task([{ ...field, value: ["opt-low"] }], 4)) }));
  renderPage();
  await waitFor(() => expect(section().getByText("(removed option), Low")).toBeTruthy());
  const form = await openEditor("Areas");
  const removed = form.getByLabelText("(removed option)");
  expect(removed).toHaveProperty("checked", true);
  fireEvent.click(removed);
  expect(form.queryByLabelText("(removed option)")).toBeNull();
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(bodyOf(callsTo(fetchMock, PATCH)[0])).toEqual({ custom_values: { [field.key]: ["opt-low"] } });
});

// Spec 065 edge case: the single-select editor shows a stored removed option as a choice, not as
// "Not set". The user can choose "Not set" to clear it.
test("AT-55: a removed option of a single-select shows as a choice that the user can clear", async () => {
  const field = fieldValue("single_select", "Priority", "opt-gone");
  const fetchMock = stubApi(routes({ task: task([field]) }, { [PATCH]: () => json(task([{ ...field, value: null }], 4)) }));
  renderPage();
  const form = await openEditor("Priority");
  const select = form.getByLabelText<HTMLSelectElement>("Priority");
  expect(select.value).toBe("opt-gone");
  expect(select.selectedOptions[0].textContent).toBe("(removed option)");
  fireEvent.change(select, { target: { value: "" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await screen.findByText("Saved.");
  expect(bodyOf(callsTo(fetchMock, PATCH)[0])).toEqual({ custom_values: { [field.key]: null } });
});

// Generalising check (round 3): a stored number value of another form shows in the editor as
// text, so the editor never hides a stored value.
test("a stored number of another form shows in the number editor", async () => {
  const field = fieldValue("number", "Points", "12 days");
  stubApi(routes({ task: task([field]) }));
  renderPage();
  const form = await openEditor("Points");
  expect(form.getByLabelText<HTMLInputElement>("Points").value).toBe("12 days");
});

// Round 3: a field save that gets no answer, because another write of the page runs, ends its
// pending state. The editor stays open with its draft, and Save works again.
test("a field save during another write ends its pending state", async () => {
  const field = fieldValue("text", "Code", "A-1");
  const gate = deferred();
  stubApi(routes({ task: task([field]) }, {
    [PATCH]: () => gate.promise,
    "GET /api/v1/teams?limit=200": () => json({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
  }));
  renderPage();
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  const edit = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(edit).getByLabelText("Title"), { target: { value: "New title" } });
  const form = await openEditor("Code");
  fireEvent.change(form.getByLabelText("Code"), { target: { value: "My draft" } });
  fireEvent.click(within(edit).getByRole("button", { name: "Save" })); // the page write runs
  await act(async () => {
    fireEvent.submit(screen.getByRole("form", { name: "Set Code" })); // write() answers null
  });
  expect(within(screen.getByRole("form", { name: "Set Code" })).queryByText("Saving.")).toBeNull();
  await act(async () => gate.resolve(json(task([field], 4))));
  const after = within(screen.getByRole("form", { name: "Set Code" }));
  await waitFor(() => expect(after.getByRole("button", { name: "Save" })).toHaveProperty("disabled", false));
  expect(after.getByRole("button", { name: "Cancel" })).toHaveProperty("disabled", false);
  expect(after.getByLabelText<HTMLInputElement>("Code").value).toBe("My draft");
});
