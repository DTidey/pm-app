// Packet 080 (DEC-50.7, DEC-50.21 row 2): the AT-136 pending and saved feedback cases (KX-07,
// UX-01 C). Each write holds its answer, reads the screen while it is held, then reads it again
// after the answer.
//
// The board shows no pending indicator for Move to, a drop or a reorder: it only disables the
// controls (Board.tsx, BoardColumn.tsx, ReorderControls.tsx). The UX-01 checklist (C) asks every
// write action to show its pending state. The `test.fails` tests below record this. Each has a
// passing twin with the same setup, so the setup itself is known to work. When the board shows a
// pending indicator, the `test.fails` tests fail, and the mark must go.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import { CARD_DRAG_TYPE } from "./boardDrag";
import type { ColumnPage, TaskCard } from "./boardApi";
import type { TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { CONTRIBUTOR, PLATFORM, PROJECT_ID, board, card, deferred, json, settle, stubApi } from "./testSupport";

const BOARD_PATH = `/api/v1/projects/${PROJECT_ID}/board`;
const BOARD = `GET ${BOARD_PATH}?done=recent`;
const RELOAD_TODO = `GET ${BOARD_PATH}/columns/todo?done=recent&limit=50`;
const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;
const [T1, T2, T3] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
const P1 = card(11, "in_progress");

const TASK_ID = "0190c000-0000-7000-8000-000000000012";
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const PATCH = `PATCH /api/v1/tasks/${TASK_ID}`;

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// Answers in order. The last answer repeats.
function answers(...bodies: unknown[]) {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function renderBoard() {
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function cardItem(displayId: string): HTMLElement {
  const item = screen.getByText(displayId).closest("li");
  if (item === null) {
    throw new Error(`no card ${displayId}`);
  }
  return item;
}

const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

function drop(source: string, target: HTMLElement) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
}

function moveButton(displayId: string, state: string): HTMLButtonElement {
  return within(screen.getByRole("group", { name: `Move ${displayId} to` })).getByRole("button", {
    name: state,
  }) as HTMLButtonElement;
}

function page(items: TaskCard[]): ColumnPage {
  return { status: "todo", items, total: items.length, next_cursor: null, done_window: null };
}

// The text of every status region of the board. The connection indicator is plain text, not a
// status region, so it is not in this list.
function statusTexts(): string[] {
  return screen.getAllByRole("status").map((element) => element.textContent ?? "");
}

// A visible pending indicator: a busy marker, a progress element, or a status text while the
// answer is held. Disabled controls alone are not an indicator (run record, AT-136.2).
function pendingIndicators(): string[] {
  const busy = Array.from(document.querySelectorAll('[aria-busy="true"]')).map(() => "aria-busy");
  const progress = screen.queryAllByRole("progressbar").map(() => "progressbar");
  return [...busy, ...progress, ...statusTexts().filter((text) => text.trim() !== "")];
}

type BoardWrite = {
  name: string;
  routes: (held: Promise<Response>) => Record<string, () => Response | Promise<Response>>;
  act: () => void;
  answer: Response;
  saved: string;
};

const MOVED: TaskCard = { ...T1, status: "blocked", workflow_revision: 2 };
const DROPPED: TaskCard = { ...T1, status: "in_progress", workflow_revision: 2 };

const WRITES: BoardWrite[] = [
  {
    name: "Move to",
    routes: (held) => ({ [BOARD]: answers(board([T1]), board([MOVED])), [moveKey(T1)]: () => held }),
    act: () => fireEvent.click(moveButton("T-1", "Blocked")),
    answer: json(MOVED),
    saved: "T-1 moved to Blocked.",
  },
  {
    name: "a drag drop",
    routes: (held) => ({
      [BOARD]: answers(board([T1, T2, P1]), board([T2, P1, DROPPED])),
      [moveKey(T1)]: () => held,
    }),
    act: () => drop("T-1", cardItem("T-11")),
    answer: json(DROPPED),
    saved: "T-1 moved to In Progress.",
  },
  {
    name: "a reorder",
    routes: (held) => ({
      [BOARD]: answers(board([T1, T2, T3])),
      [reorderKey(T3)]: () => held,
      [RELOAD_TODO]: answers(page([T3, T1, T2])),
    }),
    act: () => fireEvent.click(screen.getByRole("button", { name: "Move T-3 to top" })),
    answer: json(T3),
    saved: "T-3 moved to the top.",
  },
];

const [MOVE, DROP, REORDER] = WRITES;

async function startHeld(write: BoardWrite) {
  const held = deferred();
  stubApi(write.routes(held.promise));
  renderBoard();
  await screen.findByText("T-1");
  write.act();
  await settle();
  return held;
}

// AT-136.16 (Move to), AT-136.21 (drag drop), AT-136.25 (reorder): the saved message is absent
// while the answer is held, and shows only after the answer.
test.each([
  ["AT-136.16", MOVE.name, MOVE],
  ["AT-136.21", DROP.name, DROP],
  ["AT-136.25", REORDER.name, REORDER],
])("%s: the saved message of %s shows only after the server answers", async (_id, _name, write) => {
  const held = await startHeld(write);
  expect(screen.queryByText(write.saved)).toBeNull();
  expect(statusTexts().every((text) => text === "")).toBe(true);
  await act(async () => {
    held.resolve(write.answer);
  });
  await waitFor(() => expect(statusTexts()).toContain(write.saved));
});

// AT-136.2 (Move to), AT-136.20 (drag drop), AT-136.24 (reorder): expected to fail on the built
// board, which shows no pending indicator (see the file comment).
test.fails.each([
  ["AT-136.2", MOVE.name, MOVE],
  ["AT-136.20", DROP.name, DROP],
  ["AT-136.24", REORDER.name, REORDER],
])("%s: a visible pending indicator shows on the board while %s waits", async (_id, _name, write) => {
  const held = await startHeld(write);
  try {
    expect(pendingIndicators()).not.toEqual([]);
  } finally {
    await act(async () => {
      held.resolve(write.answer);
    });
  }
});

// AT-136.3 (board writes): expected to fail for the same reason. The failure alert must replace
// a pending indicator, and the board shows none before the alert.
test.fails("AT-136.3: a failed Move to replaces the pending indicator with the failure state", async () => {
  const held = await startHeld(MOVE);
  const before = pendingIndicators();
  await act(async () => {
    held.resolve(json({ type: "forbidden", status: 403 }, 403));
  });
  expect((await screen.findByRole("alert")).textContent).toBe(
    "You cannot move this task. The board is reloaded.",
  );
  expect(before).not.toEqual([]);
  expect(pendingIndicators().filter((text) => before.includes(text))).toEqual([]);
});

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

function stubTask(taskAnswers: () => Response, patch: () => Promise<Response>) {
  return stubApi({
    [TASK]: taskAnswers,
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: answers({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: answers({
      items: [ADA],
      total: 1,
      next_cursor: null,
    }),
    "GET /api/v1/teams?limit=200": answers({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: answers({
      team: PLATFORM,
      detach: false,
      destinations: [],
      total: 0,
    }),
    [PATCH]: patch,
  });
}

async function saveHeld(taskAnswers: () => Response) {
  const held = deferred();
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  stubTask(taskAnswers, () => held.promise);
  render(<TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Mine" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await within(form).findByText("Saving.")).toBeTruthy();
  return { held, form };
}

test("AT-136.13: the task-detail form shows Saved. only after the server answers", async () => {
  const { held } = await saveHeld(answers(task(), task({ title: "Mine", detail_revision: 2 })));
  await settle();
  expect(screen.queryByText("Saved.")).toBeNull();
  await act(async () => {
    held.resolve(json(task({ title: "Mine", detail_revision: 2 })));
  });
  expect(await screen.findByText("Saved.")).toBeTruthy();
  expect(screen.queryByText("Saving.")).toBeNull();
});

const THEIRS = task({ title: "Theirs", description: "Their text", detail_revision: 2 });

// AT-136.28 and AT-136.3 (task detail): a failed Save replaces Saving. with the failure state,
// for a denial and for a conflict. Saved. never shows.
test.each([
  [403, () => json({ type: "forbidden" }, 403), "You cannot edit this task."],
  [
    409,
    () => json({ type: "revision_conflict", title: "x", status: 409, current: THEIRS }, 409),
    /This task changed while you edited it\./,
  ],
])(
  "AT-136.28, AT-136.3: a task-detail Save answered with %i replaces Saving. with the failure",
  async (_status, failure, message) => {
    const { held, form } = await saveHeld(answers(task(), THEIRS));
    await act(async () => {
      held.resolve(failure());
    });
    const alert = await within(form).findByRole("alert");
    expect(alert.textContent).toMatch(message);
    expect(screen.queryByText("Saving.")).toBeNull();
    expect(screen.queryByText("Saved.")).toBeNull();
    expect(within(form).getByLabelText("Title")).toHaveProperty("value", "Mine");
  },
);
