// Packet 024 AC14, AC15: the My tasks page (MY-01), its filters, paging and request rule.
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { setSessionToken } from "./api";
import { App } from "./App";
import { ORG_ACTIVE, fieldList, fieldOf } from "./fieldTestSupport";
import { DEFAULT_MY_FILTERS, type MyTask } from "./myTasksApi";
import { MyTasks } from "./MyTasks";
import { useMyTasks } from "./useMyTasks";
import {
  CONTRIBUTOR,
  DATA,
  PLATFORM,
  PROJECT_ID,
  READ_TOKEN,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const LIST = "GET /api/v1/my-tasks?limit=50";
const OPTIONS = "GET /api/v1/my-tasks/filter-options";
const PROJECT = { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" };
const OPTION_BODY = { teams: [PLATFORM, DATA], projects: [PROJECT] };

function task(n: number, extra: Partial<MyTask> = {}): MyTask {
  return {
    id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    display_id: `T-${n}`,
    title: `Task ${n}`,
    status: "todo",
    team: PLATFORM,
    project: PROJECT,
    ...extra,
  };
}

function pageOf(items: MyTask[], total = items.length, next: string | null = null) {
  return { items, total, next_cursor: next };
}

beforeEach(() => {
  window.history.replaceState(null, "", "/my-tasks");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderPage() {
  const navigate = vi.fn();
  const onSignedOut = vi.fn<() => void>();
  const view = render(<MyTasks navigate={navigate} onSignedOut={onSignedOut} />);
  return { navigate, onSignedOut, unmount: view.unmount };
}

function rows(): string[] {
  return [...document.querySelectorAll(".my-tasks .card-id")].map((element) => element.textContent ?? "");
}

// AC14 (MY-01): the rows with a direct task link, the project or Operational, and the team
test("lists the assigned tasks with direct links", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(12), task(9, { project: null, team: DATA, status: "blocked" })])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  const { navigate } = renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-12", "T-9"]));
  expect(screen.getByText("Project: Website relaunch (P-7)")).toBeTruthy();
  expect(screen.getByText("Operational")).toBeTruthy();
  expect(screen.getByText("Status: Blocked")).toBeTruthy();
  const link = screen.getByRole("link", { name: "Task 9" });
  expect(link.getAttribute("href")).toBe(`/tasks/${task(9).id}`);
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(`/tasks/${task(9).id}`);
  expect(headersOf(callsTo(fetchMock, LIST)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(headersOf(callsTo(fetchMock, OPTIONS)[0])).toEqual(READ_TOKEN);
});

// AC14 (MY-01): Done is left out by default. Checking it asks for every state, and the address
// keeps it. At least one state stays checked.
test("Done comes only when checked, and the address keeps the filters", async () => {
  const withDone = "GET /api/v1/my-tasks?state=todo&state=in_progress&state=blocked&state=done&limit=50";
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(1)])),
    [withDone]: () => json(pageOf([task(2, { status: "done" }), task(1)])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const done = screen.getByRole("checkbox", { name: "Done" }) as HTMLInputElement;
  expect(done.checked).toBe(false);
  fireEvent.click(done);
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  expect(window.location.search).toBe("?state=todo&state=in_progress&state=blocked&state=done");
  expect(callsTo(fetchMock, withDone)).toHaveLength(1);
});

test("the last checked state cannot be unchecked", async () => {
  window.history.replaceState(null, "", "/my-tasks?state=blocked");
  stubApi({
    ["GET /api/v1/my-tasks?state=blocked&limit=50"]: () => json(pageOf([])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  expect(await screen.findByText("No tasks match the filters.")).toBeTruthy();
  expect((screen.getByRole("checkbox", { name: "Blocked" }) as HTMLInputElement).disabled).toBe(true);
  expect((screen.getByRole("checkbox", { name: "To Do" }) as HTMLInputElement).disabled).toBe(false);
});

// AC14 (MY-01): team, project and origin filters from the options, and Clear filters
test("team, project and origin filters, then Clear filters", async () => {
  const team = `GET /api/v1/my-tasks?team=${DATA.id}&limit=50`;
  const both = `GET /api/v1/my-tasks?team=${DATA.id}&project=${PROJECT_ID}&origin=project&limit=50`;
  const teamProject = `GET /api/v1/my-tasks?team=${DATA.id}&project=${PROJECT_ID}&limit=50`;
  stubApi({
    [LIST]: () => json(pageOf([task(1), task(2)])),
    [team]: () => json(pageOf([task(2)])),
    [teamProject]: () => json(pageOf([task(2)])),
    [both]: () => json(pageOf([])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-1", "T-2"]));
  fireEvent.click(await screen.findByRole("checkbox", { name: "Data" }));
  await waitFor(() => expect(rows()).toEqual(["T-2"]));
  fireEvent.click(screen.getByRole("checkbox", { name: "Website relaunch (P-7)" }));
  fireEvent.change(screen.getByLabelText("Work origin"), { target: { value: "project" } });
  expect(await screen.findByText("No tasks match the filters.")).toBeTruthy();
  expect(window.location.search).toBe(`?team=${DATA.id}&project=${PROJECT_ID}&origin=project`);
  fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
  await waitFor(() => expect(rows()).toEqual(["T-1", "T-2"]));
  expect(window.location.search).toBe("");
});

// AC14: an empty list without filters has its own message
test("no assigned task gives its own message", async () => {
  stubApi({ [LIST]: () => json(pageOf([])), [OPTIONS]: () => json({ teams: [], projects: [] }) });
  renderPage();
  expect(await screen.findByText("No tasks are assigned to you.")).toBeTruthy();
});

// AC14 (MY-01): paging for large lists. Load more appends and keeps the filter.
test("Load more appends the next page", async () => {
  const more = `GET /api/v1/my-tasks?state=done&limit=50&cursor=c%2B1`;
  window.history.replaceState(null, "", "/my-tasks?state=done");
  const fetchMock = stubApi({
    ["GET /api/v1/my-tasks?state=done&limit=50"]: () => json(pageOf([task(3)], 2, "c+1")),
    [more]: () => json(pageOf([task(1)], 2, null)),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  expect(await screen.findByText("1 of 2 shown")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-1"]));
  expect(screen.queryByRole("button", { name: "Load more" })).toBeNull();
  expect(callsTo(fetchMock, more)).toHaveLength(1);
});

// Packet 051 round 2 (finding 1): Load more stays in the session that read the shown page.
test("Load more sends nothing after the session token changed", async () => {
  const more = `GET /api/v1/my-tasks?state=done&limit=50&cursor=c%2B1`;
  window.history.replaceState(null, "", "/my-tasks?state=done");
  const fetchMock = stubApi({
    ["GET /api/v1/my-tasks?state=done&limit=50"]: () => json(pageOf([task(3)], 2, "c+1")),
    [more]: () => json(pageOf([task(1)], 2, null)),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  expect(await screen.findByText("1 of 2 shown")).toBeTruthy();
  setSessionToken("csrf-rotated");
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(screen.queryByText("1 of 2 shown")).toBeNull());
  expect(callsTo(fetchMock, more)).toHaveLength(0);
  expect(screen.queryByText("T-1")).toBeNull();
});

// AC15: a filter change drops the answer of the old filter, also a late Load more
test("an answer of an old filter changes nothing", async () => {
  const late = deferred();
  const lateMore = deferred();
  const done = "GET /api/v1/my-tasks?state=todo&state=in_progress&state=blocked&state=done&limit=50";
  stubApi({
    [LIST]: () => json(pageOf([task(5)], 2, "c1")),
    ["GET /api/v1/my-tasks?limit=50&cursor=c1"]: () => lateMore.promise,
    [done]: () => late.promise,
    [`GET /api/v1/my-tasks?team=${DATA.id}&limit=50`]: () => json(pageOf([task(8)])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-5"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  fireEvent.click(await screen.findByRole("checkbox", { name: "Data" }));
  await waitFor(() => expect(rows()).toEqual(["T-8"]));
  await act(async () => {
    late.resolve(json(pageOf([task(6)])));
    lateMore.resolve(json(pageOf([task(4)], 2, null)));
  });
  expect(rows()).toEqual(["T-8"]);
});

// AC15 (packet 019 rule): nothing applies after the page closed, and a late 401 still ends the
// session
test("a closed page applies nothing, but a late 401 ends the session", async () => {
  const late = deferred();
  stubApi({ [LIST]: () => late.promise, [OPTIONS]: () => json(OPTION_BODY) });
  const { onSignedOut, unmount } = renderPage();
  await waitFor(() => expect(screen.getByText("Loading.")).toBeTruthy());
  unmount();
  await act(async () => {
    late.resolve(json({ type: "unauthenticated" }, 401));
  });
  expect(onSignedOut).toHaveBeenCalledTimes(1);
});

// AC14 (AC8): a hidden or missing team or project names the cause
test("a 422 shows the filter message", async () => {
  window.history.replaceState(null, "", `/my-tasks?project=${PROJECT_ID}`);
  stubApi({
    [`GET /api/v1/my-tasks?project=${PROJECT_ID}&limit=50`]: () =>
      json({ type: "invalid_reference", title: "x", status: 422 }, 422),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "A filter is not available. Clear filters to see your tasks.",
  );
});

// AC15: all user text renders as text
test("titles render as text", async () => {
  const title = '<img src=x onerror="alert(1)">';
  stubApi({ [LIST]: () => json(pageOf([task(1, { title })])), [OPTIONS]: () => json(OPTION_BODY) });
  renderPage();
  expect(await screen.findByRole("link", { name: title })).toBeTruthy();
  expect(document.querySelector("img")).toBeNull();
});

// Review round 2 (AC14, AC15): a Load more during a filter reload never sends the old cursor with
// the new filters. A late 400 of such a request cannot replace the new results.
const EVERY_STATE = "GET /api/v1/my-tasks?state=todo&state=in_progress&state=blocked&state=done&limit=50";

test("Load more waits while a filter reload is in flight", async () => {
  const reload = deferred();
  const mixed = `${EVERY_STATE}&cursor=c1`;
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(5)], 2, "c1")),
    [EVERY_STATE]: () => reload.promise,
    [mixed]: () => json({ type: "invalid_cursor", title: "x", status: 400 }, 400),
    ["GET /api/v1/my-tasks?limit=50&cursor=c1"]: () => json(pageOf([task(4)], 2, null)),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-5"]));
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  await waitFor(() => expect(callsTo(fetchMock, EVERY_STATE)).toHaveLength(1));
  const more = screen.getByRole("button", { name: "Load more" }) as HTMLButtonElement;
  expect(more.disabled).toBe(true);
  fireEvent.click(more);
  await act(async () => {
    reload.resolve(json(pageOf([task(9, { status: "done" })])));
  });
  await waitFor(() => expect(rows()).toEqual(["T-9"]));
  expect(callsTo(fetchMock, mixed)).toHaveLength(0);
  expect(callsTo(fetchMock, "GET /api/v1/my-tasks?limit=50&cursor=c1")).toHaveLength(0);
  expect(screen.queryByRole("alert")).toBeNull();
});

// Review round 2: a Load more that started before a filter change sends the old filters with its
// cursor. Its late 400 after the new 200 changes nothing and shows no error.
test("a late Load more 400 of an old filter changes nothing", async () => {
  const more = deferred();
  const oldMore = "GET /api/v1/my-tasks?limit=50&cursor=c1";
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(5)], 2, "c1")),
    [oldMore]: () => more.promise,
    [EVERY_STATE]: () => json(pageOf([task(9, { status: "done" })])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-5"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(callsTo(fetchMock, oldMore)).toHaveLength(1));
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  await waitFor(() => expect(rows()).toEqual(["T-9"]));
  await act(async () => {
    more.resolve(json({ type: "invalid_cursor", title: "x", status: 400 }, 400));
  });
  expect(rows()).toEqual(["T-9"]);
  expect(screen.queryByRole("alert")).toBeNull();
});

// Review round 2: the hook itself refuses Load more while a replacement load is in flight, also
// when a caller ignores the disabled button
test("the hook sends no Load more while a reload is in flight", async () => {
  const reload = deferred();
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(5)], 2, "c1")),
    ["GET /api/v1/my-tasks?limit=50&cursor=c1"]: () => json(pageOf([task(4)], 2, null)),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  const { result } = renderHook(() => useMyTasks(DEFAULT_MY_FILTERS, vi.fn()));
  await waitFor(() => expect(result.current.result?.kind).toBe("ok"));
  fetchMock.mockImplementationOnce(() => reload.promise);
  let pending: Promise<void> = Promise.resolve();
  act(() => {
    pending = result.current.reload("user");
  });
  await act(async () => {
    await result.current.loadMore();
  });
  expect(callsTo(fetchMock, "GET /api/v1/my-tasks?limit=50&cursor=c1")).toHaveLength(0);
  await act(async () => {
    reload.resolve(json(pageOf([task(5)], 2, "c1")));
    await pending;
  });
  await act(async () => {
    await result.current.loadMore();
  });
  expect(callsTo(fetchMock, "GET /api/v1/my-tasks?limit=50&cursor=c1")).toHaveLength(1);
});

// Final round (AC14, AC15): the pending Load more belongs to the page that sent it. After filter B
// loads, its next page works while the Load more of filter A still waits. The late answer of A
// neither changes the results of B nor clears the pending state of B.
test("a pending Load more of an old filter does not block or clear the new one", async () => {
  const oldMore = deferred();
  const newMore = deferred();
  const fetchMock = stubApi({
    [LIST]: () => json(pageOf([task(5)], 2, "a1")),
    ["GET /api/v1/my-tasks?limit=50&cursor=a1"]: () => oldMore.promise,
    [EVERY_STATE]: () => json(pageOf([task(9, { status: "done" })], 2, "b1")),
    [`${EVERY_STATE}&cursor=b1`]: () => newMore.promise,
    [OPTIONS]: () => json(OPTION_BODY),
  });
  renderPage();
  await waitFor(() => expect(rows()).toEqual(["T-5"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(callsTo(fetchMock, "GET /api/v1/my-tasks?limit=50&cursor=a1")).toHaveLength(1));
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  await waitFor(() => expect(rows()).toEqual(["T-9"]));
  const more = () => screen.getByRole("button", { name: "Load more" }) as HTMLButtonElement;
  await waitFor(() => expect(more().disabled).toBe(false));
  fireEvent.click(more());
  await waitFor(() => expect(callsTo(fetchMock, `${EVERY_STATE}&cursor=b1`)).toHaveLength(1));
  expect(more().disabled).toBe(true);
  await act(async () => {
    oldMore.resolve(json(pageOf([task(4)], 2, null)));
  });
  expect(rows()).toEqual(["T-9"]);
  expect(more().disabled).toBe(true);
  await act(async () => {
    newMore.resolve(json(pageOf([task(8, { status: "done" })], 2, null)));
  });
  await waitFor(() => expect(rows()).toEqual(["T-9", "T-8"]));
  expect(screen.queryByRole("button", { name: "Load more" })).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});

// Packet 123 (KX-11, DEC-24): My tasks has no sort control, also with organisation fields present
// and with a custom field sort in the address. The field list answers two sortable organisation
// fields. The page reads its own controls (state, origin, team and project), as the control.
test("AT-97.41: My tasks offers no sort by a custom field", async () => {
  const points = fieldOf({ key: "f_aaaa05", label: "Points", type: "number" });
  const level = fieldOf({ key: "f_aaaa01", label: "Level", type: "single_select", settings: { options: [] } });
  window.history.replaceState(null, "", "/my-tasks?sort=cf.f_aaaa05&dir=asc");
  const fetchMock = stubApi({
    "GET /api/v1/me": () => json(CONTRIBUTOR),
    "GET /api/v1/projects?limit=200": () => json({ items: [], total: 0, next_cursor: null }),
    [ORG_ACTIVE]: fieldList([points, level]),
    [LIST]: () => json(pageOf([task(1)])),
    [OPTIONS]: () => json(OPTION_BODY),
  });
  render(<App />);
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  const page = screen.getByRole("region", { name: "My tasks" });
  expect(await within(page).findByRole("checkbox", { name: "Data" })).toBeTruthy();
  const origin = within(page).getByLabelText("Work origin") as HTMLSelectElement;
  expect([...origin.options].map((each) => each.textContent)).toEqual(["Any", "Project work", "Operational work"]);
  expect(within(page).getAllByRole("combobox")).toEqual([origin]);
  expect(within(page).queryByLabelText(/sort|direction/i)).toBeNull();
  const offered = [...page.querySelectorAll("button, option, label, legend")].map((each) => each.textContent ?? "");
  for (const name of ["Points", "Level", "Sort", "Direction"]) {
    expect(offered.filter((text) => text.includes(name))).toEqual([]);
  }
  const reads = fetchMock.mock.calls.map(([input]) => String(input)).filter((path) => path.startsWith("/api/v1/my-tasks?"));
  expect(reads).toEqual(["/api/v1/my-tasks?limit=50"]);
});
