// Packet 105 (KX-07, UX-01, AT-136.2, AT-136.3, AT-136.20, AT-136.24): the pending state of a card
// write on the project board and on the team board. While Move to, a drop or a reorder waits for
// its answer, the card is busy (aria-busy) and shows the Saving. chip. The saved notice or the
// failure alert replaces it. The pending state is no saved confirmation, so no status region
// holds text before the answer.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board, TeamBoard } from "./Board";
import { CARD_DRAG_TYPE } from "./boardDrag";
import type { TaskCard } from "./boardApi";
import {
  CONTRIBUTOR,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  json,
  settle,
  stubApi,
} from "./testSupport";

const WEBSITE = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };

interface Kind {
  name: string;
  path: string;
  base: string;
  card: (n: number, status: TaskCard["status"]) => TaskCard;
  body: (cards: TaskCard[]) => unknown;
  render: () => void;
}

const PROJECT: Kind = {
  name: "project",
  path: `/projects/${PROJECT_ID}`,
  base: `/api/v1/projects/${PROJECT_ID}/board`,
  card: (n, status) => card(n, status),
  body: (cards) => board(cards),
  render: () =>
    render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />),
};

const TEAM: Kind = {
  name: "team",
  path: `/teams/${PLATFORM.id}`,
  base: `/api/v1/teams/${PLATFORM.id}/board`,
  card: (n, status) => ({ ...card(n, status), project: WEBSITE }),
  body: (cards) => {
    const { columns, done_window } = board(cards);
    return { team: PLATFORM, columns, done_window };
  },
  render: () =>
    render(<TeamBoard teamId={PLATFORM.id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />),
};

const KINDS: [string, Kind][] = [
  ["project", PROJECT],
  ["team", TEAM],
];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const moveKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/move`;
const reorderKey = (c: TaskCard) => `POST /api/v1/tasks/${c.id}/reorder`;
const boardKey = (kind: Kind) => `GET ${kind.base}?done=recent`;
const todoKey = (kind: Kind) => `GET ${kind.base}/columns/todo?done=recent&limit=50`;

function cardItem(displayId: string): HTMLElement {
  const item = screen.getByText(displayId).closest("li");
  if (item === null) {
    throw new Error(`no card ${displayId}`);
  }
  return item;
}

function moveButton(displayId: string, state: string): HTMLButtonElement {
  return within(screen.getByRole("group", { name: `Move ${displayId} to` })).getByRole("button", {
    name: state,
  }) as HTMLButtonElement;
}

const dataTransfer = () => ({ setData: vi.fn(), effectAllowed: "", types: [CARD_DRAG_TYPE] });

function drop(source: string, target: HTMLElement) {
  fireEvent.dragStart(cardItem(source), { dataTransfer: dataTransfer() });
  fireEvent.dragOver(target, { dataTransfer: dataTransfer() });
  fireEvent.drop(target, { dataTransfer: dataTransfer() });
}

// The pending state of one card: its busy marker and its visible chip.
function pendingOf(displayId: string): { busy: boolean; chip: string | null } {
  const item = cardItem(displayId);
  return {
    busy: item.getAttribute("aria-busy") === "true",
    chip: item.querySelector(".card-pending")?.textContent ?? null,
  };
}

const PENDING = { busy: true, chip: "Saving." };
const IDLE = { busy: false, chip: null };

function statusTexts(): string[] {
  return screen.getAllByRole("status").map((element) => element.textContent ?? "");
}

async function start(kind: Kind, routes: Record<string, () => Response | Promise<Response>>) {
  window.history.replaceState(null, "", kind.path);
  const fetchMock = stubApi(routes);
  kind.render();
  await screen.findByText("T-1");
  return fetchMock;
}

test.each(KINDS)(
  "%s board: Move to shows Saving. on the card while it waits, and the saved notice replaces it",
  async (_name, kind) => {
    const [t1, t2] = [kind.card(1, "todo"), kind.card(2, "todo")];
    const moved = { ...t1, status: "blocked" as const, workflow_revision: 2 };
    const held = deferred();
    let cards = [t1, t2];
    await start(kind, {
      [boardKey(kind)]: () => json(kind.body(cards)),
      [moveKey(t1)]: () => held.promise,
    });
    fireEvent.click(moveButton("T-1", "Blocked"));
    expect(pendingOf("T-1")).toEqual(PENDING);
    // Adversarial: only the card of the write is pending, and no status region confirms it yet
    expect(pendingOf("T-2")).toEqual(IDLE);
    expect(statusTexts().every((text) => text === "")).toBe(true);
    cards = [moved, t2];
    await act(async () => {
      held.resolve(json(moved));
    });
    await waitFor(() => expect(statusTexts()).toContain("T-1 moved to Blocked."));
    expect(pendingOf("T-1")).toEqual(IDLE);
    expect(screen.queryByText("Saving.")).toBeNull();
  },
);

test.each(KINDS)(
  "%s board: a drop shows Saving. while it waits, and the 409 alert replaces it",
  async (_name, kind) => {
    const [t1, p1] = [kind.card(1, "todo"), kind.card(11, "in_progress")];
    const held = deferred();
    await start(kind, {
      [boardKey(kind)]: () => json(kind.body([t1, p1])),
      [moveKey(t1)]: () => held.promise,
    });
    drop("T-1", cardItem("T-11"));
    expect(pendingOf("T-1")).toEqual(PENDING);
    await act(async () => {
      held.resolve(json({ type: "revision_conflict", status: 409 }, 409));
    });
    expect((await screen.findByRole("alert")).textContent).toBe("This task changed. The board is reloaded.");
    expect(pendingOf("T-1")).toEqual(IDLE);
  },
);

test.each(KINDS)(
  "%s board: a keyboard reorder shows Saving. while it waits, and the 403 alert replaces it",
  async (_name, kind) => {
    const [t1, t2] = [kind.card(1, "todo"), kind.card(2, "todo")];
    const held = deferred();
    const todo = { status: "todo", items: [t1, t2], total: 2, next_cursor: null, done_window: null };
    await start(kind, {
      [boardKey(kind)]: () => json(kind.body([t1, t2])),
      [reorderKey(t2)]: () => held.promise,
      [todoKey(kind)]: () => json(todo),
    });
    fireEvent.click(screen.getByRole("button", { name: "Move T-2 to top" }));
    expect(pendingOf("T-2")).toEqual(PENDING);
    await act(async () => {
      held.resolve(json({ type: "forbidden", status: 403 }, 403));
    });
    expect((await screen.findByRole("alert")).textContent).toBe(
      "You cannot reorder this task. The column is reloaded.",
    );
    expect(pendingOf("T-2")).toEqual(IDLE);
  },
);

// Adversarial: a network failure (the fetch rejects) also ends the pending state with its alert.
test.each(KINDS)("%s board: a Move to that fails on the network ends the pending state", async (_name, kind) => {
  const t1 = kind.card(1, "todo");
  const held = deferred();
  await start(kind, {
    [boardKey(kind)]: () => json(kind.body([t1])),
    [moveKey(t1)]: () => held.promise,
  });
  fireEvent.click(moveButton("T-1", "Done"));
  expect(pendingOf("T-1")).toEqual(PENDING);
  await act(async () => {
    held.reject(new TypeError("Failed to fetch"));
  });
  expect((await screen.findByRole("alert")).textContent).toBe("The move failed. The board is reloaded.");
  expect(pendingOf("T-1")).toEqual(IDLE);
});

// Adversarial: during a write, the controls of every card are inactive (aria-disabled), not
// disabled. A press on another card sends nothing and starts no second pending state.
test.each(KINDS)("%s board: a press on an inactive control during the write sends nothing", async (_name, kind) => {
  const [t1, t2] = [kind.card(1, "todo"), kind.card(2, "todo")];
  const held = deferred();
  const fetchMock = await start(kind, {
    [boardKey(kind)]: () => json(kind.body([t1, t2])),
    [moveKey(t1)]: () => held.promise,
  });
  fireEvent.click(moveButton("T-1", "Done"));
  const other = moveButton("T-2", "Done");
  expect(other.disabled).toBe(false);
  expect(other.getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(other);
  fireEvent.click(screen.getByRole("button", { name: "Move T-2 up" }));
  await settle();
  expect(callsTo(fetchMock, moveKey(t2))).toHaveLength(0);
  expect(callsTo(fetchMock, reorderKey(t2))).toHaveLength(0);
  expect(pendingOf("T-2")).toEqual(IDLE);
  await act(async () => {
    held.resolve(json({ type: "forbidden", status: 403 }, 403));
  });
  await screen.findByRole("alert");
});
