// Packet 105 (spec 063 items 1, 3, 4 and 5, KX-09, KX-07, RT-03): the focus target of each action
// that removes or replaces the focused control, the focus of a control during its own write, the
// new announcement of each live change and the current values after a Save conflict.
//
// jsdom keeps the focus on a disabled button, so the write checks read aria-disabled and the
// native property. The browser checks are in e2e/tests/manual-m1-focus.spec.ts and the other
// packet 063 focus cases.
import {
  act,
  cleanup,
  fireEvent,
  getConfig,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import type { TaskCard } from "./boardApi";
import { ProjectList } from "./ProjectList";
import type { TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { TaskEditForm } from "./TaskEditForm";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  board,
  card,
  deferred,
  json,
  pressEnter,
  stubApi,
  stubViewport,
  taskFormRoutes,
} from "./testSupport";

const BOARD_PATH = `/api/v1/projects/${PROJECT_ID}/board`;
const BOARD = `GET ${BOARD_PATH}?done=recent`;
const TODO_RELOAD = `GET ${BOARD_PATH}/columns/todo?done=recent&limit=50`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;
const [T1, T2, T3] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderBoard() {
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function moveButton(displayId: string, state: string): HTMLButtonElement {
  return within(screen.getByRole("group", { name: `Move ${displayId} to` })).getByRole("button", {
    name: state,
  }) as HTMLButtonElement;
}

function titleLink(displayId: string): HTMLElement {
  const item = screen.getByText(displayId).closest("li");
  const link = item?.querySelector<HTMLElement>(".card-title a");
  if (link == null) {
    throw new Error(`no title link of ${displayId}`);
  }
  return link;
}

// Item 1: the focused Move to button stays focusable during its write, and the focus then goes to
// the title link of the moved card in its new column (item 3).
test("a Move to by keyboard keeps the focus during the write, then gives it to the moved card", async () => {
  const moved = { ...T1, status: "blocked" as const, workflow_revision: 2 };
  const held = deferred();
  let cards = [T1, T2];
  stubApi({ [BOARD]: () => json(board(cards)), [moveKey(T1)]: () => held.promise });
  renderBoard();
  await screen.findByText("T-1");
  const button = moveButton("T-1", "Blocked");
  pressEnter(button);
  expect(button.disabled).toBe(false);
  expect(button.getAttribute("aria-disabled")).toBe("true");
  expect(document.activeElement).toBe(button);
  cards = [moved, T2];
  await act(async () => {
    held.resolve(json(moved));
  });
  await screen.findByText("T-1 moved to Blocked.");
  await waitFor(() => expect(document.activeElement).toBe(titleLink("T-1")));
  expect(within(screen.getByRole("region", { name: /^Blocked/ })).getByText("T-1")).toBeTruthy();
});

// Item 3 on the narrow view: the new column is not shown, so the column selector gets the focus.
test("a Move to on the narrow view gives the focus to the column selector", async () => {
  stubViewport(true);
  const moved = { ...T1, status: "done" as const, workflow_revision: 2 };
  let cards = [T1, T2];
  stubApi({ [BOARD]: () => json(board(cards)), [moveKey(T1)]: () => json(moved) });
  renderBoard();
  await screen.findByText("T-1");
  cards = [moved, T2];
  pressEnter(moveButton("T-1", "Done"));
  await screen.findByText(/^T-1 moved to Done\./);
  await waitFor(() => expect(document.activeElement?.id).toBe("board-column-choice"));
});

// Packet 119: presses Enter on a control in the microtask after the commit that shows `text`.
// React runs the effects of a commit outside an event in a later task, so a key press can come
// first. The commit of the board answer is outside act, as a fetch answer in the browser is.
function pressInCommitOf(text: string, control: () => HTMLElement): Promise<void> {
  const act = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean };
  return getConfig().asyncWrapper(
    () =>
      new Promise<void>((resolve) => {
        const observer = new MutationObserver(() => {
          if (screen.queryByText(text) === null) {
            return;
          }
          observer.disconnect();
          act.IS_REACT_ACT_ENVIRONMENT = true;
          try {
            pressEnter(control());
          } finally {
            act.IS_REACT_ACT_ENVIRONMENT = false;
          }
          resolve();
        });
        observer.observe(document.body, { childList: true, subtree: true, characterData: true });
      }),
  );
}

// Packet 119 (items 1 and 3): the effect of the commit before the key press runs late, with the
// idle state of that render. The focus still goes to the moved card, or to the column selector.
test.each([
  ["wide", false, "blocked", "Blocked", () => titleLink("T-1")],
  ["narrow", true, "done", "Done", () => document.getElementById("board-column-choice")],
] as const)(
  "a Move to pressed before the effects of the board answer still moves the focus (%s)",
  async (_view, narrow, status, label, target) => {
    stubViewport(narrow);
    const moved = { ...T1, status, workflow_revision: 2 };
    const held = deferred();
    let cards = [T1, T2];
    stubApi({ [BOARD]: () => json(board(cards)), [moveKey(T1)]: () => held.promise });
    renderBoard();
    let button: HTMLButtonElement | null = null;
    await pressInCommitOf("T-1", () => (button = moveButton("T-1", label)));
    expect(document.activeElement).toBe(button);
    await waitFor(() => expect(button?.getAttribute("aria-disabled")).toBe("true"));
    expect(document.activeElement).toBe(button);
    cards = [moved, T2];
    await act(async () => {
      held.resolve(json(moved));
    });
    await screen.findByText(new RegExp(`^T-1 moved to ${label}\\.`));
    await waitFor(() => expect(document.activeElement).toBe(target()));
    expect(target()).not.toBeNull();
  },
);

// Item 1: a keyboard reorder keeps the focus on the same button after the card moved.
test("a keyboard reorder keeps the focus on its button after the card moved", async () => {
  stubApi({
    [BOARD]: () => json(board([T1, T2, T3])),
    [reorderKey(T3)]: () => json(T3),
    [TODO_RELOAD]: () => json({ status: "todo", items: [T3, T1, T2], total: 3, next_cursor: null, done_window: null }),
  });
  renderBoard();
  await screen.findByText("T-3");
  const button = screen.getByRole("button", { name: "Move T-3 to top" });
  pressEnter(button);
  await screen.findByText("T-3 moved to the top.");
  expect(document.activeElement).toBe(button);
  // The card is first now, so the button is inactive for its position, and still focusable.
  await waitFor(() => expect(button.getAttribute("aria-disabled")).toBe("true"));
  expect((button as HTMLButtonElement).disabled).toBe(false);
});

// Adversarial: focus that the user moved to another control during the write stays there.
test("focus that the user moved during a Move to stays where the user put it", async () => {
  const moved = { ...T1, status: "blocked" as const, workflow_revision: 2 };
  const held = deferred();
  let cards = [T1, T2];
  stubApi({ [BOARD]: () => json(board(cards)), [moveKey(T1)]: () => held.promise });
  renderBoard();
  await screen.findByText("T-1");
  pressEnter(moveButton("T-1", "Blocked"));
  const toggle = screen.getByRole("button", { name: "Show filters" });
  toggle.focus();
  cards = [moved, T2];
  await act(async () => {
    held.resolve(json(moved));
  });
  await screen.findByText("T-1 moved to Blocked.");
  expect(document.activeElement).toBe(toggle);
});

// Adversarial: a drop by pointer starts with no card button focused, so no focus move follows.
test("a Move to started with no focused card button moves no focus", async () => {
  const moved = { ...T1, status: "blocked" as const, workflow_revision: 2 };
  let cards = [T1, T2];
  stubApi({ [BOARD]: () => json(board(cards)), [moveKey(T1)]: () => json(moved) });
  renderBoard();
  await screen.findByText("T-1");
  cards = [moved, T2];
  fireEvent.click(moveButton("T-1", "Blocked")); // a click in jsdom does not focus the button
  await screen.findByText("T-1 moved to Blocked.");
  expect(document.activeElement).toBe(document.body);
});

// Item 3: Clear filters removes its own button, so the filter toggle gets the focus.
test("Clear filters gives the focus to the filter toggle", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?assignment=me`);
  stubApi({ [`${BOARD}&assignment=me`]: () => json(board([T1])), [BOARD]: () => json(board([T1, T2])) });
  renderBoard();
  await screen.findByText("T-1");
  pressEnter(screen.getByRole("button", { name: "Clear filters" }));
  await screen.findByText("T-2");
  expect(screen.queryByRole("button", { name: "Clear filters" })).toBeNull();
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Show filters" }));
});

// Item 1 (round 4 of spec 063): the pending create keeps the focus on Create, and Create task gets
// it back after the create (KX-09).
test("the Create button of the task form keeps the focus while the create runs", async () => {
  const held = deferred();
  stubApi({
    [BOARD]: () => json(board([T1])),
    ...taskFormRoutes(),
    "GET /api/v1/teams?limit=200": () => json({ items: [{ ...PLATFORM, retired: false, description: null }] }),
    "POST /api/v1/tasks": () => held.promise,
  });
  renderBoard();
  await screen.findByText("T-1");
  pressEnter(screen.getByRole("button", { name: "Create task" }));
  const form = screen.getByRole("form", { name: "Create task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "New" } });
  await waitFor(() =>
    expect((within(form).getByLabelText("Responsible team") as HTMLSelectElement).value).toBe(PLATFORM.id),
  );
  const create = within(form).getByRole("button", { name: "Create" }) as HTMLButtonElement;
  await waitFor(() => expect(create.disabled).toBe(false));
  pressEnter(create);
  expect(create.disabled).toBe(false);
  expect(create.getAttribute("aria-disabled")).toBe("true");
  expect(document.activeElement).toBe(create);
  await act(async () => {
    held.resolve(json({ display_id: "T-4", status: "todo" }, 201));
  });
  await screen.findByText("Task T-4 created.");
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create task" })));
});

const LIST = "GET /api/v1/projects?limit=200";
const CREATED = {
  id: PROJECT_ID,
  display_id: "P-9",
  name: "Launch",
  lifecycle_status: "planned",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
};

// Item 3: Create project gives the focus to Name. Create keeps it during the write, and Create
// project gets it back after the create and after Cancel.
test("the project form takes the focus, and Create project gets it back", async () => {
  const held = deferred();
  stubApi({ [LIST]: () => json({ items: [], total: 0, next_cursor: null }), "POST /api/v1/projects": () => held.promise });
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  pressEnter(await screen.findByRole("button", { name: "Create project" }));
  expect(document.activeElement).toBe(screen.getByLabelText("Name"));
  pressEnter(screen.getByRole("button", { name: "Cancel" }));
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create project" }));
  pressEnter(screen.getByRole("button", { name: "Create project" }));
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Launch" } });
  const create = screen.getByRole("button", { name: "Create" }) as HTMLButtonElement;
  pressEnter(create);
  expect(create.disabled).toBe(false);
  expect(document.activeElement).toBe(create);
  await act(async () => {
    held.resolve(json(CREATED, 201));
  });
  await screen.findByText("Project P-9 created: Launch");
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Create project" }));
});

const TASK_ID = "0190c000-0000-7000-8000-000000000012";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-12",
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

// Answers in order. The last answer repeats.
function answers(...bodies: unknown[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function renderTask(taskAnswers: () => Response, patch: () => Response | Promise<Response>) {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  stubApi({
    [TASK]: taskAnswers,
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: answers({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: answers({ items: [ADA], total: 1, next_cursor: null }),
    "GET /api/v1/teams?limit=200": answers({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: answers({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    [PATCH]: patch,
  });
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

// Item 3: Edit gives the focus to Title. Save keeps it during the write (item 1), and Edit gets it
// back when the editor closes. Cancel also gives it back to Edit.
test("Edit focuses Title, and Edit gets the focus back after Save and after Cancel", async () => {
  const held = deferred();
  renderTask(answers(task(), task({ title: "Mine", detail_revision: 2 })), () => held.promise);
  pressEnter(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  expect(document.activeElement).toBe(within(form).getByLabelText("Title"));
  pressEnter(within(form).getByRole("button", { name: "Cancel" }));
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Edit" }));
  pressEnter(screen.getByRole("button", { name: "Edit" }));
  const again = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(again).getByLabelText("Title"), { target: { value: "Mine" } });
  const save = within(again).getByRole("button", { name: "Save" }) as HTMLButtonElement;
  pressEnter(save);
  expect(await within(again).findByText("Saving.")).toBeTruthy();
  expect(save.disabled).toBe(false);
  expect(document.activeElement).toBe(save);
  await act(async () => {
    held.resolve(json(task({ title: "Mine", detail_revision: 2 })));
  });
  await screen.findByText("Saved.");
  expect(document.activeElement).toBe(screen.getByRole("button", { name: "Edit" }));
});

// Item 5: after a 409 the form lists the current title next to the kept draft. Save keeps the focus.
test("a Save conflict keeps the draft and lists the current title in the form", async () => {
  const theirs = task({ title: "Theirs", detail_revision: 2, change_revision: 4, updated_by: BEA });
  renderTask(answers(task(), theirs), () =>
    json({ type: "revision_conflict", title: "x", status: 409, current: theirs }, 409),
  );
  pressEnter(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  const save = within(form).getByRole("button", { name: "Save" });
  pressEnter(save);
  expect((await within(form).findByRole("alert")).textContent).toMatch(/The current values are shown\./);
  await screen.findByRole("heading", { level: 2, name: "Theirs (T-12)" });
  const current = within(form).getByLabelText("Current values");
  expect(within(current).getByText("Current title").nextSibling?.textContent).toBe("Theirs");
  expect(within(current).queryByText("Current description")).toBeNull();
  expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Mine");
  expect(document.activeElement).toBe(save);
});

// Adversarial for item 5: the next Save clears the list of the earlier conflict.
test("the next Save clears the current values of an earlier conflict", async () => {
  const theirs = task({ title: "Theirs", detail_revision: 2, change_revision: 4, updated_by: BEA });
  const held = deferred();
  let patches = 0;
  renderTask(answers(task(), theirs), () =>
    ++patches === 1 ? json({ type: "revision_conflict", status: 409, current: theirs }, 409) : held.promise,
  );
  pressEnter(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  pressEnter(within(form).getByRole("button", { name: "Save" }));
  await within(form).findByLabelText("Current values");
  pressEnter(within(form).getByRole("button", { name: "Save" }));
  await within(form).findByText("Saving.");
  expect(within(form).queryByLabelText("Current values")).toBeNull();
  await act(async () => {
    held.resolve(json(task({ title: "Mine", detail_revision: 3, change_revision: 5 })));
  });
  await screen.findByText("Saved.");
});

// Item 4: each live change of another user puts a new node in the status region, also when the
// text stays the same, so a screen reader announces it again. The focus stays in the field.
test("a second change of the same user gives a new node in the status region", async () => {
  const base = task();
  const props = {
    busy: false,
    csrfToken: () => "token",
    request: () => Promise.resolve(null),
    write: () => Promise.resolve(null),
    onDone: vi.fn(),
    onCancel: vi.fn(),
  };
  const view = render(<TaskEditForm task={base} {...props} />);
  const title = screen.getByLabelText("Title");
  title.focus();
  const region = () => screen.getAllByRole("status").at(-1) as HTMLElement;
  expect(region().textContent).toBe("");
  view.rerender(<TaskEditForm task={task({ status: "done", change_revision: 4, updated_by: BEA })} {...props} />);
  const first = region().firstElementChild;
  expect(region().textContent).toBe("Changed by Bea Builder.");
  view.rerender(
    <TaskEditForm task={task({ status: "done", title: "Renamed", change_revision: 5, updated_by: BEA })} {...props} />,
  );
  expect(region().textContent).toBe("Changed by Bea Builder.");
  expect(region().firstElementChild).not.toBe(first);
  expect(first?.isConnected).toBe(false);
  expect(document.activeElement).toBe(title);
  // Adversarial: a reload with the same change revision adds no node, so it announces nothing
  const second = region().firstElementChild;
  view.rerender(
    <TaskEditForm task={task({ status: "done", title: "Renamed", change_revision: 5, updated_by: BEA })} {...props} />,
  );
  expect(region().firstElementChild).toBe(second);
});

