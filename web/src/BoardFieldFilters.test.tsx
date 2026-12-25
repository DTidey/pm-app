// Packet 109 AC1-AC8: the custom field filters and Sort by on both boards (I3-17, CF-13, CF-15,
// KX-03, KX-07, KX-11, AC-24 rule 7, AC-29 rule 3, DEC-29.5). AT-61, AT-97 and AT-99 (screen
// cases) and AT-107 (field part) are named per test.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { Board, TeamBoard, type TextMemory } from "./Board";
import type { TaskCard } from "./boardApi";
import type { FieldDefinition } from "./fieldsApi";
import { fieldOf, projectFieldOf } from "./fieldTestSupport";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { CONTRIBUTOR, PLATFORM, PROJECT_ID, board, card, json, projectSummary } from "./testSupport";

const TEAM_ID = PLATFORM.id;
const PROJECT_BOARD = `/api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TEAM_BOARD = `/api/v1/teams/${TEAM_ID}/board?done=recent`;
const PROJECT_FIELDS = `/api/v1/fields?record_type=task&project_id=${PROJECT_ID}&state=active`;
const TEAM_FIELDS = "/api/v1/fields?record_type=task&state=active";
const ADA = { id: "0190d000-0000-7000-8000-00000000000a", name: "Ada Lovelace", teams: ["Platform"] };

const option = (id: string, label: string, order: number) => ({ id, label, colour: "grey" as const, order });
const LEVEL = fieldOf({
  key: "f_aaaa01",
  label: "Level",
  type: "single_select",
  settings: { options: [option("o2", "Low", 1), option("o1", "High", 0)] },
});
const TAGS = fieldOf({
  key: "f_aaaa02",
  label: "Tags",
  type: "multi_select",
  settings: { options: [option("t1", "Web", 0), option("t2", "Mobile", 1)] },
});
const REVIEWED = fieldOf({ key: "f_aaaa03", label: "Reviewed", type: "checkbox" });
const DUE = fieldOf({ key: "f_aaaa04", label: "Due", type: "date" });
const POINTS = fieldOf({ key: "f_aaaa05", label: "Points", type: "number" });
const OWNER = fieldOf({ key: "f_aaaa06", label: "Owner", type: "person", settings: { cardinality: "single" } });
const CODE = fieldOf({ key: "f_aaaa07", label: "Code", type: "text" });
const NOTES = fieldOf({ key: "f_aaaa08", label: "Notes", type: "long_text" });
const AREA = projectFieldOf({
  key: "f_aaaa09",
  label: "Area",
  type: "single_select",
  settings: { options: [option("a1", "North", 0)] },
});
const ALL = [LEVEL, TAGS, REVIEWED, DUE, POINTS, OWNER, CODE, NOTES, AREA];

type Route = (path: string, init?: RequestInit) => Response | Promise<Response> | undefined;

let clients: LiveClient[] = [];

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

// Every board read answers `cards` unless `route` answers first. The field list answers `fields`.
function stub(fields: () => FieldDefinition[], route: Route = () => undefined, cards: TaskCard[] = [card(1, "todo")]) {
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const path = String(input);
    const routed = route(path, init);
    if (routed !== undefined) {
      return routed;
    }
    if (path === PROJECT_FIELDS || path === TEAM_FIELDS) {
      return json({ items: fields(), card_field_keys: null });
    }
    if (path === `/api/v1/projects/${PROJECT_ID}`) {
      return json(projectSummary());
    }
    if (path.startsWith(PROJECT_BOARD)) {
      return json(board(cards));
    }
    if (path.startsWith(TEAM_BOARD)) {
      return json({ ...board(cards), team: PLATFORM });
    }
    if (path === "/api/v1/notifications/unread-count") {
      return json({ unread: 0 });
    }
    throw new Error(`unexpected request: ${path}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function boardReads(fetchMock: ReturnType<typeof stub>, base = PROJECT_BOARD): string[] {
  return fetchMock.mock.calls.map(([input]) => String(input)).filter((path) => path.startsWith(base));
}

function lastRead(fetchMock: ReturnType<typeof stub>, base = PROJECT_BOARD): string {
  return boardReads(fetchMock, base).at(-1) ?? "";
}

function renderProject(textMemory?: TextMemory) {
  return render(
    <Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} textMemory={textMemory} />,
  );
}

function renderTeam() {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}${window.location.search}`);
  return render(<TeamBoard teamId={TEAM_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

async function openFilters() {
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
}

function summary(): string {
  return document.querySelector(".filter-summary")?.textContent ?? "";
}

function status(): string {
  return screen.getByRole("status", { name: "" }).textContent ?? "";
}

function sortChoices(): string[] {
  const select = screen.getByLabelText("Sort by") as HTMLSelectElement;
  return [...select.options].map((each) => each.textContent ?? "");
}

// AC1 (CF-13, KX-03, AT-61, AT-99 screen case): each filterable type has its control. The API gets
// `cf.<key>` values and range bounds. The address holds the values only (DEC-29.5).
test("AT-61, AT-99: the six filter controls send their parameters, and the address holds no range", async () => {
  const fetchMock = stub(
    () => ALL,
    (path) => (path.startsWith("/api/v1/people?") ? json({ items: [ADA], next_cursor: null }) : undefined),
  );
  renderProject();
  await openFilters();
  fireEvent.click(await screen.findByRole("checkbox", { name: "High" }));
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&cf.f_aaaa01=o1`));
  fireEvent.click(screen.getByRole("checkbox", { name: "Web" }));
  fireEvent.click(screen.getByRole("checkbox", { name: "Mobile" }));
  fireEvent.change(screen.getByLabelText("Reviewed"), { target: { value: "false" } });
  const due = within(screen.getByRole("form", { name: "Due range" }));
  fireEvent.change(due.getByLabelText("From"), { target: { value: "2026-01-01" } });
  fireEvent.change(due.getByLabelText("To"), { target: { value: "2026-01-31" } });
  fireEvent.click(due.getByRole("button", { name: "Set Due range" }));
  const points = within(screen.getByRole("form", { name: "Points range" }));
  fireEvent.change(points.getByLabelText("From"), { target: { value: "3.5" } });
  fireEvent.submit(screen.getByRole("form", { name: "Points range" }));
  fireEvent.change(screen.getByLabelText("Search people for Owner"), { target: { value: "Ada" } });
  fireEvent.click(screen.getByRole("button", { name: "Search" }));
  fireEvent.click(await screen.findByRole("button", { name: "Choose Ada Lovelace (Platform)" }));
  const values = `cf.f_aaaa01=o1&cf.f_aaaa02=t1&cf.f_aaaa02=t2&cf.f_aaaa03=false&cf.f_aaaa06=${ADA.id}`;
  const ranges = "cf.f_aaaa04.from=2026-01-01&cf.f_aaaa04.to=2026-01-31&cf.f_aaaa05.from=3.5";
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&${values}&${ranges}`));
  expect(window.location.search).toBe(`?${values}`);
  expect(JSON.stringify(window.history.state)).not.toContain("2026-01");
  const people = fetchMock.mock.calls.map(([input]) => String(input)).find((path) => path.startsWith("/api/v1/people?"));
  // AC-26 rule 8: the picker rule of a new task in this project (packets 094 and 102)
  expect(people).toBe(`/api/v1/people?field_id=${OWNER.id}&record_type=task&project_id=${PROJECT_ID}&q=Ada`);
  expect(summary()).toBe(
    "Filters: Level is High, Tags is Web or Mobile, Reviewed is No, Due from 2026-01-01 to 2026-01-31, " +
      "Points from 3.5, Owner is Ada Lovelace.",
  );
  // No filter control for text, long text or URL (CF-13)
  expect(screen.queryByRole("group", { name: "Code" })).toBeNull();
  expect(screen.queryByLabelText("Notes")).toBeNull();
  // The project field has its control on the project board (KX-11)
  expect(screen.getByRole("group", { name: "Area (project field)" })).toBeTruthy();
});

// Packet 123 (CF-13): an organisation URL field gets no filter control. Level, in the same field
// list, has its control, and Sort by offers the URL field, so the field list was read.
test("AT-61.7: the filter bar has no control for the URL field", async () => {
  const site = fieldOf({ key: "f_aaaa10", label: "Website", type: "url" });
  stub(() => [LEVEL, site]);
  renderProject();
  await screen.findByText("T-1");
  await waitFor(() => expect(sortChoices()).toContain("Website"));
  await openFilters();
  const controls = document.getElementById("board-filter-controls") as HTMLElement;
  expect(await within(controls).findByRole("group", { name: "Level" })).toBeTruthy();
  expect(within(controls).queryByRole("group", { name: "Website" })).toBeNull();
  expect(within(controls).queryByLabelText(/Website/)).toBeNull();
  expect(within(controls).queryByRole("form", { name: "Website range" })).toBeNull();
  expect(controls.textContent).not.toContain("Website");
});

// AC2 (KX-11, CF-15, DEC-27, AT-97): Sort by offers the five standard options and every sortable
// field, also one that is not on cards. Not long text or multi-select.
test("AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person", async () => {
  const fetchMock = stub(() => ALL);
  renderProject();
  await screen.findByText("T-1");
  await waitFor(() => expect(sortChoices()).toContain("Owner"));
  expect(sortChoices()).toEqual([
    "Manual order",
    "Task ID",
    "Title",
    "Time entered the column",
    "Last updated",
    "Level",
    "Reviewed",
    "Due",
    "Points",
    "Owner",
    "Code",
    "Area (project field)",
  ]);
  fireEvent.change(screen.getByLabelText("Sort by"), { target: { value: "cf.f_aaaa06" } });
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&sort=cf.f_aaaa06&dir=asc`));
  fireEvent.change(screen.getByLabelText("Direction"), { target: { value: "desc" } });
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&sort=cf.f_aaaa06&dir=desc`));
  expect(window.location.search).toBe("?sort=cf.f_aaaa06&dir=desc");
  expect(document.querySelector(".sort-notice")?.textContent).toBe(
    "Sorted by Owner — drag to reorder is off. Cards with no value come last.",
  );
});

// AC3 (CF-13, KX-11, AC-24 rule 7): a team board offers organisation fields only. Even when the
// field list holds a project field, the team board shows no filter and no sort for it.
test("AC-24 rule 7: the team board never offers a project field", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}`);
  const fetchMock = stub(
    () => [LEVEL, OWNER, AREA],
    (path) => (path.startsWith("/api/v1/people?") ? json({ items: [ADA], next_cursor: null }) : undefined),
  );
  renderTeam();
  await screen.findByText("T-1");
  await waitFor(() => expect(sortChoices()).toContain("Level"));
  expect(sortChoices()).not.toContain("Area (project field)");
  await openFilters();
  expect(await screen.findByRole("group", { name: "Level" })).toBeTruthy();
  expect(screen.queryByRole("group", { name: "Area (project field)" })).toBeNull();
  expect(fetchMock.mock.calls.map(([input]) => String(input))).toContain(TEAM_FIELDS);
  fireEvent.change(screen.getByLabelText("Search people for Owner"), { target: { value: "" } });
  fireEvent.click(screen.getByRole("button", { name: "Search" }));
  await screen.findByRole("button", { name: "Choose Ada Lovelace (Platform)" });
  const people = fetchMock.mock.calls.map(([input]) => String(input)).find((path) => path.startsWith("/api/v1/people?"));
  // Packet 102: the team board searches as for a new operational task, with no project
  expect(people).toBe(`/api/v1/people?field_id=${OWNER.id}&record_type=task`);
});

// AC3 adversarial: a project field key in a team board address is removed with a notice. The
// team board never sends it again.
test("a project field in a team board address leaves with a notice", async () => {
  window.history.replaceState(null, "", `/teams/${TEAM_ID}?cf.f_aaaa09=a1&sort=cf.f_aaaa09`);
  const fetchMock = stub(() => [LEVEL, AREA]);
  renderTeam();
  await screen.findByText("T-1");
  await waitFor(() => expect(window.location.search).toBe(""));
  expect(status()).toBe(
    "A custom field filter is not available and was removed. The sort field is not available. The board shows the manual order.",
  );
  await waitFor(() => expect(lastRead(fetchMock, TEAM_BOARD)).toBe(TEAM_BOARD));
});

// AC4 (KX-07, DEC-29.5): the address and the return state hold the values and the sort. The
// ranges and the text come back from page memory on a return only.
test("KX-07: the address and the return state round trip, and the ranges come back on a return", async () => {
  const memory: TextMemory = new Map();
  const fetchMock = stub(() => ALL);
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2`);
  const first = renderProject(memory);
  await screen.findByText("T-1");
  expect(boardReads(fetchMock)[0]).toBe(`${PROJECT_BOARD}&sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2`);
  await openFilters();
  const due = within(await screen.findByRole("form", { name: "Due range" }));
  fireEvent.change(due.getByLabelText("To"), { target: { value: "2026-03-01" } });
  fireEvent.submit(screen.getByRole("form", { name: "Due range" }));
  const full = `${PROJECT_BOARD}&sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2&cf.f_aaaa04.to=2026-03-01`;
  await waitFor(() => expect(lastRead(fetchMock)).toBe(full));
  // Opening the task marks the board entry: the return state holds the sort and the values only
  fireEvent.click(screen.getByRole("link", { name: "Task 1" }));
  const state = window.history.state as { projectId: string; query: string };
  expect(state.projectId).toBe(PROJECT_ID);
  expect(state.query).toBe("sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2");
  expect(JSON.stringify(state)).not.toContain("2026-03");
  first.unmount();
  // A return: the address and the memory give the same request again
  renderProject(memory);
  await waitFor(() => expect(lastRead(fetchMock)).toBe(full));
  // A fresh visit of the same address: no range
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2`);
  cleanup();
  renderProject(memory);
  await screen.findByText("T-1");
  expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o2`);
});

// AC5 (ARCHITECTURE.md 5.3, packet 097): the API ignores a retired or unknown field and says so in
// `field_notice`. The board removes that filter and that sort, with a notice, never a blank board.
test("a field notice removes the filter and the sort, and the board returns to the manual order", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_zzzz99&dir=desc&cf.f_zzzz99=x`);
  const sent = `${PROJECT_BOARD}&sort=cf.f_zzzz99&dir=desc&cf.f_zzzz99=x`;
  const fetchMock = stub(
    () => [LEVEL],
    (path) =>
      path === sent ? json({ ...board([card(1, "todo")]), field_notice: { keys: ["f_zzzz99"], sort_reset: true } }) : undefined,
  );
  renderProject();
  await screen.findByText("T-1");
  await waitFor(() => expect(window.location.search).toBe(""));
  expect(status()).toContain("The sort field is not available. The board shows the manual order.");
  expect(status()).toContain("A custom field filter is not available and was removed.");
  await waitFor(() => expect(lastRead(fetchMock)).toBe(PROJECT_BOARD));
  expect((screen.getByLabelText("Sort by") as HTMLSelectElement).value).toBe("manual");
  expect(screen.getByText("T-1")).toBeTruthy();
});

// AC5: a 422 refusal of a `cf.` parameter shows the refusal as a notice and resets that filter.
// The other filters stay.
test("a refused custom field filter shows the refusal and resets that filter only", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?cf.f_aaaa01=o1&cf.f_aaaa06=not-a-user`);
  const sent = `${PROJECT_BOARD}&cf.f_aaaa01=o1&cf.f_aaaa06=not-a-user`;
  const refusal = { detail: [{ type: "value_error", loc: ["query", "cf.f_aaaa06"], msg: "not a user ID" }] };
  const fetchMock = stub(
    () => [LEVEL, OWNER],
    (path) => (path === sent ? json(refusal, 422) : undefined),
  );
  renderProject();
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&cf.f_aaaa01=o1`));
  await screen.findByText("T-1");
  expect(status()).toBe("The board refused a custom field filter (not a user ID). The filter was removed.");
  expect(window.location.search).toBe("?cf.f_aaaa01=o1");
});

// AC5 adversarial: a refused sort returns the manual order with the refusal.
test("a refused custom field sort returns the manual order with the refusal", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_aaaa02`);
  const sent = `${PROJECT_BOARD}&sort=cf.f_aaaa02&dir=asc`;
  const refusal = { detail: [{ type: "value_error", loc: ["query", "sort"], msg: "not a sortable field" }] };
  const fetchMock = stub(() => [TAGS], (path) => (path === sent ? json(refusal, 422) : undefined));
  renderProject();
  await screen.findByText("T-1");
  expect(lastRead(fetchMock)).toBe(PROJECT_BOARD);
  expect(status()).toBe("The board refused the sort (not a sortable field). The board shows the manual order.");
});

// AC5 adversarial: `invalid_reference` names no key. A selected option that its field no longer
// has leaves, and the board loads.
test("an option that the field no longer has leaves after invalid_reference", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?cf.f_aaaa01=gone&cf.f_aaaa01=o1`);
  const sent = `${PROJECT_BOARD}&cf.f_aaaa01=gone&cf.f_aaaa01=o1`;
  const fetchMock = stub(
    () => [LEVEL],
    (path) => (path === sent ? json({ type: "invalid_reference" }, 422) : undefined),
  );
  renderProject();
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&cf.f_aaaa01=o1`));
  await screen.findByText("T-1");
  expect(status()).toBe("A custom field filter option is not available and was removed.");
});

// AC5 adversarial: a `cf.` name or value that the board does not read leaves the address at once.
test("a malformed cf. parameter in the address leaves with a notice", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?cf.BAD=1&cf.f_aaaa01=o1&cf.f_aaaa04.from=2026-01-01`);
  const fetchMock = stub(() => [LEVEL, DUE]);
  renderProject();
  await screen.findByText("T-1");
  expect(boardReads(fetchMock)[0]).toBe(`${PROJECT_BOARD}&cf.f_aaaa01=o1`);
  expect(window.location.search).toBe("?cf.f_aaaa01=o1");
  expect(status()).toBe("A custom field filter in the page address is not valid and was removed.");
});

// AC5 (round 2): a `cf.` sort that the board does not read returns the manual order with the
// sort notice, never silently.
test.each(["sort=cf.f_iiii01&dir=desc", "sort=cf.F_AAAA01", "sort=cf.", "sort=cf.f_aaaa01&dir=sideways"])(
  "a malformed custom field sort in the address (%s) gives the manual order with a notice",
  async (query) => {
    window.history.replaceState(null, "", `/projects/${PROJECT_ID}?${query}&cf.f_aaaa01=o1`);
    const fetchMock = stub(() => [LEVEL]);
    renderProject();
    await screen.findByText("T-1");
    expect(boardReads(fetchMock)[0]).toBe(`${PROJECT_BOARD}&cf.f_aaaa01=o1`);
    expect(window.location.search).toBe("?cf.f_aaaa01=o1");
    expect(status()).toBe("The sort field is not available. The board shows the manual order.");
    expect((screen.getByLabelText("Sort by") as HTMLSelectElement).value).toBe("manual");
  },
);

// AC6 adversarial (Decision 13): at 10 custom field filters, a field without a filter is disabled.
test("Decision 13: at 10 custom field filters the other fields are disabled", async () => {
  const many = Array.from({ length: 11 }, (_, n) =>
    fieldOf({ key: `f_bbbb${String(n).padStart(2, "0")}`, label: `Flag ${n}`, type: "checkbox" }),
  );
  const query = many
    .slice(0, 10)
    .map((field) => `cf.${field.key}=true`)
    .join("&");
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?${query}`);
  stub(() => many);
  renderProject();
  await openFilters();
  expect(await screen.findByText("At most 10 custom field filters. Clear one to add another.")).toBeTruthy();
  expect((screen.getByLabelText("Flag 10") as HTMLSelectElement).disabled).toBe(true);
  expect((screen.getByLabelText("Flag 0") as HTMLSelectElement).disabled).toBe(false);
});

async function liveProject(fetchMock: ReturnType<typeof stub>) {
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
  await screen.findByText("T-1");
  server.accept();
  await waitFor(() => expect(boardReads(fetchMock).length).toBeGreaterThanOrEqual(2));
  await screen.findByText("Live");
  return { server, sub: server.last.subOf(`project-board:${PROJECT_ID}`) };
}

// AC7 (AC-29 rule 3, AT-107 field part): a retirement sends `view.refetch`. The board drops the
// offered fields at once. After the reload, the field's options, its selected filter value and
// the sort by it are gone, and the manual order comes back with a notice.
test("AT-107: a retired field loses its options, its filter value and its sort after view.refetch", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}?sort=cf.f_aaaa05&dir=desc&cf.f_aaaa01=o1`);
  let retired = false;
  const fetchMock = stub(() => (retired ? [POINTS] : [LEVEL, POINTS]));
  const { server, sub } = await liveProject(fetchMock);
  fireEvent.click(screen.getByRole("button", { name: "Show filters" }));
  expect(await screen.findByRole("checkbox", { name: "High" })).toBeTruthy();
  expect(summary()).toBe("Filters: Level is High.");
  retired = true;
  server.last.frame({ type: "view.refetch", sub });
  // At once: no option and no label of the field
  expect(screen.queryByRole("checkbox", { name: "High" })).toBeNull();
  expect(document.body.textContent).not.toContain("Level is High");
  await waitFor(() => expect(window.location.search).toBe("?sort=cf.f_aaaa05&dir=desc"));
  expect(status()).toBe("A custom field filter is not available and was removed.");
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&sort=cf.f_aaaa05&dir=desc`));
  // The sorted field retires next: the manual order comes back with the notice
  retired = false;
  const again = stub(() => []);
  server.last.frame({ type: "view.refetch", sub });
  await waitFor(() => expect(window.location.search).toBe(""));
  expect(status()).toBe("The sort field is not available. The board shows the manual order.");
  await waitFor(() => expect(lastRead(again)).toBe(PROJECT_BOARD));
  expect((screen.getByLabelText("Sort by") as HTMLSelectElement).value).toBe("manual");
});

// AC7: a card field change (`column.changed {fields}`, packet 102) reads the offered fields again
// once for the window, so a new field shows in the filters and Sort by.
test("a fields frame reads the offered fields again once", async () => {
  let fields: FieldDefinition[] = [LEVEL];
  const fetchMock = stub(() => fields);
  const { server, sub } = await liveProject(fetchMock);
  await waitFor(() => expect(sortChoices()).toContain("Level"));
  fields = [LEVEL, POINTS];
  for (const column of ["todo", "in_progress", "blocked", "done"]) {
    server.last.frame({ type: "column.changed", sub, column, change: "fields" });
  }
  await waitFor(() => expect(sortChoices()).toContain("Points"));
  const reads = fetchMock.mock.calls.filter(([input]) => String(input) === PROJECT_FIELDS);
  expect(reads).toHaveLength(2);
});

// AC8 (AT-31.1, KX-09): the new controls are native, labelled form controls, so they work with the
// AC7 (round 4): a failed refresh of the field list keeps the fields that are on screen, so the
// controls and the Sort by entries stay.
test("a failed field refresh keeps the loaded field controls", async () => {
  let reads = 0;
  const fetchMock = stub(
    () => [LEVEL],
    (path) => {
      if (path !== PROJECT_FIELDS) {
        return undefined;
      }
      reads += 1;
      return reads === 1 ? json({ items: [LEVEL], card_field_keys: null }) : json({ detail: "boom" }, 500);
    },
  );
  renderProject();
  await openFilters();
  expect(await screen.findByRole("checkbox", { name: "High" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(fetchMock.mock.calls.filter(([input]) => String(input) === PROJECT_FIELDS)).toHaveLength(2));
  await waitFor(() => expect(screen.getByRole("button", { name: "Refresh" })).toHaveProperty("disabled", false));
  expect(screen.getByRole("checkbox", { name: "High" })).toBeTruthy();
  expect(sortChoices()).toContain("Level");
});

// keyboard alone. Each range applies with Enter in its inputs (a form submit).
test("AT-31.1: the field controls are labelled native controls", async () => {
  stub(() => [LEVEL, REVIEWED, DUE]);
  renderProject();
  await openFilters();
  const high = await screen.findByRole("checkbox", { name: "High" });
  expect(high.tagName).toBe("INPUT");
  expect(screen.getByLabelText("Reviewed").tagName).toBe("SELECT");
  const due = within(screen.getByRole("form", { name: "Due range" }));
  expect(due.getByLabelText("From").getAttribute("type")).toBe("date");
  expect(due.getByRole("button", { name: "Set Due range" }).getAttribute("type")).toBe("submit");
  expect(screen.getByLabelText("Sort by").tagName).toBe("SELECT");
});

// AC8 (round 2, AT-31.1): applying a range keeps the form mounted, so the focus stays in it, after
// Enter in an input and after the Set button. Clear filters then empties the inputs.
test("AT-31.1: the focus stays in the range form after Enter and after the Set button", async () => {
  const fetchMock = stub(() => [DUE]);
  renderProject();
  await openFilters();
  const form = await screen.findByRole("form", { name: "Due range" });
  const from = within(form).getByLabelText("From");
  from.focus();
  fireEvent.change(from, { target: { value: "2026-01-01" } });
  fireEvent.submit(form);
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&cf.f_aaaa04.from=2026-01-01`));
  expect(form.isConnected).toBe(true);
  expect(form.contains(document.activeElement)).toBe(true);
  const to = within(form).getByLabelText("To");
  fireEvent.change(to, { target: { value: "2026-01-31" } });
  const set = within(form).getByRole("button", { name: "Set Due range" });
  set.focus();
  fireEvent.click(set);
  await waitFor(() => expect(lastRead(fetchMock)).toBe(`${PROJECT_BOARD}&cf.f_aaaa04.from=2026-01-01&cf.f_aaaa04.to=2026-01-31`));
  expect(screen.getByRole("form", { name: "Due range" })).toBe(form);
  expect(document.activeElement).toBe(set);
  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() => expect((within(form).getByLabelText("From") as HTMLInputElement).value).toBe(""));
  expect((within(form).getByLabelText("To") as HTMLInputElement).value).toBe("");
});
