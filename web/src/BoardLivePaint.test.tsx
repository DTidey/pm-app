// Packet 091: the fast paint of a live board change. A live column answer keeps the shown object
// of every equal card, the memoised cards render again only when their data or flags change, and
// the stable card handlers act on the cards of the last render.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board } from "./Board";
import type { TaskCard } from "./boardApi";
import * as cardModule from "./BoardCard";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import {
  CONTRIBUTOR,
  type Handler,
  PROJECT_ID,
  bodyOf,
  board,
  callsTo,
  card,
  deferred,
  json,
  stubApi,
} from "./testSupport";
import { keepEqual } from "./useBoard";

// Counts the renders of each card. The wrapper keeps the memo comparison of BoardCard.
const renders = new Map<string, number>();
vi.mock("./BoardCard", async (original) => {
  const actual = await original<typeof cardModule>();
  const { memo } = await import("react");
  const inner = (actual.BoardCard as unknown as { type: (props: never) => unknown }).type;
  const counted = memo(function Counted(props: { card: TaskCard }) {
    renders.set(props.card.display_id, (renders.get(props.card.display_id) ?? 0) + 1);
    return inner(props as never) as ReturnType<typeof actual.BoardCard>;
  });
  return { ...actual, BoardCard: counted };
});

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project-board:${PROJECT_ID}`;
const column = (status: string) =>
  `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent&limit=50`;

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  renders.clear();
  vi.unstubAllGlobals();
});

function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function page(cards: TaskCard[], status: string) {
  return { status, items: cards, total: cards.length, next_cursor: null, done_window: null };
}

async function liveBoard(fetchMock: ReturnType<typeof stubApi>) {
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
  const navigate = vi.fn();
  render(
    <LiveContext.Provider value={client}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={navigate} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(TOPIC), navigate };
}

function titles(name: RegExp): string[] {
  return within(screen.getByRole("region", { name }))
    .queryAllByText(/^T-\d+$/)
    .map((element) => element.textContent ?? "");
}

function reorderFrame(server: FakeServer, sub: string) {
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
}

test("an equal card of a column answer keeps the shown object", () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const kept = keepEqual([one, two], [card(2, "todo"), card(1, "todo")]);
  expect(kept[0]).toBe(two);
  expect(kept[1]).toBe(one);
});

// Adversarial: a changed revision, title or assignee list is a new card, never the old object
test.each([
  ["revision", { workflow_revision: 2 }],
  ["title", { title: "Renamed" }],
  ["assignees", { assignees: [{ id: "u-1", name: "Una" }] }],
])("a card with a changed %s replaces the shown object", (_, change) => {
  const one = card(1, "todo");
  const next = { ...card(1, "todo"), ...change };
  const kept = keepEqual([one], [next]);
  expect(kept[0]).toBe(next);
  expect(kept[0]).not.toBe(one);
});

// Adversarial: the answer decides the order and the set of cards. A card that the answer does not
// hold goes, and a new card comes in.
test("the answer decides the order and the cards", () => {
  const [one, two, three] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
  const kept = keepEqual([one, two], [three, one]);
  expect(kept.map((each) => each.display_id)).toEqual(["T-3", "T-1"]);
  expect(kept[1]).toBe(one);
});

test("a live reorder renders the moved cards again, not the unchanged cards", async () => {
  const todo = [1, 2, 3, 4].map((n) => card(n, "todo"));
  const other = card(5, "in_progress");
  const reordered = [todo[3], todo[0], todo[1], todo[2]];
  const fetchMock = stubApi({
    [BOARD]: answers(board([...todo, other])),
    [column("todo")]: answers(page(reordered, "todo")),
  });
  const { server, sub } = await liveBoard(fetchMock);
  renders.clear();
  reorderFrame(server, sub);
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-4", "T-1", "T-2", "T-3"]));
  await screen.findByText("Live");
  // The held flags render every card the same number of times. The answer adds a render only
  // for the cards whose position flags changed: T-4 (now first), T-1 (no longer first) and T-3
  // (now last). T-2 and the In Progress card render only for the held flags.
  const base = renders.get("T-5") ?? 0;
  expect(renders.get("T-2") ?? 0).toBe(base);
  expect(renders.get("T-4") ?? 0).toBeGreaterThan(base);
  expect(renders.get("T-1") ?? 0).toBeGreaterThan(base);
  expect(renders.get("T-3") ?? 0).toBeGreaterThan(base);
});

// Adversarial: the stable handler of a card that did not render again acts on the cards of the
// last render. After the live reorder, T-2 is third: Up places it between T-4 and T-1.
test("a reorder action after a live reorder uses the new neighbours", async () => {
  const todo = [1, 2, 3, 4].map((n) => card(n, "todo"));
  const reordered = [todo[3], todo[0], todo[1], todo[2]];
  const reorder = `POST /api/v1/tasks/${todo[1].id}/reorder`;
  const fetchMock = stubApi({
    [BOARD]: answers(board(todo), board(reordered)),
    [column("todo")]: answers(page(reordered, "todo")),
    [reorder]: () => json({}),
  });
  const { server, sub } = await liveBoard(fetchMock);
  reorderFrame(server, sub);
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-4", "T-1", "T-2", "T-3"]));
  await screen.findByText("Live");
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Move T-2 up" }).getAttribute("aria-disabled")).toBeNull(),
  );
  fireEvent.click(screen.getByRole("button", { name: "Move T-2 up" }));
  await waitFor(() => expect(callsTo(fetchMock, reorder)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, reorder)[0])).toEqual({
    board: "project",
    column: "todo",
    before_id: todo[3].id,
    after_id: todo[0].id,
  });
});

// Adversarial: a card title link opens the task with the return state of the last render, also
// when the card itself did not render again.
test("a title link after a live reorder opens the task with the board return state", async () => {
  const todo = [1, 2, 3].map((n) => card(n, "todo"));
  const fetchMock = stubApi({
    [BOARD]: answers(board(todo)),
    [column("todo")]: answers(page([todo[2], todo[0], todo[1]], "todo")),
  });
  const { server, sub, navigate } = await liveBoard(fetchMock);
  reorderFrame(server, sub);
  await waitFor(() => expect(titles(/^To Do/)).toEqual(["T-3", "T-1", "T-2"]));
  await act(async () => {
    fireEvent.click(screen.getByRole("link", { name: "Task 1" }));
  });
  expect(navigate).toHaveBeenCalledTimes(1);
  const [path, state] = navigate.mock.calls[0] as [string, { projectId: string }];
  expect(path).toBe(`/tasks/${todo[0].id}`);
  expect(state.projectId).toBe(PROJECT_ID);
});

// The timing cases below run outside act. React renders a default or a transition update only in
// a later task of its scheduler. These cases await microtasks only, so a change that shows in the
// DOM has rendered at once (flushSync). jsdom cannot show a held render that is already in
// progress, because a render of a few cards takes no time slice. The Chromium benchmark of the
// log covers that part.
async function microtasks(count = 50): Promise<void> {
  for (let index = 0; index < count; index += 1) {
    await Promise.resolve();
  }
}

// The frame and the end of the 300 ms window, outside act. The live unit starts, and the held
// render waits in the scheduler.
async function startReload(server: FakeServer, sub: string, frame: Record<string, unknown>) {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  server.last.onmessage?.(new MessageEvent("message", { data: JSON.stringify({ sub, ...frame }) }));
  vi.advanceTimersByTime(300);
  vi.useRealTimers();
  await microtasks();
}

const refresh = () => screen.getByRole("button", { name: "Refresh" });

// AC4: before the transition shows `aria-disabled`, a control looks active, so its action is
// not lost. It queues after the live reload, as an action in the 300 ms window does.
test("a click during a live reload before the held render runs after the reload", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const held = deferred();
  const move = `POST /api/v1/tasks/${two.id}/move`;
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two])),
    [column("todo")]: () => held.promise,
    [move]: () => json({ ...two, status: "blocked", workflow_revision: 2 }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  const button = () =>
    within(screen.getByRole("group", { name: "Move T-2 to" })).getByRole("button", { name: "Blocked" });
  await startReload(server, sub, { type: "column.changed", column: "todo", change: "order" });
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  expect(button().getAttribute("aria-disabled")).toBeNull();
  fireEvent.click(button());
  await act(async () => new Promise((resolve) => setTimeout(resolve, 20)));
  expect(callsTo(fetchMock, move)).toHaveLength(0);
  held.resolve(json(page([one, two], "todo")));
  await waitFor(() => expect(callsTo(fetchMock, move)).toHaveLength(1));
});

// AC5 (spec behaviours 3 and 4): the column answer shows before the held render commits.
test("a live column answer shows before the held render", async () => {
  const todo = [1, 2, 3].map((n) => card(n, "todo"));
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board(todo)),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  await startReload(server, sub, { type: "column.changed", column: "todo", change: "order" });
  expect(callsTo(fetchMock, column("todo"))).toHaveLength(1);
  expect(refresh().getAttribute("aria-disabled")).toBeNull();
  held.resolve(json(page([todo[2], todo[0], todo[1]], "todo")));
  await microtasks();
  expect(titles(/^To Do/)).toEqual(["T-3", "T-1", "T-2"]);
  expect(refresh().getAttribute("aria-disabled")).toBeNull();
  await waitFor(() => expect(refresh().getAttribute("aria-disabled")).toBeNull());
});

// AC6 (round 2, AC-29): a column read that the API denies removes the cards at once, while the
// held render still waits.
test("a denied live column reload removes the cards before the held render", async () => {
  const todo = [1, 2].map((n) => card(n, "todo"));
  const held = deferred();
  const fetchMock = stubApi({
    [BOARD]: answers(board(todo)),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  await startReload(server, sub, { type: "column.changed", column: "todo", change: "order" });
  expect(refresh().getAttribute("aria-disabled")).toBeNull();
  held.resolve(json({ type: "not_found" }, 404));
  await microtasks();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText("T-2")).toBeNull();
  expect(screen.getByRole("alert").textContent).toBe("This project was not found.");
});

// AC6 (round 2, AC-29 rules 2-4): `subscription.closed` removes the cards at once, while the
// held render of a live reload still waits.
test("a purge during a live reload removes the cards before the held render", async () => {
  const todo = [1, 2].map((n) => card(n, "todo"));
  const held = deferred();
  const reload = deferred();
  let reads = 0;
  const fetchMock = stubApi({
    [BOARD]: () => (++reads <= 2 ? json(board(todo)) : reload.promise),
    [column("todo")]: () => held.promise,
  });
  const { server, sub } = await liveBoard(fetchMock);
  await startReload(server, sub, { type: "column.changed", column: "todo", change: "order" });
  expect(refresh().getAttribute("aria-disabled")).toBeNull();
  server.last.onmessage?.(
    new MessageEvent("message", { data: JSON.stringify({ type: "subscription.closed", sub, reason: "access" }) }),
  );
  expect(screen.queryByText("T-1")).toBeNull();
  expect(screen.queryByText("T-2")).toBeNull();
  expect(screen.getByRole("status").textContent).toBe("The board is loading again.");
  held.resolve(json(page(todo, "todo")));
  reload.resolve(json({ type: "not_found" }, 404));
  await screen.findByText("This project was not found.");
  expect(screen.queryByText("T-1")).toBeNull();
});
