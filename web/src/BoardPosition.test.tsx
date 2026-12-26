// Packet 079 (I3-04): the KX-07 usable position (DEC-47.17, DEC-52.15 A) on both boards. Back to
// board restores the loaded pages and the scroll position from the session-bound memory store.
// The history state holds only a random key (DEC-29.5, AC-29 rule 10).
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board, TeamBoard } from "./Board";
import type { BoardTarget, TaskCard } from "./boardApi";
import {
  type BoardPosition,
  POSITION_LIMIT,
  PositionMemory,
  isPositionKey,
  newPositionKey,
} from "./boardPosition";
import { CONTRIBUTOR, PLATFORM, PROJECT_ID, board, callsTo, card, json, stubApi } from "./testSupport";

const KEY = "abcdefghijklmnopqrst";
const TEAM_ID = PLATFORM.id;
const TODO = Array.from({ length: 250 }, (_, index) => card(index + 1, "todo"));

function base(target: BoardTarget): string {
  return target.kind === "project"
    ? `/api/v1/projects/${PROJECT_ID}/board`
    : `/api/v1/teams/${TEAM_ID}/board`;
}

// The first page of 50 cards of a To Do column with 250 cards, as the board read answers it.
function firstPage(target: BoardTarget) {
  const answer = board(TODO.slice(0, 50), { todo: TODO.length }, { todo: "c-50" });
  return target.kind === "project"
    ? answer
    : { team: PLATFORM, columns: answer.columns, done_window: answer.done_window };
}

function columnPage(items: TaskCard[], next: string | null) {
  return { status: "todo", items, total: TODO.length, next_cursor: next, done_window: null };
}

const TARGETS: [string, BoardTarget][] = [
  ["project board", { kind: "project", id: PROJECT_ID }],
  ["team board", { kind: "team", id: TEAM_ID }],
];

function returnTo(target: BoardTarget, position = KEY) {
  const state =
    target.kind === "project"
      ? { projectId: PROJECT_ID, query: "", position }
      : { teamId: TEAM_ID, query: "", position };
  const path = target.kind === "project" ? `/projects/${PROJECT_ID}` : `/teams/${TEAM_ID}`;
  window.history.replaceState(state, "", path);
}

function renderTarget(target: BoardTarget, memory: PositionMemory, navigate = vi.fn()) {
  const props = { me: CONTRIBUTOR, navigate, onSignedOut: vi.fn(), positionMemory: memory };
  render(
    target.kind === "project" ? (
      <Board projectId={PROJECT_ID} {...props} />
    ) : (
      <TeamBoard teamId={TEAM_ID} {...props} />
    ),
  );
  return { navigate };
}

function stored(counts: BoardPosition["counts"], anchor: BoardPosition["anchor"], scroll = 300) {
  const memory = new PositionMemory();
  memory.save(KEY, { counts, anchor, scroll });
  return memory;
}

// jsdom has no layout. Each card is 100 px below the one before it, and the page scrolls.
let scrollTo: ReturnType<typeof vi.fn>;
beforeEach(() => {
  scrollTo = vi.fn();
  vi.stubGlobal("scrollTo", scrollTo);
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (this: HTMLElement) {
    const id = this.getAttribute("data-card-id");
    const index = id === null ? -1 : TODO.findIndex((item) => item.id === id);
    const top = index < 0 ? 0 : index * 100 - window.scrollY;
    return { top, bottom: top + 90, height: 90, left: 0, right: 0, width: 0, x: 0, y: top, toJSON: () => ({}) };
  });
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  window.history.replaceState(null, "", "/");
});

test("KX-07 usable position: the store keeps the 20 newest board visits", () => {
  const memory = new PositionMemory();
  const position = { counts: {}, anchor: null, scroll: 0 };
  const keys = Array.from({ length: POSITION_LIMIT + 1 }, () => newPositionKey());
  keys.forEach((key) => memory.save(key, position));
  expect(memory.size).toBe(POSITION_LIMIT);
  expect(memory.read(keys[0])).toBeNull();
  // A saved visit becomes the newest, so the next new visit removes the second oldest.
  memory.save(keys[1], position);
  memory.save(newPositionKey(), position);
  expect(memory.read(keys[1])).toEqual(position);
  expect(memory.read(keys[2])).toBeNull();
});

test("KX-07 usable position: the key is 20 random letters with no number", () => {
  const keys = new Set(Array.from({ length: 50 }, () => newPositionKey()));
  expect(keys.size).toBe(50);
  for (const key of keys) {
    expect(isPositionKey(key)).toBe(true);
  }
  for (const bad of ["", "ABCDEFGHIJKLMNOPQRST", "abc", `${KEY}a`, "abcdefghijklmnopqrs1", 20, null]) {
    expect(isPositionKey(bad)).toBe(false);
  }
});

test.each(TARGETS)(
  "KX-07 usable position: Back to the %s loads each column up to its count and scrolls to the anchor",
  async (_name, target) => {
    returnTo(target);
    const range = `GET ${base(target)}/columns/todo?done=recent&limit=120`;
    const fetchMock = stubApi({
      [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)),
      [range]: () => json(columnPage(TODO.slice(0, 120), "c-120")),
    });
    renderTarget(target, stored({ todo: 120, in_progress: 0 }, { id: TODO[99].id, top: 40 }));
    const todo = await screen.findByRole("region", { name: "To Do (250)" });
    await waitFor(() => expect(within(todo).getAllByRole("listitem")).toHaveLength(120));
    expect(callsTo(fetchMock, range)).toHaveLength(1);
    // The anchor card goes back to 40 px below the top of the viewport.
    await waitFor(() => expect(scrollTo).toHaveBeenCalledWith({ top: 9900 - 40, left: 0 }));
    expect(scrollTo).toHaveBeenCalledTimes(1);
  },
);

test.each(TARGETS)(
  "KX-07 usable position: a count above 200 on the %s reads 200 cards, then the next page",
  async (_name, target) => {
    returnTo(target);
    const first = `GET ${base(target)}/columns/todo?done=recent&limit=200`;
    const next = `GET ${base(target)}/columns/todo?done=recent&limit=40&cursor=c-200`;
    const fetchMock = stubApi({
      [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)),
      [first]: () => json(columnPage(TODO.slice(0, 200), "c-200")),
      [next]: () => json(columnPage(TODO.slice(200, 240), "c-240")),
    });
    renderTarget(target, stored({ todo: 240 }, null));
    const todo = await screen.findByRole("region", { name: "To Do (250)" });
    await waitFor(() => expect(within(todo).getAllByRole("listitem")).toHaveLength(240));
    expect([callsTo(fetchMock, first).length, callsTo(fetchMock, next).length]).toEqual([1, 1]);
    expect(scrollTo).toHaveBeenCalledWith({ top: 300, left: 0 });
  },
);

// Spec 065 section h: the column route requires limit >= 1. A saved count of 0, or a count within
// the first page, sends no column request, so no request has `limit=0`.
test.each(TARGETS)(
  "KX-07 usable position: a saved count of 0 on the %s sends no column request",
  async (_name, target) => {
    returnTo(target);
    const fetchMock = stubApi({ [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)) });
    renderTarget(target, stored({ todo: 0, in_progress: 0, blocked: 0, done: 0 }, null, 0));
    const todo = await screen.findByRole("region", { name: "To Do (250)" });
    expect(within(todo).getAllByRole("listitem")).toHaveLength(50);
    await waitFor(() => expect(scrollTo).toHaveBeenCalledWith({ top: 0, left: 0 }));
    const urls = fetchMock.mock.calls.map(([input]) => String(input));
    expect(urls.filter((url) => url.includes("/columns/"))).toEqual([]);
    expect(urls.some((url) => url.includes("limit=0"))).toBe(false);
  },
);

// Adversarial: the anchor card left the board, so the page goes to the stored offset.
test("KX-07 usable position: an anchor that left the board gives the stored offset", async () => {
  const target: BoardTarget = { kind: "project", id: PROJECT_ID };
  returnTo(target);
  stubApi({ [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)) });
  renderTarget(target, stored({ todo: 50 }, { id: card(999, "todo").id, top: 0 }, 1234));
  await screen.findByRole("region", { name: "To Do (250)" });
  await waitFor(() => expect(scrollTo).toHaveBeenCalledWith({ top: 1234, left: 0 }));
});

// AT-144.13 (KX-07, DEC-56.5, DEC-58.2): the team board case. The stored anchor card left the
// board, so Back to board scrolls to the stored offset of 1234 px, once. The stored loaded count
// is still restored.
test("AT-144.13: an anchor that left the team board gives the stored offset", async () => {
  const target: BoardTarget = { kind: "team", id: TEAM_ID };
  returnTo(target);
  const range = `GET ${base(target)}/columns/todo?done=recent&limit=120`;
  const fetchMock = stubApi({
    [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)),
    [range]: () => json(columnPage(TODO.slice(0, 120), "c-120")),
  });
  const gone = card(999, "todo").id;
  renderTarget(target, stored({ todo: 120 }, { id: gone, top: 40 }, 1234));
  const todo = await screen.findByRole("region", { name: "To Do (250)" });
  await waitFor(() => expect(within(todo).getAllByRole("listitem")).toHaveLength(120));
  expect(callsTo(fetchMock, range)).toHaveLength(1);
  expect(document.querySelector(`[data-card-id="${gone}"]`)).toBeNull();
  await waitFor(() => expect(scrollTo).toHaveBeenCalledWith({ top: 1234, left: 0 }));
  expect(scrollTo).toHaveBeenCalledTimes(1);
});

// Adversarial: a reload has an empty store, and a key that the store does not hold restores
// nothing. The board opens at the top with its first page.
test.each([
  ["an empty store", new PositionMemory(), KEY],
  ["a key of another visit", stored({ todo: 120 }, null), "zyxwvutsrqponmlkjihg"],
  ["a key that is no position key", stored({ todo: 120 }, null), "12345"],
])("KX-07 usable position: %s opens the board at the top", async (_name, memory, key) => {
  const target: BoardTarget = { kind: "team", id: TEAM_ID };
  returnTo(target, key);
  const fetchMock = stubApi({ [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)) });
  renderTarget(target, memory);
  const todo = await screen.findByRole("region", { name: "To Do (250)" });
  expect(within(todo).getAllByRole("listitem")).toHaveLength(50);
  expect(fetchMock.mock.calls.map(([input]) => String(input)).filter((url) => url.includes("/columns/"))).toEqual([]);
  expect(scrollTo).not.toHaveBeenCalled();
});

// Adversarial: a board opened without a return state (a new visit) ignores the store.
test("KX-07 usable position: a new visit with no return state restores nothing", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const target: BoardTarget = { kind: "project", id: PROJECT_ID };
  stubApi({ [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)) });
  renderTarget(target, stored({ todo: 120 }, null));
  const todo = await screen.findByRole("region", { name: "To Do (250)" });
  expect(within(todo).getAllByRole("listitem")).toHaveLength(50);
  expect(scrollTo).not.toHaveBeenCalled();
});

// DEC-29.5, AC-29 rule 10: opening a task stores the counts, the anchor and the offset in page
// memory. The history state holds the board ID, the query and the random key only.
test.each(TARGETS)(
  "KX-07 usable position: opening a task from the %s stores the position, not in the history state",
  async (_name, target) => {
    const path = target.kind === "project" ? `/projects/${PROJECT_ID}` : `/teams/${TEAM_ID}`;
    window.history.replaceState(null, "", path);
    const more = `GET ${base(target)}/columns/todo?done=recent&cursor=c-50`;
    stubApi({
      [`GET ${base(target)}?done=recent`]: () => json(firstPage(target)),
      [more]: () => json(columnPage(TODO.slice(50, 100), "c-100")),
    });
    const memory = new PositionMemory();
    const { navigate } = renderTarget(target, memory);
    fireEvent.click(await screen.findByRole("button", { name: "Load more in To Do" }));
    const todo = screen.getByRole("region", { name: "To Do (250)" });
    await waitFor(() => expect(within(todo).getAllByRole("listitem")).toHaveLength(100));
    Object.defineProperty(window, "scrollY", { value: 2000, configurable: true });
    fireEvent.click(within(todo).getByRole("link", { name: "Task 30" }));
    const state = navigate.mock.calls[0][1] as { position: string };
    expect(isPositionKey(state.position)).toBe(true);
    expect(Object.keys(window.history.state as object).sort()).toEqual(
      [target.kind === "project" ? "projectId" : "teamId", "position", "query"].sort(),
    );
    expect(JSON.stringify(window.history.state)).not.toMatch(/2000|100|Task/);
    expect(memory.read(state.position)).toEqual({
      counts: { todo: 100, in_progress: 0, blocked: 0, done: 0 },
      // Card 21 is the first card from 2000 px, at the top of the viewport.
      anchor: { id: TODO[20].id, top: 0 },
      scroll: 2000,
    });
    Object.defineProperty(window, "scrollY", { value: 0, configurable: true });
  },
);
