// Packet 100 AC5 and AC6: the custom field values on board cards (CF-06, KX-02, AC-24 rule 7,
// AT-56 display, AT-107 field part). A project board shows the fields of its `card_fields`, a
// team board its organisation fields. Values are plain text. A live column reload with the same
// card fields renders no unchanged card again (packet 091). A `view.refetch` removes the values
// at once.
import type * as cardModule from "./BoardCard";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { Board, TeamBoard } from "./Board";
import type { CardField, CardValue, TaskCard } from "./boardApi";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { CONTRIBUTOR, type Handler, PLATFORM, PROJECT_ID, board, callsTo, card, json, stubApi } from "./testSupport";

// Counts the renders of each card. The wrapper keeps the memo comparison of BoardCard.
const renders = new Map<string, number>();
// The card field lists that the cards got. One stable list keeps the memo of every card.
const fieldLists = new Set<unknown>();
vi.mock("./BoardCard", async (original) => {
  const actual = await original<typeof cardModule>();
  const { memo } = await import("react");
  const inner = (actual.BoardCard as unknown as { type: (props: never) => unknown }).type;
  const counted = memo(function Counted(props: { card: TaskCard; cardFields: unknown }) {
    fieldLists.add(props.cardFields);
    renders.set(props.card.display_id, (renders.get(props.card.display_id) ?? 0) + 1);
    return inner(props as never) as ReturnType<typeof actual.BoardCard>;
  });
  return { ...actual, BoardCard: counted };
});

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project-board:${PROJECT_ID}`;
const column = (status: string) => `GET /api/v1/projects/${PROJECT_ID}/board/columns/${status}?done=recent&limit=50`;
const SECRET = "Card value 5521";

function cardField(key: string, label: string, type = "text", settings: Record<string, unknown> = {}): CardField {
  return { field_id: `id-${key}`, key, tier: "organisation", label, type, settings, display_order: 0 };
}

const CODE = cardField("f_code01", "Code");
const LEVEL = cardField("f_levl01", "Level", "single_select", {
  options: [{ id: "o1", label: "High", colour: "red", order: 0 }],
});
const OWNERS = cardField("f_ownr01", "Owners", "person", { cardinality: "multiple" });

function withValues(base: TaskCard, values: CardValue[]): TaskCard {
  return { ...base, card_values: values };
}

function value(key: string, stored: unknown, people: CardValue["people"] = null): CardValue {
  return { key, value: stored, people };
}

let clients: LiveClient[] = [];

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  renders.clear();
  fieldLists.clear();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function cardOf(display: string): HTMLElement {
  const element = screen.getByText(display).closest("li");
  if (element === null) {
    throw new Error(`no card ${display}`);
  }
  return element;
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
  render(
    <LiveContext.Provider value={client}>
      <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </LiveContext.Provider>,
  );
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  server.accept();
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(TOPIC) };
}

// AC5 (CF-06, KX-02, CF-08, CF-11, AT-56 display): each card shows the filled values of the board's
// card fields with their labels, in their order. An empty value and a key that the board does not
// show are absent. A suspended person shows as inactive. A value is text, never HTML.
test("AT-56: a project board card shows its card field values", async () => {
  const one = withValues(card(1, "todo"), [
    value(CODE.key, "<i>B-17</i>"),
    value(LEVEL.key, "o1"),
    value(OWNERS.key, ["u1", "u2"], [
      { id: "u1", name: "Ada Lovelace", active: true },
      { id: "u2", name: "Grace Hopper", active: false },
    ]),
    value("f_other1", "Hidden value"),
  ]);
  const two = withValues(card(2, "todo"), [value(CODE.key, null), value(LEVEL.key, null), value(OWNERS.key, null, [])]);
  stubApi({ [BOARD]: () => json({ ...board([one, two]), card_fields: [CODE, LEVEL, OWNERS] }) });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByText("T-1");
  const first = within(cardOf("T-1"));
  const terms = first.getAllByRole("term").map((term) => term.textContent);
  expect(terms).toEqual(["Code", "Level", "Owners"]);
  expect(first.getByText("<i>B-17</i>")).toBeTruthy();
  expect(cardOf("T-1").querySelector("i")).toBeNull();
  expect(first.getByText("High")).toBeTruthy();
  expect(first.getByText("Ada Lovelace, Grace Hopper (inactive)")).toBeTruthy();
  expect(cardOf("T-1").textContent).not.toContain("Hidden value");
  expect(cardOf("T-2").querySelector(".card-fields")).toBeNull();
});

// AC5 (AC-24 rule 7, KX-02): a team board card shows the organisation fields of the team board
// answer. The answer never holds a project field, and the card shows only what the answer lists.
test("AT-56: a team board card shows the organisation card fields", async () => {
  const teamCard = { ...withValues(card(3, "todo"), [value(CODE.key, "T-code")]), project: null };
  const { columns, done_window } = board([teamCard]);
  stubApi({
    [`GET /api/v1/teams/${PLATFORM.id}/board?done=recent`]: () =>
      json({ team: PLATFORM, columns, done_window, card_fields: [CODE] }),
    [`GET /api/v1/teams/${PLATFORM.id}/board/projects`]: () => json({ items: [] }),
  });
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}`);
  render(<TeamBoard teamId={PLATFORM.id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByText("T-3");
  expect(within(cardOf("T-3")).getByText("T-code")).toBeTruthy();
  expect(within(cardOf("T-3")).getByText("Code")).toBeTruthy();
});

// AC5 (packet 091 paint speed): a live column answer with equal card fields, as a new list,
// renders no unchanged card again. The card fields keep one list object.
test("a live column reload with the same card fields renders no unchanged card again", async () => {
  const todo = [1, 2].map((n) => withValues(card(n, "todo"), [value(CODE.key, `V${n}`)]));
  const other = withValues(card(5, "in_progress"), [value(CODE.key, "V5")]);
  const fetchMock = stubApi({
    [BOARD]: answers({ ...board([...todo, other]), card_fields: [CODE] }),
    [column("todo")]: answers({
      status: "todo",
      items: structuredClone(todo),
      total: 2,
      next_cursor: null,
      done_window: null,
      card_fields: [structuredClone(CODE)],
    }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  const before = [...fieldLists];
  expect(before).toHaveLength(1);
  renders.clear();
  fieldLists.clear();
  server.last.frame({ type: "column.changed", sub, column: "todo", change: "order" });
  await waitFor(() => expect(callsTo(fetchMock, column("todo"))).toHaveLength(1));
  await screen.findByText("Live");
  const base = renders.get("T-5") ?? 0;
  expect(renders.get("T-1") ?? 0).toBe(base);
  expect(renders.get("T-2") ?? 0).toBe(base);
  expect([...fieldLists].every((list) => list === before[0])).toBe(true);
});

// AC5 (packet 102, spec 065 section f): a card field change reaches the board as `column.changed
// {fields}`. The column pages carry the new card fields, and the cards show the new field.
test("a card field change shows the new field after the column refetch", async () => {
  const one = withValues(card(1, "todo"), []);
  const shown = withValues(card(1, "todo"), [value(CODE.key, "Now shown")]);
  const fetchMock = stubApi({
    [BOARD]: answers({ ...board([one]), card_fields: [] }),
    [column("todo")]: answers({
      status: "todo",
      items: [shown],
      total: 1,
      next_cursor: null,
      done_window: null,
      card_fields: [CODE],
    }),
    [column("in_progress")]: answers({ status: "in_progress", items: [], total: 0, next_cursor: null, done_window: null, card_fields: [CODE] }),
    [column("blocked")]: answers({ status: "blocked", items: [], total: 0, next_cursor: null, done_window: null, card_fields: [CODE] }),
    [column("done")]: answers({ status: "done", items: [], total: 0, next_cursor: null, done_window: null, card_fields: [CODE] }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  expect(cardOf("T-1").querySelector(".card-fields")).toBeNull();
  for (const status of ["todo", "in_progress", "blocked", "done"]) {
    server.last.frame({ type: "column.changed", sub, column: status, change: "fields" });
  }
  await waitFor(() => expect(within(cardOf("T-1")).getByText("Now shown")).toBeTruthy());
});

// AC6 (AT-107 field part, AC-29 rules 3 and 4): a `view.refetch` after a field retirement removes
// the card values at once. The reload shows only what the server returns.
test("AT-107: view.refetch removes the card values before the reload answers", async () => {
  const before = withValues(card(1, "todo"), [value(CODE.key, SECRET)]);
  const after = withValues(card(1, "todo"), []);
  const fetchMock = stubApi({
    [BOARD]: answers({ ...board([before]), card_fields: [CODE] }, { ...board([before]), card_fields: [CODE] }, {
      ...board([after]),
      card_fields: [],
    }),
  });
  const { server, sub } = await liveBoard(fetchMock);
  expect(document.body.textContent).toContain(SECRET);
  server.last.frame({ type: "view.refetch", sub });
  expect(document.body.textContent).not.toContain(SECRET);
  await screen.findByText("T-1");
  expect(document.body.textContent).not.toContain(SECRET);
});
