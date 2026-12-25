// Packet 117 AC2 to AC4: the task page shows a CF-10 change of a field. "Waiting for the worker"
// or "Applying the change" shows next to the value, and Set is disabled with a reason. The page
// reads again with rising delays until the change ends, and stops when the page is hidden or
// closed. The note is a polite status region and never moves the focus.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { FieldChangeState } from "./fieldsApi";
import type { FieldValue, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { FIELD_HELD } from "./TaskFields";
import { CONTRIBUTOR, type Handler, PLATFORM, PROJECT_ID, VIEWER, callsTo, json, stubApi } from "./testSupport";
import { POLL_DELAYS_MS } from "./useChangePoll";

const TASK_ID = "0190c000-0000-7000-8000-000000000117";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const EMPTY_PAGE = { items: [], total: 0, next_cursor: null };

function field(label: string, key: string, value: unknown, change_state: FieldChangeState | null = null): FieldValue {
  return {
    field_id: `0190f000-0000-7000-8000-0000000117${key.slice(-2)}`,
    key,
    tier: "organisation",
    label,
    help_text: null,
    type: "text",
    settings: {},
    display_order: 1,
    value,
    people: null,
    change_state,
  };
}

function task(fields: FieldValue[]): Task {
  return {
    id: TASK_ID,
    display_id: "T-117",
    title: "Changed task",
    description: null,
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Intranet refresh" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 3,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 3,
    updated_by: ADA,
    custom_fields: fields,
  };
}

function routes(current: { task: Task }): Record<string, Handler> {
  return {
    [TASK]: () => json(current.task),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json(EMPTY_PAGE),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json(EMPTY_PAGE),
  };
}

function renderPage(me = CONTRIBUTOR) {
  return render(<TaskDetail taskId={TASK_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

// Runs the timers and the promise chains of the fake clock.
async function pass(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

function section() {
  return within(screen.getByRole("region", { name: "Fields" }));
}

function setVisibility(state: "hidden" | "visible") {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

const NOTES = "f_notes1";
const CODE = "f_code02";

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
});

afterEach(() => {
  vi.useRealTimers();
  cleanup();
  vi.unstubAllGlobals();
  setVisibility("visible");
  window.history.replaceState(null, "", "/");
});

// AC2: each active state shows the words of the field list next to the value. Set is disabled,
// and it names the note and the reason. A field without a change keeps its Set control
test.each([
  ["pending_dispatch", "Waiting for the worker"],
  ["dispatched", "Waiting for the worker"],
  ["running", "Applying the change"],
] as const)("a %s change shows %s and disables Set with a reason", async (state, words) => {
  stubApi(routes({ task: task([field("Notes", NOTES, "Old", state), field("Code", CODE, "A-1")]) }));
  renderPage();
  await pass(1);
  const note = section().getByRole("status");
  expect(note.textContent).toBe(words);
  expect(note.closest("dd")?.textContent).toContain("Old");
  const set = section().getByRole("button", { name: "Set Notes" });
  expect(set.getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(set);
  expect(screen.queryByRole("form", { name: "Set Notes" })).toBeNull();
  const described = (set.getAttribute("aria-describedby") ?? "").split(" ").map((id) => document.getElementById(id)?.textContent);
  expect(described).toEqual([words, FIELD_HELD]);
  const other = section().getByRole("button", { name: "Set Code" }) as HTMLButtonElement;
  expect(other.getAttribute("aria-describedby")).toBeNull();
  expect(other.getAttribute("aria-disabled")).toBeNull();
  expect(other.disabled).toBe(false);
});

// AC2: a reader without the write role sees the state words, with no reason and no Set control
test("a reader without the write role sees the state, with no reason", async () => {
  stubApi(routes({ task: task([field("Notes", NOTES, "Old", "running")]) }));
  renderPage(VIEWER);
  await pass(1);
  expect(section().getByRole("status").textContent).toBe("Applying the change");
  expect(section().queryByText(FIELD_HELD)).toBeNull();
  expect(section().queryByRole("button", { name: "Set Notes" })).toBeNull();
});

// AC3: the page reads again after 3 s, then with rising delays. When the change ends, the new
// value shows, the note goes and Set works again. Then no more reads come
test("the page reads again until the change ends, then shows the new value and stops", async () => {
  const current = { task: task([field("Notes", NOTES, "Old", "running")]) };
  const fetchMock = stubApi(routes(current));
  renderPage();
  await pass(1);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
  await pass(POLL_DELAYS_MS[0] - 1);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
  await pass(1);
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
  await pass(POLL_DELAYS_MS[1] - 1);
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
  current.task = task([field("Notes", NOTES, "New")]);
  await pass(1);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
  expect(section().queryByRole("status")).toBeNull();
  expect(section().getByText("New")).toBeTruthy();
  expect(section().getByRole("button", { name: "Set Notes" }).getAttribute("aria-disabled")).toBeNull();
  await pass(60_000);
  expect(callsTo(fetchMock, TASK)).toHaveLength(3);
});

// AC3: the delays rise to 12 s and stay there while the change runs
test("the delays back off to 12 s", async () => {
  const fetchMock = stubApi(routes({ task: task([field("Notes", NOTES, "Old", "dispatched")]) }));
  renderPage();
  await pass(1);
  let reads = 1;
  for (const delay of [...POLL_DELAYS_MS, 12000, 12000]) {
    await pass(delay - 1);
    expect(callsTo(fetchMock, TASK)).toHaveLength(reads);
    await pass(1);
    reads += 1;
    expect(callsTo(fetchMock, TASK)).toHaveLength(reads);
  }
  expect(POLL_DELAYS_MS.at(-1)).toBe(12000);
});

// AC3: no read while the page is hidden. Visible again: the reads start again at 3 s
test("a hidden page sends no read, and a visible page starts again", async () => {
  const fetchMock = stubApi(routes({ task: task([field("Notes", NOTES, "Old", "running")]) }));
  renderPage();
  await pass(1);
  setVisibility("hidden");
  await pass(60_000);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
  setVisibility("visible");
  await pass(POLL_DELAYS_MS[0]);
  expect(callsTo(fetchMock, TASK)).toHaveLength(2);
});

// AC3: a closed page sends no read
test("a closed page sends no read", async () => {
  const fetchMock = stubApi(routes({ task: task([field("Notes", NOTES, "Old", "running")]) }));
  const view = renderPage();
  await pass(1);
  view.unmount();
  await pass(60_000);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
});

// Adversarial: a task without an active change sends no timed read at all, also with a failed or
// done state from an older server
test("adversarial: no change, done and failed send no timed read", async () => {
  const fields = [
    field("Notes", NOTES, "Old"),
    field("Code", CODE, "A-1", "done"),
    field("Area", "f_area03", "B", "failed"),
  ];
  const fetchMock = stubApi(routes({ task: task(fields) }));
  renderPage();
  await pass(1);
  expect(section().queryByRole("status")).toBeNull();
  await pass(60_000);
  expect(callsTo(fetchMock, TASK)).toHaveLength(1);
});

// Adversarial: an editor that opened before the change keeps its draft, and Save is disabled
// while the change runs. The focus stays in the editor, so the note takes no focus
test("adversarial: an open editor keeps its draft and holds Save while the change runs", async () => {
  const current = { task: task([field("Notes", NOTES, "Old")]) };
  const fetchMock = stubApi(routes(current));
  renderPage();
  await pass(1);
  fireEvent.click(section().getByRole("button", { name: "Set Notes" }));
  const form = within(screen.getByRole("form", { name: "Set Notes" }));
  const input = form.getByRole("textbox") as HTMLInputElement;
  fireEvent.change(input, { target: { value: "Draft" } });
  input.focus();
  current.task = task([field("Notes", NOTES, "Old", "running")]);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await pass(1);
  expect(section().getByRole("status").textContent).toBe("Applying the change");
  expect(input.value).toBe("Draft");
  expect(document.activeElement).toBe(input);
  const save = form.getByRole("button", { name: "Save" });
  expect(save.getAttribute("aria-disabled")).toBe("true");
  expect(save.getAttribute("aria-describedby")).toBe("field-f_notes1-change field-f_notes1-held");
  fireEvent.submit(save.closest("form") as HTMLFormElement);
  await pass(1);
  expect(fetchMock.mock.calls.filter(([, init]) => init?.method === "PATCH")).toHaveLength(0);
});

// Adversarial (packet 105): Set has the focus when a read shows a change. Set stays focused and
// inactive, so the focus does not fall to the page body
test("adversarial: a focused Set keeps the focus when the change starts", async () => {
  const current = { task: task([field("Notes", NOTES, "Old")]) };
  stubApi(routes(current));
  renderPage();
  await pass(1);
  const set = section().getByRole("button", { name: "Set Notes" });
  set.focus();
  current.task = task([field("Notes", NOTES, "Old", "dispatched")]);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await pass(1);
  expect(section().getByRole("status").textContent).toBe("Waiting for the worker");
  expect(document.activeElement).toBe(set);
  expect(set.getAttribute("aria-disabled")).toBe("true");
});
