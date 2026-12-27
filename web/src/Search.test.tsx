// Packet 037 AC9: the header search form and the search results page (FND-01, AC-21, KX-09).
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { setSessionToken } from "./api";
import { App } from "./App";
import { ORG_ACTIVE, fieldList, fieldOf } from "./fieldTestSupport";
import { Search } from "./Search";
import type { SearchProject, SearchTask } from "./searchApi";
import { useSearch } from "./useSearch";
import {
  CONTRIBUTOR,
  DATA,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  READ_TOKEN,
  VIEWER,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const PROJECT: SearchProject = { type: "project", id: PROJECT_ID, display_id: "P-104", name: "Room booking" };

function task(n: number, extra: Partial<SearchTask> = {}): SearchTask {
  return {
    type: "task",
    id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    display_id: `T-${n}`,
    title: `Task ${n}`,
    status: "todo",
    team: PLATFORM,
    project: { id: PROJECT_ID, display_id: "P-104", name: "Room booking" },
    ...extra,
  };
}

function searchKey(term: string, cursor?: string): string {
  const base = `GET /api/v1/search?q=${encodeURIComponent(term)}&limit=50`;
  return cursor === undefined ? base : `${base}&cursor=${encodeURIComponent(cursor)}`;
}

function pageOf(items: (SearchProject | SearchTask)[], total = items.length, next: string | null = null) {
  return { items, total, next_cursor: next };
}

function ids(): string[] {
  return [...document.querySelectorAll(".search-results .card-id")].map((element) => element.textContent ?? "");
}

beforeEach(() => {
  window.history.replaceState(null, "", "/search");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderPage(term: string | null, readsTasks = true) {
  const navigate = vi.fn();
  const onSignedOut = vi.fn<() => void>();
  const view = render(
    <Search term={term} readsTasks={readsTasks} navigate={navigate} onSignedOut={onSignedOut} />,
  );
  return { navigate, onSignedOut, unmount: view.unmount };
}

// AC9: the results in the server order, with links to the board and to the task page
test("lists projects and tasks with their links", async () => {
  const fetchMock = stubApi({
    [searchKey("104")]: () =>
      json(pageOf([PROJECT, task(104), task(1042, { project: null, team: DATA, status: "blocked" })])),
  });
  const { navigate } = renderPage("104");
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-104", "T-1042"]));
  expect(screen.getByText("3 of 3 shown")).toBeTruthy();
  expect(screen.getByText("Results for: 104")).toBeTruthy();
  const board = screen.getByRole("link", { name: "Room booking" });
  expect(board.getAttribute("href")).toBe(`/projects/${PROJECT_ID}`);
  fireEvent.click(board);
  expect(navigate).toHaveBeenCalledWith(`/projects/${PROJECT_ID}`);
  const link = screen.getByRole("link", { name: "Task 1042" });
  expect(link.getAttribute("href")).toBe(`/tasks/${task(1042).id}`);
  expect(screen.getByText("Operational")).toBeTruthy();
  expect(screen.getByText("Task. Status: Blocked")).toBeTruthy();
  expect(screen.getByText("Project: Room booking (P-104)")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, searchKey("104"))[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

// AC9: the heading takes focus after a search, so keyboard users start at the results
test("the results heading takes focus", async () => {
  stubApi({ [searchKey("x")]: () => json(pageOf([])) });
  renderPage("x");
  expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Search results" }));
  await screen.findByText("No projects or tasks match.");
});

// Round 2 (AC-02): a viewer's project result has no board link, as in ProjectList
test("a viewer's project result is text, without a board link", async () => {
  stubApi({ [searchKey("room")]: () => json(pageOf([PROJECT])) });
  renderPage("room", false);
  await waitFor(() => expect(ids()).toEqual(["P-104"]));
  expect(screen.getByText("Room booking")).toBeTruthy();
  expect(screen.queryByRole("link")).toBeNull();
  expect(screen.getByText("Project")).toBeTruthy();
});

// AC9: no term after a reload of /search: a prompt and no request
test("without a term, shows the prompt and sends no request", () => {
  const fetchMock = stubApi({});
  renderPage(null);
  expect(screen.getByText(/Enter a project name, a task title or a display ID/)).toBeTruthy();
  expect(fetchMock).not.toHaveBeenCalled();
  expect(document.activeElement).not.toBe(screen.getByRole("heading", { name: "Search results" }));
});

// AC9 (AC-02): the viewer texts name projects only
test("a viewer gets the project texts", async () => {
  stubApi({ [searchKey("none")]: () => json(pageOf([])) });
  renderPage("none", false);
  await screen.findByText("No projects match.");
  cleanup();
  renderPage(null, false);
  expect(screen.getByText(/Enter a project name or a display ID such as P-12/)).toBeTruthy();
});

// AC9: Load more sends the cursor of the shown page and appends
test("Load more appends the next page", async () => {
  const fetchMock = stubApi({
    [searchKey("zephyr")]: () => json(pageOf([PROJECT, task(1)], 3, "next-1")),
    [searchKey("zephyr", "next-1")]: () => json(pageOf([task(2)], 3, null)),
  });
  renderPage("zephyr");
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-1"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-1", "T-2"]));
  expect(screen.getByText("3 of 3 shown")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Load more" })).toBeNull();
  expect(callsTo(fetchMock, searchKey("zephyr", "next-1"))).toHaveLength(1);
});

// Packet 051 round 2 (finding 1): Load more stays in the session that read the shown page. After
// the tab applied another token, it sends nothing with the new token.
test("Load more sends nothing after the session token changed", async () => {
  const fetchMock = stubApi({
    [searchKey("zephyr")]: () => json(pageOf([PROJECT, task(1)], 3, "next-1")),
    [searchKey("zephyr", "next-1")]: () => json(pageOf([task(2)], 3, null)),
  });
  renderPage("zephyr");
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-1"]));
  setSessionToken("csrf-rotated");
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(screen.queryByRole("button", { name: "Load more" })).toBeNull());
  expect(callsTo(fetchMock, searchKey("zephyr", "next-1"))).toHaveLength(0);
  expect(screen.queryByText("T-2")).toBeNull();
});

// AC9 (KX-09): a failure shows an alert and Try again, which searches again
test("a failure offers Try again", async () => {
  let calls = 0;
  stubApi({
    [searchKey("T-1")]: () => (++calls === 1 ? json({}, 500) : json(pageOf([task(1)]))),
  });
  renderPage("T-1");
  await screen.findByText("The search failed.");
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(ids()).toEqual(["T-1"]));
});

test("an invalid term shows its own message", async () => {
  stubApi({ [searchKey("bad")]: () => json({ detail: [{ loc: ["query", "q"], msg: "x" }] }, 422) });
  renderPage("bad");
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The search term is not valid. Use 1 to 200 characters.",
  );
});

// Request rule: a 401 reaches the app shell, and an answer after the page closed changes nothing
test("a 401 signs out, and a late answer is dropped", async () => {
  stubApi({ [searchKey("a")]: () => json({}, 401) });
  const first = renderPage("a");
  await waitFor(() => expect(first.onSignedOut).toHaveBeenCalledTimes(1));
  cleanup();
  const held = deferred();
  stubApi({ [searchKey("b")]: () => held.promise });
  const second = renderPage("b");
  expect(screen.getByRole("status").textContent).toBe("Searching.");
  second.unmount();
  await act(async () => held.resolve(json(pageOf([task(9)]))));
  expect(ids()).toEqual([]);
});

// ---- The header form in the app shell ----

const NO_HITS = pageOf([]);

function signedIn(me = CONTRIBUTOR, extra: Record<string, Handler> = {}) {
  return stubApi({
    "GET /api/v1/me": () => json(me),
    "GET /api/v1/projects?limit=200": () => json({ items: [], total: 0, next_cursor: null }),
    ...extra,
  });
}

// AC9 (DEC-29.5): the form opens /search. The term is never in the address or the history state
test("the header form opens the results without the term in the address", async () => {
  window.history.replaceState(null, "", "/projects");
  const fetchMock = signedIn(CONTRIBUTOR, { [searchKey("T-104")]: () => json(pageOf([task(104)])) });
  render(<App />);
  const input = await screen.findByRole("searchbox", { name: "Search projects and tasks" });
  expect(input.getAttribute("maxlength")).toBe("200");
  fireEvent.change(input, { target: { value: "  T-104  " } });
  fireEvent.submit(screen.getByRole("search"));
  await waitFor(() => expect(ids()).toEqual(["T-104"]));
  expect(window.location.pathname).toBe("/search");
  expect(window.location.search).toBe("");
  expect(JSON.stringify(window.history.state)).not.toContain("T-104");
  expect(callsTo(fetchMock, searchKey("T-104"))).toHaveLength(1);
});

// AC9: a second search on the results page replaces the results and adds no history entry
test("a new search replaces the results in place", async () => {
  window.history.replaceState(null, "", "/projects");
  signedIn(CONTRIBUTOR, {
    [searchKey("one")]: () => json(pageOf([task(1)])),
    [searchKey("two")]: () => json(pageOf([task(2)])),
  });
  render(<App />);
  const input = await screen.findByRole("searchbox");
  fireEvent.change(input, { target: { value: "one" } });
  fireEvent.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() => expect(ids()).toEqual(["T-1"]));
  const length = window.history.length;
  fireEvent.change(input, { target: { value: "two" } });
  fireEvent.click(screen.getByRole("button", { name: "Search" }));
  await waitFor(() => expect(ids()).toEqual(["T-2"]));
  expect(window.history.length).toBe(length);
});

// AC9 (AC-02): a viewer's form names projects only. A blank term opens the prompt, no request
test("a viewer's form, and a blank term", async () => {
  window.history.replaceState(null, "", "/projects");
  const fetchMock = signedIn(VIEWER);
  render(<App />);
  const input = await screen.findByRole("searchbox", { name: "Search projects" });
  fireEvent.change(input, { target: { value: "   " } });
  fireEvent.submit(screen.getByRole("search"));
  await screen.findByText(/Enter a project name or a display ID such as P-12/);
  expect(fetchMock.mock.calls.some(([url]) => String(url).startsWith("/api/v1/search"))).toBe(false);
});

// AC9 (DEC-29.5): /search opened from the address has no term, and the address term is ignored
test("a reload of /search shows the prompt", async () => {
  window.history.replaceState(null, "", "/search?q=T-104");
  const fetchMock = signedIn(CONTRIBUTOR, { [searchKey("T-104")]: () => json(NO_HITS) });
  render(<App />);
  await screen.findByText(/Enter a project name, a task title or a display ID/);
  expect(callsTo(fetchMock, searchKey("T-104"))).toHaveLength(0);
});

function focus() {
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
}

// Answers /me with each user in turn. The last one repeats.
function meSequence(...users: (typeof CONTRIBUTOR | null)[]): () => Response {
  let index = 0;
  return () => {
    const user = users[Math.min(index++, users.length - 1)];
    return user === null ? json({}, 401) : json(user);
  };
}

async function searchFor(term: string) {
  const input = await screen.findByRole("searchbox");
  fireEvent.change(input, { target: { value: term } });
  fireEvent.submit(screen.getByRole("search"));
}

const USER_B = { ...CONTRIBUTOR, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const SECRET = () => json(pageOf([task(5, { title: "A secret" })]));

// AC9 (DEC-29.5, AC-29), round 2: A, then B, then A again. The term of A never comes back
test("an account switch drops the search, also when the first user returns", async () => {
  window.history.replaceState(null, "", "/projects");
  signedIn(CONTRIBUTOR, {
    "GET /api/v1/me": meSequence(CONTRIBUTOR, USER_B, CONTRIBUTOR),
    [searchKey("secret")]: SECRET,
  });
  render(<App />);
  await searchFor("secret");
  await screen.findByText("A secret");
  focus();
  await screen.findByText("Bea Byte");
  await screen.findByText(/Enter a project name, a task title or a display ID/);
  expect(screen.queryByText("A secret")).toBeNull();
  expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("");
  focus();
  await screen.findByText("Ada Lovelace");
  await screen.findByText(/Enter a project name, a task title or a display ID/);
  expect(screen.queryByText("A secret")).toBeNull();
  expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("");
});

// Round 2: a session that expires on a /me check ends the search. A new sign-in starts empty
test("an expired session drops the search", async () => {
  window.history.replaceState(null, "", "/projects");
  signedIn(CONTRIBUTOR, {
    "GET /api/v1/me": meSequence(CONTRIBUTOR, null, CONTRIBUTOR),
    [searchKey("secret")]: SECRET,
  });
  render(<App />);
  await searchFor("secret");
  await screen.findByText("A secret");
  focus();
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("A secret")).toBeNull();
  focus();
  await screen.findByText("Ada Lovelace");
  await screen.findByText(/Enter a project name, a task title or a display ID/);
  expect(screen.queryByText("A secret")).toBeNull();
  expect((screen.getByRole("searchbox") as HTMLInputElement).value).toBe("");
});

const AS_VIEWER = { ...CONTRIBUTOR, role: "portfolio_viewer" as const };

// Round 2 (AC-02): a confirmed change from Contributor to Portfolio viewer drops loaded task results
test("a change to Portfolio viewer drops the loaded task results", async () => {
  window.history.replaceState(null, "", "/projects");
  signedIn(CONTRIBUTOR, {
    "GET /api/v1/me": meSequence(CONTRIBUTOR, AS_VIEWER),
    [searchKey("secret")]: SECRET,
  });
  render(<App />);
  await searchFor("secret");
  await screen.findByText("A secret");
  focus();
  await screen.findByRole("searchbox", { name: "Search projects" });
  await screen.findByText(/Enter a project name or a display ID such as P-12/);
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("T-5")).toBeNull();
});

// Round 2 (AC-02): a pending task search of the Contributor shows nothing after the change
test("a change to Portfolio viewer drops a pending search", async () => {
  window.history.replaceState(null, "", "/projects");
  const held = deferred();
  signedIn(CONTRIBUTOR, {
    "GET /api/v1/me": meSequence(CONTRIBUTOR, AS_VIEWER),
    [searchKey("secret")]: () => held.promise,
  });
  render(<App />);
  await searchFor("secret");
  await screen.findByText("Searching.");
  focus();
  await screen.findByText(/Enter a project name or a display ID such as P-12/);
  await act(async () => held.resolve(SECRET()));
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Searching.")).toBeNull();
});

// Round 3 (KX-09): a 200-character term with no space and long project and team names wrap on a
// phone. jsdom applies no stylesheet, so the test checks the classes. The rule itself is checked
// in tests/test_web_config.py::test_search_page_text_wraps.
test("long unbroken text on the search page wraps", async () => {
  const term = "x".repeat(200);
  const longProject = "P".repeat(180);
  const longTeam = "T".repeat(180);
  stubApi({
    [searchKey(term)]: () =>
      json(
        pageOf([
          { ...PROJECT, name: longProject },
          task(7, {
            title: "Y".repeat(200),
            team: { id: PLATFORM.id, name: longTeam },
            project: { id: PROJECT_ID, display_id: "P-104", name: longProject },
          }),
        ]),
      ),
  });
  renderPage(term);
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-7"]));
  const texts = [
    screen.getByText(`Results for: ${term}`),
    screen.getByText(`Project: ${longProject} (P-104)`),
    screen.getByText(`Team: ${longTeam}`),
    screen.getByRole("link", { name: longProject }).closest("p"),
    screen.getByRole("link", { name: "Y".repeat(200) }).closest("p"),
    screen.getByText("Task. Status: To Do"),
  ];
  for (const element of texts) {
    expect(element).not.toBeNull();
    const wraps = element?.classList.contains("search-term") || element?.closest(".search-results") !== null;
    expect(wraps).toBe(true);
  }
});

// Packet 123 (KX-11, DEC-24): the search page has no sort control, also with organisation fields
// present. The field list answers two sortable organisation fields. The header form and the
// results are the control: the page has its search box, its Search button and its result links.
test("AT-97.42: the search page offers no sort by a custom field", async () => {
  const points = fieldOf({ key: "f_aaaa05", label: "Points", type: "number" });
  const level = fieldOf({ key: "f_aaaa01", label: "Level", type: "single_select", settings: { options: [] } });
  window.history.replaceState(null, "", "/projects");
  const fetchMock = signedIn(CONTRIBUTOR, {
    [ORG_ACTIVE]: fieldList([points, level]),
    [searchKey("T-104")]: () => json(pageOf([PROJECT, task(104)])),
  });
  render(<App />);
  fireEvent.change(await screen.findByRole("searchbox", { name: "Search projects and tasks" }), {
    target: { value: "T-104" },
  });
  fireEvent.submit(screen.getByRole("search"));
  await waitFor(() => expect(ids()).toEqual(["P-104", "T-104"]));
  const page = screen.getByRole("region", { name: "Search results" });
  expect(within(page).getByRole("link", { name: "Task 104" })).toBeTruthy();
  const form = screen.getByRole("search");
  expect(within(form).getByRole("button", { name: "Search" })).toBeTruthy();
  for (const area of [page, form]) {
    expect(within(area).queryAllByRole("combobox")).toEqual([]);
    expect(within(area).queryByLabelText(/sort|direction/i)).toBeNull();
    const offered = [...area.querySelectorAll("button, option, label, legend")].map((each) => each.textContent ?? "");
    for (const name of ["Points", "Level", "Sort", "Direction"]) {
      expect(offered.filter((text) => text.includes(name))).toEqual([]);
    }
  }
  const reads = fetchMock.mock.calls.map(([input]) => String(input)).filter((path) => path.startsWith("/api/v1/search?"));
  expect(reads).toEqual(["/api/v1/search?q=T-104&limit=50"]);
});

// Packet 139 (DEC-29.5, AC-29 rule 9): once a reload starts, no page of the earlier answer stays
// held. Load more then sends nothing, and the reload answer alone fills the page.
test("a reload drops the shown page at once, so Load more sends nothing", async () => {
  const reload = deferred();
  const fetchMock = stubApi({
    [searchKey("zephyr")]: () => json(pageOf([PROJECT, task(1)], 3, "next-1")),
    [searchKey("zephyr", "next-1")]: () => json(pageOf([task(2)], 3, null)),
  });
  const { result } = renderHook(() => useSearch("zephyr", vi.fn()));
  await waitFor(() => expect(result.current.result?.kind).toBe("ok"));
  fetchMock.mockImplementationOnce(() => reload.promise);
  let pending: Promise<void> = Promise.resolve();
  act(() => {
    pending = result.current.reload("user");
  });
  expect(result.current.result).toBeNull();
  await act(async () => {
    await result.current.loadMore();
  });
  expect(callsTo(fetchMock, searchKey("zephyr", "next-1"))).toHaveLength(0);
  expect(result.current.result).toBeNull();
  expect(result.current.loadingMore).toBe(false);
  await act(async () => {
    reload.resolve(json(pageOf([task(7)], 1, null)));
    await pending;
  });
  expect(result.current.result).toEqual({ kind: "ok", data: pageOf([task(7)], 1, null) });
});

// Packet 139: a Load more answer that arrives after a reload started changes nothing, and no item
// of the old page comes back with the reload answer.
test("a late Load more answer from before a reload changes nothing", async () => {
  const more = deferred();
  const reload = deferred();
  const fetchMock = stubApi({
    [searchKey("zephyr")]: () => json(pageOf([PROJECT, task(1)], 3, "next-1")),
    [searchKey("zephyr", "next-1")]: () => more.promise,
  });
  const { result } = renderHook(() => useSearch("zephyr", vi.fn()));
  await waitFor(() => expect(result.current.result?.kind).toBe("ok"));
  let moreDone: Promise<void> = Promise.resolve();
  act(() => {
    moreDone = result.current.loadMore();
  });
  expect(result.current.loadingMore).toBe(true);
  fetchMock.mockImplementationOnce(() => reload.promise);
  let pending: Promise<void> = Promise.resolve();
  act(() => {
    pending = result.current.reload("user");
  });
  await act(async () => {
    more.resolve(json(pageOf([task(2)], 3, null)));
    await moreDone;
  });
  expect(result.current.result).toBeNull();
  await act(async () => {
    await result.current.loadMore();
  });
  expect(callsTo(fetchMock, searchKey("zephyr", "next-1"))).toHaveLength(1);
  await act(async () => {
    reload.resolve(json(pageOf([task(7)], 1, null)));
    await pending;
  });
  expect(result.current.result).toEqual({ kind: "ok", data: pageOf([task(7)], 1, null) });
  expect(result.current.loadingMore).toBe(false);
});
