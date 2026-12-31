// Packet 096 AC1 to AC5, AC8, AC9 and AC11: the board select mode, the bulk Dialog, the card flag
// and the filter value (BK-01, BK-02, DEC-52.8, DEC-52.9, ON-02, ON-03).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board, TeamBoard } from "./Board";
import type { TaskCard } from "./boardApi";
import type { BulkItem, BulkResult } from "./bulkApi";
import { LiveClient } from "./live";
import type * as LinkModule from "./Link";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { taskPath } from "./route";
import {
  CONTRIBUTOR,
  DATA,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  json,
  stubApi,
} from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const PEOPLE = `GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`;
const TEAMS = "GET /api/v1/teams?limit=200";
const PREVIEW = "POST /api/v1/tasks/bulk/preview";
const WRITE = "POST /api/v1/tasks/bulk";
const ADA = { id: "0190d000-0000-7000-8000-00000000000a", name: "Ada Lovelace" };
const BEA = { id: "0190d000-0000-7000-8000-00000000000b", name: "Bea Builder" };
const CHOICES = {
  [PEOPLE]: () => json({ items: [ADA, BEA], total: 2, next_cursor: null }),
  [TEAMS]: () => json({ items: [{ ...PLATFORM, retired: false }, { ...DATA, retired: false }] }),
};

let clients: LiveClient[] = [];

// The renders of the card title links, by task path (AC11).
const linkRenders = new Map<string, number>();
vi.mock("./Link", async (original) => {
  const actual = await original<typeof LinkModule>();
  function CountedLink(props: Parameters<typeof actual.Link>[0]) {
    linkRenders.set(props.to, (linkRenders.get(props.to) ?? 0) + 1);
    return actual.Link(props);
  }
  return { ...actual, Link: CountedLink };
});

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function answers(...bodies: unknown[]): Handler {
  let index = 0;
  return () => json(bodies[Math.min(index++, bodies.length - 1)]);
}

function renderBoard(me: Me = CONTRIBUTOR) {
  const onSignedOut = vi.fn<() => void>();
  render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={onSignedOut} />);
  return { onSignedOut };
}

function item(task: TaskCard, extra: Partial<BulkItem> = {}): BulkItem {
  return {
    task_id: task.id,
    display_id: task.display_id,
    change_revision: 7,
    changed: true,
    team: DATA,
    assignees: [],
    ...extra,
  };
}

function result(items: BulkItem[], action: BulkResult["action"] = "change_team"): BulkResult {
  return { action, count: items.length, changed_count: items.filter((i) => i.changed).length, items };
}

async function selectMode() {
  fireEvent.click(await screen.findByRole("button", { name: "Select" }));
  return screen.getByRole("region", { name: "Selection" });
}

function pick(displayId: string) {
  fireEvent.click(screen.getByRole("checkbox", { name: `Select ${displayId}` }));
}

async function chooseTeam(bar: HTMLElement, name: string) {
  fireEvent.change(within(bar).getByLabelText("Action"), { target: { value: "change_team" } });
  const select = within(bar).getByLabelText("New team");
  await within(bar).findByRole("option", { name });
  const option = within(bar).getByRole("option", { name }) as HTMLOptionElement;
  fireEvent.change(select, { target: { value: option.value } });
}

test("bk01 select mode on the project board: a labelled checkbox on each card and a bar with the count", async () => {
  stubApi({ [BOARD]: () => json(board([card(1, "todo"), card(2, "blocked")])), ...CHOICES });
  renderBoard();
  await screen.findByText("T-1");
  expect(screen.queryByRole("checkbox")).toBeNull();
  const bar = await selectMode();
  expect(screen.getByRole("button", { name: "Select" }).getAttribute("aria-pressed")).toBe("true");
  expect(screen.getAllByRole("checkbox")).toHaveLength(2);
  pick("T-2");
  expect(within(bar).getByText("1 selected")).toBeTruthy();
  expect((screen.getByRole("checkbox", { name: "Select T-2" }) as HTMLInputElement).checked).toBe(true);
  expect(within(bar).getByRole("option", { name: "Replace assignee" })).toBeTruthy();
  expect(within(bar).getByRole("option", { name: "Change team" })).toBeTruthy();
});

test("bk01 a viewer has no select control", async () => {
  stubApi({ [BOARD]: () => json(board([card(1, "todo")])) });
  renderBoard(VIEWER);
  await screen.findByText("T-1");
  expect(screen.queryByRole("button", { name: "Select" })).toBeNull();
  expect(screen.queryByRole("checkbox")).toBeNull();
});

test("bk01 the selection holds at most 100 cards, and leaving select mode clears it", async () => {
  const cards = Array.from({ length: 101 }, (_, n) => card(n + 1, "todo"));
  stubApi({ [BOARD]: () => json(board(cards)), ...CHOICES });
  renderBoard();
  await screen.findByText("T-101");
  const bar = await selectMode();
  for (let n = 1; n <= 100; n += 1) {
    pick(`T-${n}`);
  }
  expect(within(bar).getByText(/^100 selected\. At most 100 tasks can be selected\.$/)).toBeTruthy();
  const last = screen.getByRole("checkbox", { name: "Select T-101" }) as HTMLInputElement;
  expect(last.disabled).toBe(true);
  expect((screen.getByRole("checkbox", { name: "Select T-1" }) as HTMLInputElement).disabled).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "Select" }));
  expect(screen.queryByRole("region", { name: "Selection" })).toBeNull();
  const again = await selectMode();
  expect(within(again).getByText("0 selected")).toBeTruthy();
}, 30_000); // 100 clicks: more than the 5 s default under host load

test("bk01 a reload without a selected card removes it from the selection with a notice", async () => {
  const [one, two, three] = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
  stubApi({ [BOARD]: answers(board([one, two, three]), board([one])), ...CHOICES });
  renderBoard();
  await screen.findByText("T-3");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  pick("T-3");
  // The bar reads its choices through the board queue first.
  await waitFor(() =>
    expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(false),
  );
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(screen.queryByText("T-3")).toBeNull());
  expect(within(bar).getByText("1 selected")).toBeTruthy();
  expect(
    within(bar).getByText("2 selected tasks are no longer shown. They left the selection."),
  ).toBeTruthy();
});

// Review round 4: the cap of 100 counts the loaded selected cards. A reload that removes a selected
// card frees its place.
test("bk01 a reload without a selected card frees its place under the cap", async () => {
  const cards = Array.from({ length: 101 }, (_, n) => card(n + 1, "todo"));
  stubApi({ [BOARD]: answers(board(cards), board(cards.slice(1))), ...CHOICES });
  renderBoard();
  await screen.findByText("T-101");
  const bar = await selectMode();
  for (let n = 1; n <= 100; n += 1) {
    pick(`T-${n}`);
  }
  expect((screen.getByRole("checkbox", { name: "Select T-101" }) as HTMLInputElement).disabled).toBe(true);
  await waitFor(() =>
    expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(false),
  );
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(screen.queryByText("T-1")).toBeNull());
  expect(within(bar).getByText("99 selected")).toBeTruthy();
  const last = screen.getByRole("checkbox", { name: "Select T-101" }) as HTMLInputElement;
  expect(last.disabled).toBe(false);
  pick("T-101");
  expect(within(bar).getByText(/^100 selected\. At most 100/)).toBeTruthy();
}, 30_000);

test("bk02 preview then confirm sends the selected IDs and the preview revisions", async () => {
  const [one, two] = [card(1, "todo"), card(2, "in_progress")];
  const preview = result([item(one, { change_revision: 4 }), item(two, { change_revision: 9 })]);
  const written = result([item(one, { change_revision: 5 }), item(two, { change_revision: 10 })]);
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two]), board([{ ...one, team: DATA }, { ...two, team: DATA }])),
    [PREVIEW]: () => json(preview),
    [WRITE]: () => json(written),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-2");
  const bar = await selectMode();
  pick("T-2");
  pick("T-1");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog");
  expect(within(dialog).getByText("2 selected. 2 will change.")).toBeTruthy();
  expect(within(dialog).getByText("T-1: team becomes Data")).toBeTruthy();
  // BK-01: board order, IDs only, never a filter
  expect(bodyOf(callsTo(fetchMock, PREVIEW)[0])).toEqual({
    action: "change_team",
    team_id: DATA.id,
    task_ids: [one.id, two.id],
  });
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(bodyOf(callsTo(fetchMock, WRITE)[0])).toEqual({
    action: "change_team",
    team_id: DATA.id,
    task_ids: [one.id, two.id],
    change_revisions: [4, 9],
  });
  await screen.findByText("2 of 2 selected tasks changed.");
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  expect(within(bar).getByText("0 selected")).toBeTruthy();
});

// AT-141.23 (BK-01, DEC-56.2): the setup of AT-141.20, two selected cards and Change team to
// Data. After Preview, the dialog shows the action as its title and accessible name. A
// replacement preview shows its own action, so the title follows the action of the preview.
test("AT-141.23: the confirmation dialog shows the action", async () => {
  const [one, two] = [card(1, "todo"), card(2, "in_progress")];
  stubApi({
    [BOARD]: () => json(board([{ ...one, assignees: [ADA] }, two])),
    [PREVIEW]: answers(result([item(one), item(two)]), result([item(one, { assignees: [BEA] })], "replace_assignee")),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-2");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog", { name: "Change team" });
  expect(within(dialog).getByRole("heading", { name: "Change team" })).toBeTruthy();
  expect(within(dialog).getByText("2 selected. 2 will change.")).toBeTruthy();
  expect(within(dialog).queryByText("Replace assignee")).toBeNull();
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  pick("T-2");
  fireEvent.change(within(bar).getByLabelText("Action"), { target: { value: "replace_assignee" } });
  fireEvent.change(within(bar).getByLabelText("Person to remove"), { target: { value: ADA.id } });
  await within(bar).findByRole("option", { name: "Bea Builder" });
  fireEvent.change(within(bar).getByLabelText("Person to add"), { target: { value: BEA.id } });
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const replace = await screen.findByRole("dialog", { name: "Replace assignee" });
  expect(within(replace).queryByText("Change team")).toBeNull();
});

test("bk02 cancel closes the dialog and sends no write", async () => {
  const one = card(1, "todo");
  const fetchMock = stubApi({
    [BOARD]: () => json(board([{ ...one, assignees: [ADA] }])),
    [PREVIEW]: () => json(result([item(one, { assignees: [BEA] })], "replace_assignee")),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  fireEvent.change(within(bar).getByLabelText("Person to remove"), { target: { value: ADA.id } });
  await within(bar).findByRole("option", { name: "Bea Builder" });
  fireEvent.change(within(bar).getByLabelText("Person to add"), { target: { value: BEA.id } });
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog");
  expect(within(dialog).getByText("T-1: assignees become Bea Builder")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, PREVIEW)[0])).toEqual({
    action: "replace_assignee",
    remove_user_id: ADA.id,
    add_user_id: BEA.id,
    task_ids: [one.id],
  });
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(callsTo(fetchMock, WRITE)).toHaveLength(0);
  expect(within(bar).getByText("1 selected")).toBeTruthy();
});

test("bk02 a stale batch names the changed task and disables Confirm", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  const stale = { type: "bulk_stale", title: "t", status: 409, items: [{ position: 1, reason: "stale" }] };
  const fetchMock = stubApi({
    [BOARD]: () => json(board([one, two])),
    [PREVIEW]: () => json(result([item(one), item(two)])),
    [WRITE]: () => json(stale, 409),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-2");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog");
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  const alert = await within(dialog).findByRole("alert");
  expect(alert.textContent).toBe(
    "Changed after the preview: T-2. Nothing changed. Cancel, then preview again.",
  );
  expect((within(dialog).getByRole("button", { name: "Confirm" }) as HTMLButtonElement).disabled).toBe(true);
  expect(callsTo(fetchMock, WRITE)).toHaveLength(1);
});

test("bk02 a rejected preview counts a not_found item and never names it", async () => {
  const cards = [card(1, "todo"), card(2, "todo"), card(3, "todo")];
  const rejected = {
    type: "bulk_rejected",
    title: "t",
    status: 422,
    items: [
      { position: 0, reason: "not_found" },
      { position: 2, reason: "denied" },
    ],
  };
  stubApi({ [BOARD]: () => json(board(cards)), [PREVIEW]: () => json(rejected, 422), ...CHOICES });
  renderBoard();
  await screen.findByText("T-3");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  pick("T-3");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const alert = await within(bar).findByRole("alert");
  expect(alert.textContent).toBe("You cannot change T-3. 1 selected task is not available. Nothing changed.");
  expect(alert.textContent).not.toContain("T-1");
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("bk02 an unavailable team has its own message", async () => {
  const one = card(1, "todo");
  stubApi({
    [BOARD]: () => json(board([one])),
    [PREVIEW]: () => json({ type: "invalid_reference", title: "t", status: 422 }, 422),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  expect((await within(bar).findByRole("alert")).textContent).toBe(
    "The team or the person is not available. Nothing changed.",
  );
});

test("bk01 select mode on the team board changes the team of the selected card", async () => {
  window.history.replaceState(null, "", `/teams/${PLATFORM.id}`);
  const one = { ...card(1, "todo"), project: null };
  const base = `/api/v1/teams/${PLATFORM.id}/board`;
  const teamBoard = (cards: TaskCard[]) => {
    const { columns, done_window } = board(cards);
    return { team: PLATFORM, columns, done_window };
  };
  const fetchMock = stubApi({
    [`GET ${base}?done=recent`]: answers(teamBoard([one]), teamBoard([])),
    [`GET ${base}/people?limit=200`]: () => json({ items: [ADA], total: 1, next_cursor: null }),
    [PREVIEW]: () => json(result([item(one)])),
    [WRITE]: () => json(result([item(one, { change_revision: 8 })])),
    [TEAMS]: CHOICES[TEAMS],
  });
  render(<TeamBoard teamId={PLATFORM.id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Confirm" }));
  await screen.findByText("1 of 1 selected tasks changed.");
  expect(bodyOf(callsTo(fetchMock, WRITE)[0])).toMatchObject({ change_revisions: [7] });
  await waitFor(() => expect(screen.queryByText("T-1")).toBeNull());
});

test("on03 the card shows the handover flag", async () => {
  stubApi({
    [BOARD]: () => json(board([{ ...card(1, "todo"), needs_active_assignee: true }, card(2, "todo")])),
  });
  renderBoard();
  await screen.findByText("T-2");
  const flagged = screen.getByText("T-1").closest("li") as HTMLElement;
  expect(within(flagged).getByText("Needs an active assignee")).toBeTruthy();
  const other = screen.getByText("T-2").closest("li") as HTMLElement;
  expect(within(other).queryByText("Needs an active assignee")).toBeNull();
});

test("on02 the filter value goes to the API and to the address", async () => {
  const filtered = `${BOARD}&assignment=needs_active`;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([card(1, "todo"), card(2, "todo")])),
    [filtered]: () => json(board([{ ...card(2, "todo"), needs_active_assignee: true }])),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  const select = await screen.findByDisplayValue("Anyone");
  fireEvent.change(select, { target: { value: "needs_active" } });
  await waitFor(() => expect(callsTo(fetchMock, filtered)).toHaveLength(1));
  await waitFor(() => expect(screen.queryByText("T-1")).toBeNull());
  expect(window.location.search).toBe("?assignment=needs_active");
  expect(document.querySelector(".filter-summary")?.textContent).toBe(
    "Filters: needs an active assignee.",
  );
});

test("bk01 a live purge clears the selection and closes the dialog", async () => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  stubApi({
    [BOARD]: answers(board([one, two]), board([one, two]), board([two])),
    [PREVIEW]: () => json(result([item(one)])),
    ...CHOICES,
  });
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
  await screen.findByText("T-2");
  server.accept();
  await screen.findByText("Live");
  const sub = server.last.subOf(`project-board:${PROJECT_ID}`);
  const bar = await selectMode();
  pick("T-1");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  await screen.findByRole("dialog");
  act(() => server.last.frame({ type: "view.refetch", sub }));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.queryByText("T-1")).toBeNull();
  await screen.findByText("T-2");
  const after = screen.getByRole("region", { name: "Selection" });
  expect(within(after).getByText("0 selected")).toBeTruthy();
  expect(within(after).getByText("The selection was cleared.")).toBeTruthy();
});

// AC11 (packet 091 paint speed): BoardCard is memoised, so a selection change renders only the
// toggled card. The title Link is not memoised: it renders each time its card renders. Without
// `memo` on BoardCard, every card renders again and this case fails.
test("bk01 a selection change renders only the cards whose flags changed", async () => {
  const cards = Array.from({ length: 5 }, (_, n) => card(n + 1, "todo"));
  stubApi({ [BOARD]: () => json(board(cards)), ...CHOICES });
  renderBoard();
  await screen.findByText("T-5");
  await selectMode();
  await waitFor(() =>
    expect((screen.getByRole("button", { name: "Refresh" }) as HTMLButtonElement).disabled).toBe(false),
  );
  linkRenders.clear();
  pick("T-2");
  expect((screen.getByRole("checkbox", { name: "Select T-2" }) as HTMLInputElement).checked).toBe(true);
  const counts = cards.map((c) => linkRenders.get(taskPath(c.id)) ?? 0);
  expect(counts[1]).toBeGreaterThan(0);
  expect(counts.filter((_, index) => index !== 1)).toEqual([0, 0, 0, 0]);
});

// Finding 2 of review round 2: a network failure of the write keeps Confirm, so "Try again" holds.
test("bk02 a failed write keeps Confirm, and a second Confirm sends the write again", async () => {
  const one = card(1, "todo");
  let writes = 0;
  const fetchMock = stubApi({
    [BOARD]: () => json(board([one])),
    [PREVIEW]: () => json(result([item(one, { change_revision: 3 })])),
    [WRITE]: () => {
      writes += 1;
      if (writes === 1) {
        throw new TypeError("network down");
      }
      return json(result([item(one, { change_revision: 4 })]));
    },
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog");
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  expect((await within(dialog).findByRole("alert")).textContent).toBe(
    "The request failed. Nothing changed. Try again.",
  );
  const confirm = within(dialog).getByRole("button", { name: "Confirm" }) as HTMLButtonElement;
  await waitFor(() => expect(confirm.disabled).toBe(false));
  fireEvent.click(confirm);
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await screen.findByText("1 of 1 selected tasks changed.");
  const sent = callsTo(fetchMock, WRITE).map((call) => bodyOf(call));
  expect(sent).toHaveLength(2);
  expect(sent[1]).toEqual(sent[0]);
  expect(sent[1]).toMatchObject({ change_revisions: [3] });
});

// AC3, AC-29: a denied board read while the dialog is open clears the selection and closes it.
// No task of the old answer stays on the page.
test.each([403, 404])("bk01 a denied board read (%i) clears the selection and closes the dialog", async (status) => {
  const [one, two] = [card(1, "todo"), card(2, "todo")];
  let reads = 0;
  const denial = { type: "forbidden", title: "t", status };
  const fetchMock = stubApi({
    [BOARD]: () => (++reads === 1 ? json(board([one, two])) : json(denial, status)),
    [PREVIEW]: () => json(result([item(one), item(two)])),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-2");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  await chooseTeam(bar, "Data");
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  await screen.findByRole("dialog");
  // A window focus reloads the board in the background (useBoard).
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(screen.queryByRole("checkbox")).toBeNull();
  expect(screen.getByText("The selection was cleared.")).toBeTruthy();
  for (const text of ["T-1", "T-2", "Task 1", "Task 2"]) {
    expect(document.body.textContent).not.toContain(text);
  }
});

// Review round 4: keyboard and screen reader use as the other board controls. The Dialog takes the
// focus when it opens. Cancel and Escape give it back to Preview. After Confirm, Preview is
// disabled (no selection), so the focus goes to the Select toggle.
test("bk02 the dialog takes the focus and gives it back after Cancel, Escape and Confirm", async () => {
  const one = card(1, "todo");
  stubApi({
    [BOARD]: () => json(board([one])),
    [PREVIEW]: () => json(result([item(one)])),
    [WRITE]: () => json(result([item(one, { change_revision: 8 })])),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  await chooseTeam(bar, "Data");
  const previewButton = within(bar).getByRole("button", { name: "Preview" });
  const open = async () => {
    previewButton.focus();
    fireEvent.click(previewButton);
    const dialog = await screen.findByRole("dialog");
    await waitFor(() => expect(dialog.contains(document.activeElement)).toBe(true));
    return dialog;
  };
  fireEvent.click(within(await open()).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() => expect(document.activeElement).toBe(previewButton));
  fireEvent.keyDown(document.activeElement ?? document.body, { key: "Escape" });
  expect(document.activeElement).toBe(previewButton); // no dialog: Escape does nothing
  const dialog = await open();
  fireEvent.keyDown(document.activeElement ?? dialog, { key: "Escape" });
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() => expect(document.activeElement).toBe(previewButton));
  fireEvent.click(within(await open()).getByRole("button", { name: "Confirm" }));
  await screen.findByText("1 of 1 selected tasks changed.");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() =>
    expect(document.activeElement).toBe(screen.getByRole("button", { name: /^Select$/ })),
  );
});

// Packet 161 AC7 (AT-141.69, AT-141.70, BK-01, DEC-58.3): three Done cards and Archive Done tasks,
// which has no value to choose. The preview shows the action and the count before confirmation,
// and names each changed task and each no-op item (already archived). Confirm sends the IDs and
// the preview revisions, and the board reloads.
test("AT-141.69, AT-141.70: bulk archive preview with changed and no-op items, then confirm", async () => {
  const [one, two, three] = [card(1, "done"), card(2, "done"), card(3, "done")];
  const preview = result(
    [
      item(one, { change_revision: 3, team: PLATFORM }),
      item(two, { change_revision: 5, team: PLATFORM }),
      item(three, { change_revision: 6, changed: false }),
    ],
    "archive",
  );
  const written = result(
    [item(one, { change_revision: 4 }), item(two, { change_revision: 6 }), item(three, { change_revision: 6, changed: false })],
    "archive",
  );
  const fetchMock = stubApi({
    [BOARD]: answers(board([one, two, three]), board([])),
    [PREVIEW]: () => json(preview),
    [WRITE]: () => json(written),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-3");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  pick("T-3");
  fireEvent.change(within(bar).getByLabelText("Action"), { target: { value: "archive" } });
  expect(within(bar).getByText("Only Done tasks can be archived.")).toBeTruthy();
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog", { name: "Archive Done tasks" });
  expect(within(dialog).getByRole("heading", { name: "Archive Done tasks" })).toBeTruthy();
  expect(within(dialog).getByText("3 selected. 2 will change.")).toBeTruthy();
  expect(within(dialog).getByText("T-1: becomes archived")).toBeTruthy();
  expect(within(dialog).getByText("T-3: already archived, no change")).toBeTruthy();
  const ids = [one.id, two.id, three.id];
  expect(bodyOf(callsTo(fetchMock, PREVIEW)[0])).toEqual({ action: "archive", task_ids: ids });
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(bodyOf(callsTo(fetchMock, WRITE)[0])).toEqual({ action: "archive", task_ids: ids, change_revisions: [3, 5, 6] });
  await screen.findByText("2 of 3 selected tasks changed.");
  await waitFor(() => expect(callsTo(fetchMock, BOARD)).toHaveLength(2));
});

// Packet 161 AC7 (AT-141.55, BK-01, BK-02): a task that is not Done stops the preview. The message names its
// display ID with the archive reason, and no dialog opens.
test("AT-141.55: bulk archive of a task that is not Done stops the preview", async () => {
  const [one, two] = [card(1, "done"), card(2, "in_progress")];
  const rejected = { type: "bulk_rejected", title: "t", status: 422, items: [{ position: 0, reason: "invalid" }] }; // board order: T-2 first
  const fetchMock = stubApi({
    [BOARD]: () => json(board([one, two])),
    [PREVIEW]: () => json(rejected, 422),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-2");
  const bar = await selectMode();
  pick("T-1");
  pick("T-2");
  fireEvent.change(within(bar).getByLabelText("Action"), { target: { value: "archive" } });
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const alert = await within(bar).findByRole("alert");
  expect(alert.textContent).toBe("Not Done, so it cannot be archived: T-2. Nothing changed.");
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(callsTo(fetchMock, WRITE)).toHaveLength(0);
});

// Packet 161 AC7 (AT-78 bulk archive, DEC-52.7): a stale archive batch names the changed task and
// disables Confirm.
test("AT-78 bulk archive: a stale batch disables Confirm", async () => {
  const one = card(1, "done");
  const stale = { type: "bulk_stale", title: "t", status: 409, items: [{ position: 0, reason: "stale" }] };
  stubApi({
    [BOARD]: () => json(board([one])),
    [PREVIEW]: () => json(result([item(one)], "archive")),
    [WRITE]: () => json(stale, 409),
    ...CHOICES,
  });
  renderBoard();
  await screen.findByText("T-1");
  const bar = await selectMode();
  pick("T-1");
  fireEvent.change(within(bar).getByLabelText("Action"), { target: { value: "archive" } });
  fireEvent.click(within(bar).getByRole("button", { name: "Preview" }));
  const dialog = await screen.findByRole("dialog", { name: "Archive Done tasks" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  const alert = await within(dialog).findByRole("alert");
  expect(alert.textContent).toBe("Changed after the preview: T-1. Nothing changed. Cancel, then preview again.");
  expect((within(dialog).getByRole("button", { name: "Confirm" }) as HTMLButtonElement).disabled).toBe(true);
});

// Packet 161 AC7 (AC-02, LIF-03 UI control): a Portfolio viewer has no select mode, so no archive
// action. A Contributor sees the action in the list.
test("AT-141 bulk archive: the action shows for a Contributor only", async () => {
  stubApi({ [BOARD]: () => json(board([card(1, "done")])), ...CHOICES });
  renderBoard();
  const bar = await selectMode();
  expect(within(bar).getByRole("option", { name: "Archive Done tasks" })).toBeTruthy();
  cleanup();
  stubApi({ [BOARD]: () => json(board([card(1, "done")])) });
  renderBoard(VIEWER);
  await screen.findByText("T-1");
  expect(screen.queryByRole("button", { name: "Select" })).toBeNull();
  expect(screen.queryByRole("option", { name: "Archive Done tasks" })).toBeNull();
});
