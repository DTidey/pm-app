// Packet 031: the inbox page (NT-01-NT-03, AC-21), its paging, Mark read, Mark all read and the
// count-based reload of build-plan condition 1 of DEC-45 (late notifications, AT-64).
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { setSessionToken } from "./api";
import { Inbox } from "./Inbox";
import type { InboxItem } from "./notificationsApi";
import { mergeById } from "./useInbox";
import { CONTRIBUTOR, READ_TOKEN, callsTo, deferred, headersOf, json, page, settle, stubApi } from "./testSupport";

const ALL = "GET /api/v1/me/notifications?state=all&limit=50";
const UNREAD = "GET /api/v1/me/notifications?state=unread&limit=50";
const READ_ALL = "POST /api/v1/me/notifications/read-all";

function note(n: number, extra: Partial<InboxItem> = {}): InboxItem {
  return {
    id: `0190e000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    kind: "assignment",
    to_state: null,
    created_at: `2026-12-10T10:${String(n).padStart(2, "0")}:00Z`,
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`, display_id: `T-${n}`, title: `Task ${n}` },
    ...extra,
  };
}

const readPath = (n: number) => `POST /api/v1/me/notifications/${note(n).id}/read`;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderInbox() {
  const navigate = vi.fn();
  const onSignedOut = vi.fn<() => void>();
  const onCountChanged = vi.fn<() => void>();
  const onAccessLost = vi.fn<() => void>();
  const view = render(
    <Inbox
      me={CONTRIBUTOR}
      navigate={navigate}
      onSignedOut={onSignedOut}
      onCountChanged={onCountChanged}
      onAccessLost={onAccessLost}
    />,
  );
  return { navigate, onSignedOut, onCountChanged, onAccessLost, unmount: view.unmount };
}

function states(): string[] {
  return [...document.querySelectorAll(".inbox .inbox-state")].map((element) => element.textContent ?? "");
}

function rows(): string[] {
  return [...document.querySelectorAll(".inbox .card-id")].map((element) => element.textContent ?? "");
}

// NT-01, NT-03: newest first, the actor, the task link, the time and the unread state as text.
// Opening the inbox refreshes the count (NT-03).
test("lists the notifications with a direct task link", async () => {
  const fetchMock = stubApi({ [ALL]: () => json(page([note(3), note(2, { read: true })])) });
  const { navigate, onCountChanged } = renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-2"]));
  expect(screen.getByRole("heading", { name: "Inbox" })).toBeTruthy();
  expect(screen.getAllByText("Grace Hopper assigned you to", { exact: false })).toHaveLength(2);
  expect(states()).toEqual(["Unread", "Read"]);
  expect(screen.getByText("2026-12-10 10:03 UTC")).toBeTruthy();
  expect(screen.getAllByRole("button", { name: /^Mark read/ })).toHaveLength(1);
  const link = screen.getByRole("link", { name: "Task 2" });
  expect(link.getAttribute("href")).toBe(`/tasks/${note(2).task.id}`);
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(`/tasks/${note(2).task.id}`);
  expect(headersOf(callsTo(fetchMock, ALL)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  expect(onCountChanged).toHaveBeenCalledTimes(1);
});

// Packet 088 (NT-01, DEC-42.3, spec 065 section c): the words of the status and comment kinds. A
// status row names the destination state of its event. Each row links to its task. No row shows
// comment text (NT-02).
test("labels the status and comment kinds (NT-01, AT-64)", async () => {
  const moved = note(5, { kind: "status", to_state: "blocked" });
  const commented = note(4, { kind: "comment" });
  stubApi({ [ALL]: () => json(page([moved, commented, note(3)])) });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4", "T-3"]));
  const texts = [...document.querySelectorAll(".inbox li > p:nth-child(2)")].map((element) => element.textContent);
  expect(texts).toEqual([
    "Grace Hopper moved T-5 to Blocked: Task 5",
    "Grace Hopper commented on T-4 Task 4",
    "Grace Hopper assigned you to T-3 Task 3",
  ]);
  for (const n of [5, 4]) {
    expect(screen.getByRole("link", { name: `Task ${n}` }).getAttribute("href")).toBe(`/tasks/${note(n).task.id}`);
  }
});

// Packet 088 adversarial: each state has its own label. An unnamed actor keeps the fallback name.
test.each([
  ["todo", "To Do"],
  ["in_progress", "In Progress"],
  ["done", "Done"],
] as const)("a status row to %s names %s", async (state, label) => {
  const moved = note(6, { kind: "status", to_state: state, actor: { id: "0190d000-0000-7000-8000-000000000008", name: "" } });
  stubApi({ [ALL]: () => json(page([moved])) });
  renderInbox();
  expect(await screen.findByText(`An unnamed user moved`, { exact: false })).toBeTruthy();
  expect(document.querySelector(".inbox li > p:nth-child(2)")?.textContent).toBe(
    `An unnamed user moved T-6 to ${label}: Task 6`,
  );
});

// NT-03: the Unread filter, and an empty state for each filter
test("the Unread filter and the empty states", async () => {
  stubApi({ [ALL]: () => json(page([])), [UNREAD]: () => json(page([])) });
  renderInbox();
  expect(await screen.findByText("No notifications.")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Show"), { target: { value: "unread" } });
  expect(await screen.findByText("No unread notifications.")).toBeTruthy();
});

test("a failed load shows an alert and Try again loads again", async () => {
  let calls = 0;
  stubApi({ [ALL]: () => (++calls === 1 ? json({}, 500) : json(page([note(1)]))) });
  renderInbox();
  expect((await screen.findByRole("alert")).textContent).toBe("Your notifications could not be loaded.");
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
});

// AC-21: a Portfolio viewer gets the normal denial
test("a 403 names the role", async () => {
  stubApi({ [ALL]: () => json({ type: "forbidden" }, 403) });
  renderInbox();
  expect((await screen.findByRole("alert")).textContent).toBe("The inbox is not available for your role.");
});

test("Load more appends the next page", async () => {
  const more = `${ALL}&cursor=c%2B1`;
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(5), note(4)], "c+1", 3)),
    [more]: () => json(page([note(3)], null, 3)),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4", "T-3"]));
  expect(screen.queryByRole("button", { name: "Load more" })).toBeNull();
  expect(screen.getByText("3 of 3 shown")).toBeTruthy();
  // Packet 032 round 4: the load reads the row after the page in the background, then Load more
  // reads the page as a user action.
  expect(headersOf(callsTo(fetchMock, more)[0])).toEqual(READ_TOKEN);
  expect(headersOf(callsTo(fetchMock, more)[1])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

// Packet 051 round 2 (finding 1): Load more stays in the session that read the shown page.
test("Load more sends nothing after the session token changed", async () => {
  const more = `${ALL}&cursor=c%2B1`;
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(5), note(4)], "c+1", 3)),
    [more]: () => json(page([note(3)], null, 3)),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4"]));
  setSessionToken("csrf-rotated");
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(screen.queryByText("2 of 3 shown")).toBeNull());
  // Packet 032 round 4: only the background read of the load, before the token changed.
  expect(callsTo(fetchMock, more)).toHaveLength(1);
  expect(screen.queryByText("T-3")).toBeNull();
});

// Adversarial: a row that a later page repeats shows once
test("a row repeated on the next page shows once", async () => {
  stubApi({
    [ALL]: () => json(page([note(5), note(4)], "c1")),
    [`${ALL}&cursor=c1`]: () => json(page([note(4), note(3)])),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4", "T-3"]));
});

// NT-03: Mark read is a user action with the CSRF token. The row shows read, the count refreshes
test("Mark read marks the row and refreshes the count", async () => {
  // Round 4: the mark reads the list again. The server then lists the row as read.
  let reads = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(2)])) : json(page([note(2, { read: true })]))),
    [readPath(2)]: () => new Response(null, { status: 204 }),
  });
  const { onCountChanged } = renderInbox();
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(states()).toEqual(["Read"]));
  expect(screen.queryByRole("button", { name: /^Mark read/ })).toBeNull();
  expect(headersOf(callsTo(fetchMock, readPath(2))[0])).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
  });
  expect(onCountChanged).toHaveBeenCalledTimes(2);
});

// NT-02: a 404 means the row is gone or its task is not readable now. The row leaves the list.
test("Mark read of a row that is gone drops the row", async () => {
  // Round 3: the 404 reads the list again. The server no longer lists the row.
  let reads = 0;
  stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(2), note(1)])) : json(page([note(1)]))),
    [readPath(2)]: () => json({ type: "not_found" }, 404),
  });
  const { onCountChanged } = renderInbox();
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  expect(screen.getByText("1 of 1 shown")).toBeTruthy();
  expect(onCountChanged).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("alert")).toBeNull();
});

// Round 2 (NT-03): a 404 that removes the last shown row while more rows exist does not show the
// empty state. The inbox reads again from the top, without the cursor of the removed row, so the
// next rows show and stay reachable.
test("a 404 on the last shown row reads again from the top and shows the next rows", async () => {
  let reads = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(2)], "c+2", 2)) : json(page([note(1)], null, 1))),
    [`${ALL}&cursor=c%2B2`]: () => json(page([note(1)], null, 2)),
    [readPath(2)]: () => json({ type: "not_found" }, 404),
  });
  renderInbox();
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  expect(screen.queryByText("No notifications.")).toBeNull();
  // Packet 032 round 4: one background read of the row after the page, at the load. The refresh
  // does not use the old cursor.
  expect(callsTo(fetchMock, `${ALL}&cursor=c%2B2`)).toHaveLength(1);
  expect(headersOf(callsTo(fetchMock, ALL)[1])).toEqual(READ_TOKEN);
});

// Round 2 (NT-03): the empty state shows only when no next page exists
test("an empty page with a next cursor shows Load more, not the empty state", async () => {
  // Packet 032 round 4: the load also reads the row after the page.
  stubApi({ [ALL]: () => json(page([], "c+9", 4)), [`${ALL}&cursor=c%2B9`]: () => json(page([], null, 4)) });
  renderInbox();
  expect(await screen.findByRole("button", { name: "Load more" })).toBeTruthy();
  expect(screen.queryByText("No notifications.")).toBeNull();
});

// Round 3 (NT-02, AC-29): a 404 on Mark read invalidates every pending read, also on a page with
// no next cursor. An older filter-change load that answers later with the revoked row does not
// bring it back. The inbox reads the active filter again.
test("a 404 drops a pending filter load, so the revoked row does not come back", async () => {
  const oldLoad = deferred();
  let unreadReads = 0;
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(2)])),
    [UNREAD]: () => (++unreadReads === 1 ? oldLoad.promise : json(page([]))),
    [readPath(2)]: () => json({ type: "not_found" }, 404),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2"]));
  fireEvent.change(screen.getByLabelText("Show"), { target: { value: "unread" } });
  await waitFor(() => expect(callsTo(fetchMock, UNREAD)).toHaveLength(1));
  fireEvent.click(screen.getByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(rows()).toEqual([]));
  await act(async () => {
    oldLoad.resolve(json(page([note(2)])));
  });
  expect(screen.queryByText("Task 2")).toBeNull();
  expect(rows()).toEqual([]);
  expect(await screen.findByText("No unread notifications.")).toBeTruthy();
  expect(callsTo(fetchMock, UNREAD)).toHaveLength(2);
});

// Round 3 (NT-02, AC-29): a 403 on Mark read (the role changed) clears the rows and labels at
// once, drops pending reads and asks the app shell to check the session again.
test("a 403 on Mark read clears the rows before any new answer", async () => {
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(2), note(1)])),
    [readPath(2)]: () => json({ type: "forbidden" }, 403),
  });
  const { onAccessLost } = renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  fireEvent.click(screen.getByRole("button", { name: "Mark read: T-2 Task 2" }));
  expect(await screen.findByText("The inbox is not available for your role.")).toBeTruthy();
  expect(rows()).toEqual([]);
  expect(screen.queryByText("Task 1")).toBeNull();
  expect(screen.queryByText("Grace Hopper", { exact: false })).toBeNull();
  expect(onAccessLost).toHaveBeenCalledTimes(1);
  expect(callsTo(fetchMock, ALL)).toHaveLength(1);
});

// Round 3: a 403 on Mark all read clears the rows in the same way
test("a 403 on Mark all read clears the rows", async () => {
  stubApi({
    [ALL]: () => json(page([note(2)])),
    [READ_ALL]: () => json({ type: "forbidden" }, 403),
  });
  const { onAccessLost } = renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2"]));
  fireEvent.click(screen.getByRole("button", { name: "Mark all read" }));
  expect(await screen.findByText("The inbox is not available for your role.")).toBeTruthy();
  expect(rows()).toEqual([]);
  expect(onAccessLost).toHaveBeenCalledTimes(1);
});

// Round 4 (NT-03, PM-50 A): in the Unread view a successful Mark read reads the active filter
// again. The row leaves the list and the total drops.
test("Mark read in the Unread view removes the row and lowers the total", async () => {
  let reads = 0;
  stubApi({
    [ALL]: () => json(page([note(2), note(1)])),
    [UNREAD]: () => (++reads === 1 ? json(page([note(2), note(1)])) : json(page([note(1)]))),
    [readPath(2)]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  fireEvent.change(screen.getByLabelText("Show"), { target: { value: "unread" } });
  await waitFor(() => expect(screen.getByText("2 of 2 shown")).toBeTruthy());
  fireEvent.click(screen.getByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  expect(screen.getByText("1 of 1 shown")).toBeTruthy();
});

// Round 4 (PM-50 A): a filter load that started before a successful Mark read answers later with
// the row still unread. The old answer changes nothing, because the mark starts a new generation.
test("a filter load that answers after a successful Mark read changes nothing", async () => {
  const oldLoad = deferred();
  let unreadReads = 0;
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(2), note(1)])),
    [UNREAD]: () => (++unreadReads === 1 ? oldLoad.promise : json(page([note(1)]))),
    [readPath(2)]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2", "T-1"]));
  fireEvent.change(screen.getByLabelText("Show"), { target: { value: "unread" } });
  await waitFor(() => expect(callsTo(fetchMock, UNREAD)).toHaveLength(1));
  fireEvent.click(screen.getByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(callsTo(fetchMock, UNREAD)).toHaveLength(2));
  await waitFor(() => expect(rows()).toEqual(["T-1"]));
  await act(async () => {
    oldLoad.resolve(json(page([note(2), note(1)])));
  });
  expect(rows()).toEqual(["T-1"]);
  expect(screen.queryByRole("button", { name: "Mark read: T-2 Task 2" })).toBeNull();
});

// Round 4 (SES-01 item 3): the read after a mark is automatic, so it carries no activity marker.
// The mark itself is a user action and carries it.
test("the read after a successful Mark read carries no activity marker", async () => {
  let reads = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(2)])) : json(page([note(2, { read: true })]))),
    [readPath(2)]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-2"]));
  fireEvent.click(screen.getByRole("button", { name: "Mark read: T-2 Task 2" }));
  await waitFor(() => expect(callsTo(fetchMock, ALL)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, ALL)[1])["X-PM-Interaction"]).toBeUndefined();
  expect(headersOf(callsTo(fetchMock, readPath(2))[0])["X-PM-Interaction"]).toBe("user");
});

test("a failed Mark read shows an alert and keeps the row unread", async () => {
  stubApi({ [ALL]: () => json(page([note(2)])), [readPath(2)]: () => json({}, 500) });
  renderInbox();
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-2 Task 2" }));
  expect((await screen.findByRole("alert")).textContent).toContain("could not be marked read");
  expect(states()).toEqual(["Unread"]);
});

// Adversarial: a second click while the first Mark read is pending sends no second request
test("a double click on Mark read sends one request", async () => {
  const held = deferred();
  let reads = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(2)])) : json(page([note(2, { read: true })]))),
    [readPath(2)]: () => held.promise,
  });
  renderInbox();
  const button = await screen.findByRole("button", { name: "Mark read: T-2 Task 2" });
  fireEvent.click(button);
  fireEvent.click(button);
  expect(callsTo(fetchMock, readPath(2))).toHaveLength(1);
  await act(async () => held.resolve(new Response(null, { status: 204 })));
  await waitFor(() => expect(states()).toEqual(["Read"]));
  expect(callsTo(fetchMock, readPath(2))).toHaveLength(1);
});

// Build-plan condition 1 (AT-64): after Mark all read the list reloads from the top. A row that
// committed late, with a created_at below the old bottom row, shows once. The reload is
// background traffic and never asks for rows newer than the old top row.
test("Mark all read reloads from the top and shows a late commit below the cutoff", async () => {
  const late = note(1, { created_at: "2026-12-10T09:00:00Z" });
  let reads = 0;
  const fetchMock = stubApi({
    [ALL]: () =>
      ++reads === 1
        ? json(page([note(3), note(2)]))
        : json(page([note(3, { read: true }), note(2, { read: true }), { ...late, read: true }])),
    [READ_ALL]: () => new Response(null, { status: 204 }),
  });
  const { onCountChanged } = renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-2"]));
  fireEvent.click(screen.getByRole("button", { name: "Mark all read" }));
  await waitFor(() => expect(rows()).toEqual(["T-3", "T-2", "T-1"]));
  expect(states()).toEqual(["Read", "Read", "Read"]);
  const reloads = callsTo(fetchMock, ALL);
  expect(reloads).toHaveLength(2);
  expect(headersOf(reloads[1])).toEqual(READ_TOKEN);
  expect(headersOf(callsTo(fetchMock, READ_ALL)[0])).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
  });
  expect(onCountChanged).toHaveBeenCalledTimes(2);
});

// Build-plan condition 1: the reload reads pages from the top until it holds at least as many
// rows as the list showed, and takes the cursor of the last page that it read.
test("the reload reads pages until it holds the shown count", async () => {
  // Round 3: every page is newest first. The late row (09:00) sorts below T-3 (10:03).
  const late = note(1, { created_at: "2026-12-10T09:00:00Z" });
  const oldest = note(9, { created_at: "2026-12-10T08:00:00Z" });
  let firstPages = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++firstPages === 1 ? json(page([note(5), note(4)], "a1")) : json(page([note(5), note(4)], "r1"))),
    [`${ALL}&cursor=a1`]: () => json(page([note(3)])),
    [`${ALL}&cursor=r1`]: () => json(page([note(3), late], "r2", 5)),
    [`${ALL}&cursor=r2`]: () => json(page([oldest], null, 5)),
    [READ_ALL]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4", "T-3"]));
  fireEvent.click(screen.getByRole("button", { name: "Mark all read" }));
  // Packet 032 round 4: the loaded range ended the list, so the refresh reads to the end and shows
  // every row, also the late row and the older one. No row repeats.
  await waitFor(() => expect(rows()).toEqual(["T-5", "T-4", "T-3", "T-1", "T-9"]));
  expect(callsTo(fetchMock, `${ALL}&cursor=r1`)).toHaveLength(1);
  expect(callsTo(fetchMock, `${ALL}&cursor=r2`)).toHaveLength(1);
  expect(screen.queryByRole("button", { name: "Load more" })).toBeNull();
});

// Round 3 (condition 1): a full first page, then a notification commits below its bottom cutoff.
// The refresh reads one page from the top and takes the new cursor. Load more then shows the late
// row exactly once, and no row repeats.
test("a late commit below a full page shows once after the refresh and Load more", async () => {
  const at = (minutes: number) => new Date(Date.UTC(2026, 11, 10, 12, 0) - minutes * 60_000).toISOString();
  const full = Array.from({ length: 50 }, (_, index) => note(100 + index, { created_at: at(index) }));
  const late = note(1, { created_at: at(60) });
  const older = note(2, { created_at: at(90) });
  let firstPages = 0;
  const fetchMock = stubApi({
    [ALL]: () => (++firstPages === 1 ? json(page(full, "a1", 51)) : json(page(full, "r1", 52))),
    [`${ALL}&cursor=a1`]: () => json(page([older], null, 51)),
    [`${ALL}&cursor=r1`]: () => json(page([late, older], null, 52)),
    [READ_ALL]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toHaveLength(50));
  fireEvent.click(screen.getByRole("button", { name: "Mark all read" }));
  await waitFor(() => expect(callsTo(fetchMock, ALL)).toHaveLength(2));
  // Packet 032 round 4: the load saved the row after the page (T-2). The refresh shows every row
  // above it, so the late row shows at once.
  await waitFor(() => expect(screen.getByText("51 of 52 shown")).toBeTruthy());
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  await waitFor(() => expect(rows()).toHaveLength(52));
  const shown = rows();
  expect(new Set(shown).size).toBe(52);
  expect(shown.filter((id) => id === "T-1")).toHaveLength(1);
  expect(shown.slice(-2)).toEqual(["T-1", "T-2"]);
  expect(callsTo(fetchMock, `${ALL}&cursor=a1`)).toHaveLength(2);
});

// Adversarial: an older load that answers after a newer filter change changes nothing
test("a late answer of the old filter does not replace the new list", async () => {
  const held = deferred();
  stubApi({ [ALL]: () => held.promise, [UNREAD]: () => json(page([note(7)])) });
  renderInbox();
  fireEvent.change(screen.getByLabelText("Show"), { target: { value: "unread" } });
  await waitFor(() => expect(rows()).toEqual(["T-7"]));
  await act(async () => held.resolve(json(page([note(8), note(9)]))));
  expect(rows()).toEqual(["T-7"]);
});

// Adversarial: a Load more that answers after Mark all read started its reload changes nothing
test("a Load more answer after a reload started is dropped", async () => {
  const more = deferred();
  let reads = 0;
  stubApi({
    [ALL]: () => (++reads === 1 ? json(page([note(5)], "m1")) : json(page([note(5, { read: true })]))),
    [`${ALL}&cursor=m1`]: () => more.promise,
    [READ_ALL]: () => new Response(null, { status: 204 }),
  });
  renderInbox();
  await waitFor(() => expect(rows()).toEqual(["T-5"]));
  fireEvent.click(screen.getByRole("button", { name: "Load more" }));
  fireEvent.click(screen.getByRole("button", { name: "Mark all read" }));
  await waitFor(() => expect(states()).toEqual(["Read"]));
  await act(async () => more.resolve(json(page([note(4)]))));
  expect(rows()).toEqual(["T-5"]);
});

// A 401 from the list or from a mark reaches the app shell
test.each([
  ["the list", { [ALL]: () => json({}, 401) }, null],
  ["Mark read", { [ALL]: () => json(page([note(2)])), [readPath(2)]: () => json({}, 401) }, "Mark read: T-2 Task 2"],
  ["Mark all read", { [ALL]: () => json(page([note(2)])), [READ_ALL]: () => json({}, 401) }, "Mark all read"],
])("a 401 from %s signs out", async (_name, handlers, button) => {
  stubApi(handlers);
  const { onSignedOut } = renderInbox();
  if (button !== null) {
    fireEvent.click(await screen.findByRole("button", { name: button }));
  }
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
});

test("mergeById keeps the first copy of each ID in order", () => {
  expect(mergeById([note(3), note(2)], [note(2, { read: true }), note(1)]).map((n) => [n.id, n.read])).toEqual([
    [note(3).id, false],
    [note(2).id, false],
    [note(1).id, false],
  ]);
});

// Packet 051 round 3 (finding 3): a write keeps the session of its start. When the tab applied
// another token during the write, the write result still shows, but no inbox read and no count
// refresh go out with the new token.
test.each(["Mark all read", "Mark read: T-2 Task 2"])("%s during a token change sends no follow-up read", async (button) => {
  const held = deferred();
  const fetchMock = stubApi({
    [ALL]: () => json(page([note(2)])),
    [READ_ALL]: () => held.promise,
    [readPath(2)]: () => held.promise,
  });
  const { onCountChanged } = renderInbox();
  fireEvent.click(await screen.findByRole("button", { name: button }));
  await waitFor(() => expect(fetchMock.mock.calls.length).toBe(2));
  setSessionToken("csrf-rotated");
  await act(async () => held.resolve(new Response(null, { status: 204 })));
  await settle();
  expect(callsTo(fetchMock, ALL)).toHaveLength(1);
  expect(onCountChanged).toHaveBeenCalledTimes(1); // only the count refresh of the opening
  expect(screen.queryByRole("alert")).toBeNull();
});
