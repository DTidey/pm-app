// Packet 015 AC9, review round 4: the negative control of the N-017 leak check. Static pages,
// served by Playwright itself through a route, so the control needs no stack and no network.
// It proves that a frame with only the user bar fails the check, also when the page clears it a
// frame later, and that the signed-out shell passes.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import {
  type HistoryWrite,
  SEED,
  addressProblems,
  focusLeaks,
  historyWriteProblems,
  purgeIndex,
  restoreFrameProblems,
  returnStateProblems,
} from "./browser-state";
import {
  type CacheDelete,
  type CacheNames,
  type RecorderOptions,
  type Snapshot,
  cacheEvidence,
  historyProblems,
  navigationRenderProblems,
  recordFirstFrames,
  renderAcrossNavigation,
  storageProblems,
  waitForCacheAnswers,
  waitForWatch,
} from "./first-frame";
import { type Report, forbiddenTexts, installRecorder, leakingReports } from "./leaks";
import { SIGN_OUT, SIGNED_IN_PREFIX, USERS } from "./support";

const ORIGIN = "https://leak-check.invalid";
const person = USERS.contributor;
// No project name and no task title: only the signed-in texts are forbidden.
const forbidden = forbiddenTexts(person, []);

// The signed-out shell of web/src/App.tsx.
const SIGNED_OUT_SHELL = '<h1>pm-app</h1><p><a href="/auth/login">Sign in</a></p>';
// The user bar of web/src/App.tsx, built from the constants of the sign-in steps.
const USER_BAR =
  `<h1>pm-app</h1><div class="user-bar"><p>${SIGNED_IN_PREFIX} ` +
  `<strong>${person.username}</strong> (${person.role})</p>` +
  `<button type="button">${SIGN_OUT}</button></div>`;
// The user bar for one frame, then the signed-out shell: a short flash of signed-in content.
const FLASH_SCRIPT =
  "<script>requestAnimationFrame(() => requestAnimationFrame(() => {" +
  `document.body.innerHTML = ${JSON.stringify(`<main>${SIGNED_OUT_SHELL}</main>`)};` +
  "}));</script>";

// Packet 034 round 2: a search field that shows an old term for one frame, then clears. The
// term is only in the field value, never in innerText.
const OLD_TERM = "old filter term";
const FIELD_FLASH_SCRIPT =
  "<script>requestAnimationFrame(() => requestAnimationFrame(() => {" +
  'document.getElementsByTagName("input")[0].value = "";' +
  "}));</script>";

// Round 3: an existing empty field that a script fills for a few frames, then clears. Only the
// value property changes: no attribute, no node and no event.
const SCRIPT_TERM = "term set by a script";
const FIELD_SET_CLEAR_SCRIPT =
  "<script>const field = document.getElementsByTagName(\"input\")[0];" +
  "requestAnimationFrame(() => requestAnimationFrame(() => {" +
  `field.value = ${JSON.stringify(SCRIPT_TERM)};` +
  "requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => {" +
  'field.value = "";' +
  "})));" +
  "}));</script>";

const PAGES: Record<string, string> = {
  "/field-set-clear": `<main><label>Search <input type="search" value=""></label></main>${FIELD_SET_CLEAR_SCRIPT}`,
  "/field-flash": `<main><label>Search <input type="search" value="${OLD_TERM}"></label></main>${FIELD_FLASH_SCRIPT}`,
  "/user-bar": `<main>${USER_BAR}</main>`,
  "/user-bar-flash": `<main>${USER_BAR}</main>${FLASH_SCRIPT}`,
  "/signed-out": `<main>${SIGNED_OUT_SHELL}</main>`,
};

async function serveStaticPages(context: BrowserContext): Promise<void> {
  await context.route(`${ORIGIN}/**`, (route) => {
    const body = PAGES[new URL(route.request().url()).pathname];
    return body === undefined
      ? route.fulfill({ status: 404, body: "" })
      : route.fulfill({ contentType: "text/html", body: `<!doctype html><body>${body}</body>` });
  });
}

async function record(page: Page, context: BrowserContext, path: string): Promise<Report[]> {
  const reports: Report[] = [];
  await installRecorder(context, reports, () => true);
  await serveStaticPages(context);
  await page.goto(`${ORIGIN}${path}`);
  // Wait for the report of the first painted frame, not for a fixed time.
  await expect.poll(() => reports.some((report) => report.event === "first-frame")).toBe(true);
  return reports;
}

test("a frame with only the user bar fails the leak check", async ({ page, context }) => {
  const reports = await record(page, context, "/user-bar");
  const found = leakingReports(reports, forbidden).flatMap((leak) => leak.found);
  for (const text of [SIGNED_IN_PREFIX, person.username, person.role, SIGN_OUT]) {
    expect(found, `the leak check finds "${text}"`).toContain(text);
  }
});

test("a user bar that clears after one frame still fails the leak check", async ({
  page,
  context,
}) => {
  const reports = await record(page, context, "/user-bar-flash");
  // The end state alone looks signed out. Only the recorded frames show the flash.
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText(SIGNED_IN_PREFIX)).toHaveCount(0);
  await expect.poll(() => reports.some((report) => report.text.includes("Sign in"))).toBe(true);
  expect(leakingReports(reports, forbidden)).not.toEqual([]);
});

test("the signed-out shell passes the leak check", async ({ page, context }) => {
  const reports = await record(page, context, "/signed-out");
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  expect(reports.length).toBeGreaterThan(0);
  expect(leakingReports(reports, forbidden)).toEqual([]);
});

// Packet 034: the negative control of the frame check of a tab that learns of a session end at
// its next focus (focusLeaks in browser-state.ts). Synthetic reports, no browser.
const userBar = `${SIGNED_IN_PREFIX} ${person.username} (${person.role})`;
const shownBefore = `pm-app\n${userBar}\nSign out\nData warehouse\nMap the source tables`;
const focusForbidden = forbiddenTexts(person, [
  "Data warehouse",
  "Map the source tables",
  "Fix the date parsing",
]);

function report(text: string): Report {
  return { event: "change", persisted: false, path: "/tasks/x", text };
}

test("a focus refresh that renders the view already shown passes the focus check", () => {
  const reports = [report(shownBefore), report("pm-app\nLoading."), report("pm-app\nSign in")];
  expect(focusLeaks(reports, focusForbidden, userBar, shownBefore)).toEqual([]);
});

test("a focus refresh that renders new data of A fails the focus check", () => {
  const reports = [report(`${shownBefore}\nFix the date parsing`), report("pm-app\nSign in")];
  const leaks = focusLeaks(reports, focusForbidden, userBar, shownBefore);
  const found = leaks.flatMap((leak) => leak.found);
  expect(found).toEqual(["Fix the date parsing"]);
});

test("any text of A after the first frame without the user bar fails the focus check", () => {
  const reports = [report("pm-app\nLoading."), report("pm-app\nSign in\nData warehouse")];
  const leaks = focusLeaks(reports, focusForbidden, userBar, shownBefore);
  const found = leaks.flatMap((leak) => leak.found);
  expect(found).toEqual(["Data warehouse"]);
});

test("a focus check over no report fails", () => {
  expect(focusLeaks([], focusForbidden, userBar, shownBefore)).not.toEqual([]);
});

test("a search field that shows an old term for one frame fails the leak check", async ({
  page,
  context,
}) => {
  const reports = await record(page, context, "/field-flash");
  // The end state alone looks clean. Only the recorded frames show the old term.
  await expect(page.getByRole("searchbox", { name: "Search" })).toHaveValue("");
  const leaks = leakingReports(reports, forbiddenTexts(person, [OLD_TERM]));
  expect(leaks.flatMap((leak) => leak.found)).toContain(OLD_TERM);
});

// Packet 034 round 2: an address may hold only the known query keys, each with its own values.
const ID = "0f0e0d0c-0b0a-4908-8706-050403020100";
const OTHER_ID = "019ae4c0-0000-7000-8000-000000000401";

test("addresses with known query keys and values pass the address check", () => {
  for (const address of [
    `https://pm.localhost/projects/${ID}?sort=title&dir=desc&assignment=people&assignee=${ID}`,
    `https://pm.localhost/my-tasks?state=todo&state=done&team=${ID}&project=${ID}&origin=project`,
    "https://pm.localhost/search",
  ]) {
    expect(addressProblems(address, ["Private budget"]), address).toEqual([]);
  }
});

test("a search term, a name or an unknown value in an address fails the address check", () => {
  for (const address of [
    "https://pm.localhost/search?q=confidential",
    "https://pm.localhost/my-tasks?state=confidential",
    "https://pm.localhost/projects?team=Private%20budget",
    "https://pm.localhost/projects?assignment=anyone",
    `https://pm.localhost/projects/${ID}?sort=title&dir=sideways`,
    "https://pm.localhost/tasks/Private%20budget",
    // Round 3: a route ID that is not a full ID, an unknown path and a fragment.
    "https://pm.localhost/projects/123",
    "https://pm.localhost/unknown",
    `https://pm.localhost/projects/${ID}#Private`,
  ]) {
    expect(addressProblems(address, ["Private budget"]), address).not.toEqual([]);
  }
});

test("a visibilitychange snapshot is not a leak, but the frame after it is", () => {
  const before: Report = { event: "visibilitychange", persisted: false, path: "/x", text: userBar };
  const after: Report = { event: "first-frame", persisted: false, path: "/x", text: userBar };
  expect(leakingReports([before], focusForbidden)).toEqual([]);
  expect(leakingReports([before, after], focusForbidden)).not.toEqual([]);
});

test("a script that sets and clears a field value across frames fails the leak check", async ({
  page,
  context,
}) => {
  const reports = await record(page, context, "/field-set-clear");
  await expect.poll(() => reports.some((report) => report.text.includes(SCRIPT_TERM))).toBe(true);
  await expect(page.getByRole("searchbox", { name: "Search" })).toHaveValue("");
  const leaks = leakingReports(reports, forbiddenTexts(person, [SCRIPT_TERM]));
  expect(leaks.flatMap((leak) => leak.found)).toContain(SCRIPT_TERM);
});

// Round 3: the history state of the app is null or the board return state with known keys.
test("a board return state with a full ID and a known query passes the state check", () => {
  expect(returnStateProblems(null, ["Private budget"])).toEqual([]);
  const state = { projectId: ID, query: `team=${ID}&sort=title&dir=asc` };
  expect(returnStateProblems(state, ["Private budget"])).toEqual([]);
});

test("a history state with data, an extra key or an unknown query fails the state check", () => {
  for (const state of [
    { projectId: ID, query: "", title: "Private budget" },
    { projectId: "P-12", query: "" },
    { projectId: ID, query: "q=confidential" },
    { projectId: ID },
    "Private budget",
  ]) {
    expect(returnStateProblems(state, ["Private budget"]), JSON.stringify(state)).not.toEqual([]);
  }
});

test("a history write check over no write fails, and a write with data fails", () => {
  expect(historyWriteProblems([], [])).not.toEqual([]);
  const write: HistoryWrite = {
    method: "pushState",
    url: `https://pm.localhost/projects/${ID}`,
    state: { projectId: ID, query: "q=Private%20budget" },
  };
  expect(historyWriteProblems([write], ["Private budget"])).not.toEqual([]);
});

// Round 4 (PM-33 A): a history write can name its account, a full ID, and nothing else.
test("an account stamp with a full ID passes, and any other account value fails", () => {
  expect(returnStateProblems({ account: ID }, [])).toEqual([]);
  expect(returnStateProblems({ account: ID, projectId: ID, query: "" }, [])).toEqual([]);
  for (const state of [{ account: "owner@example.invalid" }, { account: ID, title: "x" }]) {
    expect(returnStateProblems(state, []), JSON.stringify(state)).not.toEqual([]);
  }
});

// Packet 048: the task opening of packet 043 round 3 holds IDs only, always with its account. It
// passes with the account stamp, with or without a board return.
const ACCOUNT_B = "01a26c3f-e958-74ca-94d1-540f2a330c00";
const ACCOUNT_A = "01a26c3f-e958-74ca-94d1-540f2a330caa";
const TASK_PATH = `/tasks/${ID}`;

test("a task opening with full IDs passes the state check", () => {
  const opening = { openingTaskId: ID, openingProjectId: OTHER_ID, account: ACCOUNT_B };
  for (const state of [
    opening,
    { ...opening, openingProjectId: null },
    { ...opening, projectId: OTHER_ID, query: "sort=title&dir=asc" },
    { ...opening, projectId: OTHER_ID, query: "" },
  ]) {
    const context = { path: TASK_PATH, account: ACCOUNT_B, hidden: [ACCOUNT_A] };
    expect(returnStateProblems(state, ["Private budget"], context), JSON.stringify(state)).toEqual([]);
    expect(returnStateProblems(state, ["Private budget"], { path: TASK_PATH }), JSON.stringify(state)).toEqual([]);
  }
  const write: HistoryWrite = { method: "replaceState", url: `https://pm.localhost${TASK_PATH}`, state: opening };
  expect(historyWriteProblems([write], ["Private budget"])).toEqual([]);
  expect(historyWriteProblems([write], ["Private budget"], { account: ACCOUNT_B })).toEqual([]);
});

test("a task opening with data, a non-ID, a missing half or another task fails", () => {
  const stamp = { account: ACCOUNT_B };
  for (const state of [
    { ...stamp, openingTaskId: ID, openingProjectId: "Private budget" },
    { ...stamp, openingTaskId: "T-1", openingProjectId: OTHER_ID },
    { ...stamp, openingTaskId: ID, openingProjectId: "P-12" },
    { ...stamp, openingTaskId: ID },
    { ...stamp, openingProjectId: OTHER_ID },
    { ...stamp, openingTaskId: ID, openingProjectId: OTHER_ID, title: "x" },
    { ...stamp, openingTaskId: ID, openingProjectId: OTHER_ID, projectId: OTHER_ID },
    { openingTaskId: ID, openingProjectId: OTHER_ID, account: "owner@example.invalid" },
    { ...stamp, openingTaskId: OTHER_ID, openingProjectId: OTHER_ID },
    { openingTaskId: ID, openingProjectId: OTHER_ID },
  ]) {
    const problems = returnStateProblems(state, ["Private budget"], { path: TASK_PATH });
    expect(problems, JSON.stringify(state)).not.toEqual([]);
  }
  const write: HistoryWrite = {
    method: "replaceState",
    url: `https://pm.localhost/projects/${OTHER_ID}`,
    state: { ...stamp, openingTaskId: ID, openingProjectId: OTHER_ID },
  };
  expect(historyWriteProblems([write], [])).not.toEqual([]);
});

// Packet 079 (KX-07 usable position): a board return can hold the random position key of 20
// letters. A count, an offset, a card ID, a title or a key without a board return fails.
test("a board return with a position key passes, and a position with data fails", () => {
  const position = "abcdefghijklmnopqrst";
  const board = { account: ACCOUNT_B, projectId: OTHER_ID, query: "" };
  for (const state of [{ ...board, position }, { ...board, openingTaskId: ID, openingProjectId: OTHER_ID, position }]) {
    expect(returnStateProblems(state, ["Private budget"], { path: TASK_PATH }), JSON.stringify(state)).toEqual([]);
  }
  for (const state of [
    { ...board, position: "100" },
    { ...board, position: 2000 },
    { ...board, position: ID },
    { ...board, position: "Private budget" },
    { ...board, position: `${position}a` },
    { ...board, position: "ABCDEFGHIJKLMNOPQRST" },
    { account: ACCOUNT_B, position },
    { account: ACCOUNT_B, openingTaskId: ID, openingProjectId: OTHER_ID, position },
  ]) {
    const problems = returnStateProblems(state, ["Private budget"], { path: TASK_PATH });
    expect(problems, JSON.stringify(state)).not.toEqual([]);
  }
});

// Round 2 (packet 048): each key is compared on its own. A key name that joins the names of a
// key group with commas is an unknown key, whatever its value.
test("a key that joins the names of a key group with commas fails the state check", () => {
  for (const state of [
    { "openingProjectId,openingTaskId": "Private budget" },
    { "openingProjectId,openingTaskId": "not-an-id" },
    { "openingProjectId,openingTaskId": ID },
    { "account,projectId,query": "not-an-id" },
    { "account,projectId,query": ID },
    { "projectId,query": "Private budget" },
    { account: ACCOUNT_B, "openingProjectId,openingTaskId": ID },
    {},
  ]) {
    const problems = returnStateProblems(state, [], { path: TASK_PATH });
    expect(problems, JSON.stringify(state)).not.toEqual([]);
  }
  const write: HistoryWrite = {
    method: "replaceState",
    url: `https://pm.localhost${TASK_PATH}`,
    state: { "openingProjectId,openingTaskId": "Private budget" },
  };
  expect(historyWriteProblems([write], [])).not.toEqual([]);
});

// Round 2 (packet 048): a signed-out page holds no account stamp and no task opening.
test("an account stamp or a task opening on a signed-out page fails the state check", () => {
  const signedOut = { path: TASK_PATH, account: null };
  expect(returnStateProblems(null, [], signedOut)).toEqual([]);
  expect(returnStateProblems({ projectId: OTHER_ID, query: "" }, [], signedOut)).toEqual([]);
  for (const state of [
    { account: ACCOUNT_A },
    { account: ACCOUNT_A, openingTaskId: ID, openingProjectId: OTHER_ID },
    { account: ACCOUNT_A, projectId: OTHER_ID, query: "" },
  ]) {
    expect(returnStateProblems(state, [], signedOut), JSON.stringify(state)).not.toEqual([]);
  }
});

// Round 2 (packet 048): on a page of B, the stamp is the account of B, and no ID that only A reads
// is in the state.
test("a stamp of another account or an ID that only A reads fails the state check of B", () => {
  const signedIn = { path: TASK_PATH, account: ACCOUNT_B, hidden: [ID, "019ae4c0-0000-7000-8000-000000000402"] };
  const ofB = { account: ACCOUNT_B, openingTaskId: ID, openingProjectId: OTHER_ID };
  for (const state of [
    { account: ACCOUNT_A },
    { account: ACCOUNT_A, openingTaskId: ID, openingProjectId: OTHER_ID },
    { account: ACCOUNT_A, projectId: OTHER_ID, query: "" },
    ofB,
    { ...ofB, openingTaskId: ID, openingProjectId: "019ae4c0-0000-7000-8000-000000000402" },
    { account: ACCOUNT_B, projectId: "019ae4c0-0000-7000-8000-000000000402", query: "" },
  ]) {
    expect(returnStateProblems(state, [], signedIn), JSON.stringify(state)).not.toEqual([]);
  }
  const visible = { path: TASK_PATH, account: ACCOUNT_B, hidden: ["019ae4c0-0000-7000-8000-000000000402"] };
  expect(returnStateProblems(ofB, [], visible)).toEqual([]);
  const write: HistoryWrite = {
    method: "replaceState",
    url: `https://pm.localhost${TASK_PATH}`,
    state: { account: ACCOUNT_A, openingTaskId: ID, openingProjectId: OTHER_ID },
  };
  expect(historyWriteProblems([write], [], { account: ACCOUNT_B })).not.toEqual([]);
});

// Round 3 (packet 048): an ID that only A reads fails also inside the query of a board return,
// plain, percent-encoded or in upper case.
test("an ID that only A reads in the query of a board return fails the state check of B", () => {
  const hiddenId = "019ae4c0-0000-7000-8000-000000000402";
  const context = { path: `/projects/${OTHER_ID}`, account: ACCOUNT_B, hidden: [hiddenId] };
  const board = { account: ACCOUNT_B, projectId: OTHER_ID };
  expect(returnStateProblems({ ...board, query: `team=${ID}` }, [], context)).toEqual([]);
  for (const query of [
    `project=${hiddenId}`,
    `project=${encodeURIComponent(hiddenId).replace(/-/g, "%2D")}`,
    `project=${hiddenId.toUpperCase()}`,
    `team=${ID}&assignee=${hiddenId}`,
  ]) {
    const problems = returnStateProblems({ ...board, query }, [], context);
    expect(problems.some((item) => item.includes("cannot read")), `${query}: ${problems}`).toBe(true);
  }
});

// Round 3 (packet 048): the phases of a write log. A stamp or an opening of A after the purge
// fails, and so does a stamp of A in the phase of B.
test("a write of A after the purge fails the phase check of the write log", () => {
  const url = `https://pm.localhost${TASK_PATH}`;
  const ofA = { account: ACCOUNT_A, openingTaskId: ID, openingProjectId: OTHER_ID };
  const writes: HistoryWrite[] = [
    { method: "replaceState", url, state: ofA },
    { method: "replaceState", url, state: null },
    { method: "pushState", url: "https://pm.localhost/", state: null },
  ];
  expect(purgeIndex(writes, 0)).toBe(1);
  expect(purgeIndex(writes, 2)).toBe(-1);
  const phases = [
    { from: 0, context: { account: ACCOUNT_A } },
    { from: 1, context: { account: null } },
  ];
  expect(historyWriteProblems(writes, [], phases)).toEqual([]);
  const late: HistoryWrite[] = [...writes, { method: "replaceState", url, state: ofA }];
  expect(historyWriteProblems(late, [], phases)).not.toEqual([]);
  const ofB = [...phases, { from: 3, context: { account: ACCOUNT_B } }];
  expect(historyWriteProblems(late, [], ofB)).not.toEqual([]);
  expect(historyWriteProblems(writes, [], [{ from: 1, context: {} }])).not.toEqual([]);
  expect(historyWriteProblems(writes, [], [phases[1], phases[0]])).not.toEqual([]);
});

// Round 4 (F6): a restore from the back-forward cache without a first-frame report fails.
test("a restore from the cache without its first-frame report fails the restore check", () => {
  const restore: Report = { event: "pageshow", persisted: true, path: "/projects", text: "", show: "d:2" };
  const frame: Report = { event: "first-frame", persisted: true, path: "/projects", text: "", show: "d:2" };
  expect(restoreFrameProblems([restore])).not.toEqual([]);
  expect(restoreFrameProblems([restore, frame])).toEqual([]);
});

// Round 5 (PM-37 A): two restores of the same page cannot share one first-frame report, and a
// restore with two reports of its token fails too.
test("two restores of the same page with one first-frame report fail the restore check", () => {
  const first: Report = { event: "pageshow", persisted: true, path: "/projects", text: "", show: "d:2" };
  const second: Report = { ...first, show: "d:3" };
  const frame: Report = { event: "first-frame", persisted: true, path: "/projects", text: "", show: "d:2" };
  expect(restoreFrameProblems([first, frame, second])).not.toEqual([]);
  expect(restoreFrameProblems([first, frame, second, { ...frame, show: "d:3" }])).toEqual([]);
  expect(restoreFrameProblems([first, frame, frame])).not.toEqual([]);
  expect(restoreFrameProblems([{ ...first, show: undefined }, frame])).not.toEqual([]);
});

// Packet 071, review round 1: the negative controls of the first-render check of first-frame.ts.
// A static page seeds the storage and a history state, gets a 401 answer (the signal), then
// writes to the document and clears. A clear after the first write, in a later microtask or in
// the same task as a React layout effect does, must fail the check. A clear before the write
// passes. A first change that no wrapper covers gives a render snapshot of the source "observer".
const FIRST_FRAME = `${ORIGIN}/first-frame`;
const CLEAR = "localStorage.clear(); sessionStorage.clear(); history.replaceState(null, \"\");";
const WRITE = 'document.body.appendChild(document.createElement("p"));';
const FIRST_FRAME_ACTIONS: Record<string, string> = {
  "clear-in-a-microtask-after-the-write": `${WRITE} queueMicrotask(() => { ${CLEAR} });`,
  "clear-in-the-same-task-after-the-write": `${WRITE} ${CLEAR}`,
  "clear-before-the-write": `${CLEAR} ${WRITE}`,
  "unwrapped-change-first": `document.body.style.color = "red"; ${CLEAR} ${WRITE}`,
  // Round 5: a render with the stale state, then a clear and a navigation in the same task.
  "stale-render-then-navigate": `${WRITE} ${CLEAR} location.replace("/first-frame/signed-out");`,
  // Round 6: the seeded cache goes first, then the render, the clear and the navigation.
  "delete-then-render-then-navigate":
    `caches.delete(${JSON.stringify(SEED)}).then(() => { ${CLEAR} ${WRITE} location.replace("/first-frame/signed-out"); });`,
  // Packet 101: the page lists the caches before the signal (FIRST_FRAME_BEFORE) and after it.
  "list-before-and-after-the-signal": `caches.keys().then(() => { ${CLEAR} ${WRITE} });`,
};
// Packet 101: a step of the page after the seed and before the signal.
const FIRST_FRAME_BEFORE: Record<string, string> = {
  "list-before-and-after-the-signal":
    ".then(() => caches.keys()).then((list) => { window.pmListedBefore = list; })",
};
// The page after the navigation: no seed and no script.
const CLEAN_PAGE = "<!doctype html><body><p>signed out</p></body>";

function firstFramePage(action: string, before = ""): string {
  const seed = JSON.stringify(SEED);
  return (
    "<!doctype html><body><p>page</p><script>" +
    `localStorage.setItem(${seed}, "A"); sessionStorage.setItem(${seed}, "A");` +
    'history.replaceState({ account: "a" }, "");' +
    // Round 4: the seeded cache exists before the signal. No step of the page deletes it.
    `caches.open(${seed}).then((cache) => cache.put("/seed", new Response("A")))` +
    `${before}.then(() => fetch("/first-frame/signal")).then(() => { ${action} });` +
    "</script></body>"
  );
}

async function routeFirstFrame(context: BrowserContext): Promise<void> {
  await context.route(`${FIRST_FRAME}/**`, (route) => {
    const name = new URL(route.request().url()).pathname.split("/").pop() ?? "";
    if (name === "signal") {
      return route.fulfill({ status: 401, body: "" });
    }
    const body = name === "signed-out" ? CLEAN_PAGE : firstFramePage(FIRST_FRAME_ACTIONS[name], FIRST_FRAME_BEFORE[name]);
    return route.fulfill({ contentType: "text/html", body });
  });
}

async function firstRenderOf(
  page: Page,
  context: BrowserContext,
  action: string,
  options: RecorderOptions = {},
): Promise<Snapshot> {
  const frames = await recordFirstFrames(context, options);
  await routeFirstFrame(context);
  await page.goto(`${FIRST_FRAME}/${action}`);
  await waitForWatch(frames, page, 0, ["signal", "render"], action);
  const render = frames.of(page).find((item) => item.moment === "render");
  return render as Snapshot;
}

for (const action of ["clear-in-a-microtask-after-the-write", "clear-in-the-same-task-after-the-write"]) {
  test(`a storage clear after the first DOM write fails the first-render check (${action})`, async ({
    page,
    context,
  }) => {
    const render = await firstRenderOf(page, context, action);
    expect(render.source, "the render snapshot of the wrapped write").toBe("write");
    expect(storageProblems(render).join("\n"), "the seed at the first render").toContain(SEED);
    expect(historyProblems(render), "the history state at the first render").toHaveLength(1);
    // The cache control: the name list holds the seed, an observed defect. Round 5: the name
    // list arrives in its own report after the snapshot.
    await waitForCacheAnswers([render]);
    expect(cacheEvidence(render, []), "the cache evidence at the first render").toEqual({
      defects: [`render of ${new URL(page.url()).pathname} (401 /first-frame/signal): Cache Storage holds ${SEED}`],
      missing: [],
    });
    // The end state alone looks clean.
    expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  });
}

test("a storage clear before the first DOM write passes the first-render check", async ({ page, context }) => {
  const render = await firstRenderOf(page, context, "clear-before-the-write");
  expect(render.source).toBe("write");
  expect([...storageProblems(render), ...historyProblems(render)]).toEqual([]);
});

test("a first change that no wrapper covers gives an observer render, which fails the case", async ({
  page,
  context,
}) => {
  const render = await firstRenderOf(page, context, "unwrapped-change-first");
  expect(render.source, "an unwrapped style change is found only by the observer").toBe("observer");
});

// Packet 101 (AC4): a name list of the page before its signal never counts, because it can come
// before the seed. The page lists the caches before its signal and again after it. The recorder
// reports only the list after the signal.
test("only the name lists after the signal are reported", async ({ page, context }) => {
  const frames = await recordFirstFrames(context);
  await routeFirstFrame(context);
  await page.goto(`${FIRST_FRAME}/list-before-and-after-the-signal`);
  await waitForWatch(frames, page, 0, ["signal", "render"], "the list page");
  const listedBefore = await page.evaluate(() => (window as unknown as { pmListedBefore?: string[] }).pmListedBefore);
  expect(listedBefore, "the page listed the caches before its signal").toEqual([SEED]);
  const signal = frames.of(page).find((item) => item.moment === "signal") as Snapshot;
  await waitForCacheAnswers([], [], frames.names);
  expect(frames.names, "only the list after the signal").toHaveLength(1);
  expect(frames.names[0].start, "the list started after the signal").toBeGreaterThanOrEqual(signal.time);
  expect(frames.names[0].names, "the answer of the list after the signal").toEqual([SEED]);
  // Packet 101: the real list of the rendering document holds the seed, so it is no proof. With
  // the name list of the snapshot taken out, the evidence stays missing, never clean.
  const render = frames.of(page).find((item) => item.moment === "render") as Snapshot;
  expect(frames.names[0].call.startsWith(`${render.document}:`), "the list of the rendering document").toBe(true);
  const evidence = cacheEvidence({ ...render, caches: undefined }, frames.deletes, frames.names);
  expect(evidence.defects, "no defect from the list").toEqual([]);
  expect(evidence.missing, "the real list proves nothing").toHaveLength(1);
});

// Round 5: a tab renders with the stale state, then clears and navigates in the same task. The
// cache lookup of the recorder never answers, so it is still open when the document unloads.
// The old render must still be reported, and the check of the sign-out case must fail on it.
// The new document alone is clean.
test("an old render before a navigation is reported and fails, also with an open cache lookup", async ({
  page,
  context,
}) => {
  const { watch } = await navigateWithStalledLookup(page, context, "stale-render-then-navigate");
  expect(watch.render, "the old render is reported").toBeDefined();
  expect(watch.render?.source).toBe("write");
  expect(watch.render?.caches, "the cache lookup of the old render never answered").toBeUndefined();
  expect(navigationRenderProblems(watch).join("\n"), "the check fails on the old render").toContain(SEED);
  expect(historyProblems(watch.render as Snapshot), "the history state of the old render").toHaveLength(1);
  expect([...historyProblems(watch.next), ...storageProblems(watch.next)], "the new document alone").toEqual([]);
});

// Round 6: the recorder with a never-answering name list, in one init script (stub first), and a
// page that navigates to the signed-out page after its signal.
async function navigateWithStalledLookup(page: Page, context: BrowserContext, action: string) {
  const frames = await recordFirstFrames(context, { stallCacheLookup: true });
  await routeFirstFrame(context);
  await page.goto(`${FIRST_FRAME}/${action}`);
  const nextStart = () =>
    frames.of(page).some((item) => item.moment === "start" && item.path === "/first-frame/signed-out");
  await expect.poll(nextStart, { message: "the start of the new document" }).toBe(true);
  return { frames, watch: renderAcrossNavigation(frames.of(page), 0, "/first-frame/signed-out") };
}

// Round 6: missing cache evidence is never a defect. With no name list and no delete report, the
// old render gives `missing`, which fails the main case as inconclusive. It gives no defect, so
// it cannot satisfy the expected-fail case.
test("an old render with no cache evidence is inconclusive, not a cache defect", async ({ page, context }) => {
  const { frames, watch } = await navigateWithStalledLookup(page, context, "stale-render-then-navigate");
  const evidence = cacheEvidence(watch.render as Snapshot, frames.deletes);
  expect(evidence.defects, "no observed defect").toEqual([]);
  expect(evidence.missing.join("\n")).toContain("the name list never answered");
});

// Round 6: a tab that deletes the cache before it renders, then navigates before its name list
// answers. The delete report proves the clear: no defect and no missing evidence.
test("a cache delete that ends before the render is clean evidence, with no name list", async ({
  page,
  context,
}) => {
  const { frames, watch } = await navigateWithStalledLookup(page, context, "delete-then-render-then-navigate");
  expect(watch.render, "the old render is reported").toBeDefined();
  expect(watch.render?.caches).toBeUndefined();
  expect(cacheEvidence(watch.render as Snapshot, frames.deletes)).toEqual({ defects: [], missing: [] });
});

// Round 6: the three kinds of cache evidence on synthetic snapshots and delete reports.
function snapshotAt(time: number, caches?: string[]): Snapshot {
  const base = { moment: "render" as const, document: "d", path: "/x", signal: "s", time, state: null };
  return { ...base, local: [], session: [], caches, id: "d:1", source: "write" };
}

test("the cache evidence sorts defects, clean evidence and missing evidence", () => {
  const removed = (start: number, done?: number): CacheDelete[] => [
    { call: "c", name: SEED, start, done, deleted: done === undefined ? undefined : true },
  ];
  expect(cacheEvidence(snapshotAt(10, [SEED]), []).defects, "the name list holds the seed").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(11, 12)).defects, "the delete started after").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(9, 12)).defects, "the delete was still running").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(8, 9)), "the delete ended before").toEqual({ defects: [], missing: [] });
  expect(cacheEvidence(snapshotAt(10), []).missing, "no list and no delete").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10, []), []).missing, "an empty list and no delete").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(9)).missing, "a delete with no end report").toHaveLength(1);
  const notRemoving: CacheDelete[] = [{ call: "c", name: SEED, start: 11, done: 12, deleted: false }];
  expect(cacheEvidence(snapshotAt(10), notRemoving).missing, "a delete that removed nothing").toHaveLength(1);
  // Packet 101: a tab whose own delete found no cache, or whose name list had none, while the
  // tab that removed it reports its end later. A failed delete or a late list proves nothing.
  // Only proof of the document of the snapshot ("d") counts. Another document ("e") does not.
  const settled = (call: string, name = SEED): CacheDelete => ({ call, name, start: 8.5, done: 9, deleted: false });
  const foundNone: CacheDelete[] = [...removed(8, 12), settled("d:delete:1")];
  expect(cacheEvidence(snapshotAt(10), foundNone), "a delete that found none ended before").toEqual({ defects: [], missing: [] });
  const list = (done?: number, names?: string[], failed?: boolean, call = "d:keys:1"): CacheNames[] => [
    { call, start: 8.6, done, names, failed },
  ];
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list(9, [])), "a name list without it before").toEqual({ defects: [], missing: [] });
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list(11, [])).defects, "a later list").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list(9, [SEED])).defects, "a list with it").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list()).defects, "a list with no answer").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list(9, undefined, true)).defects, "a failed list").toHaveLength(1);
  const failed: CacheDelete[] = [...removed(8, 12), { ...settled("d:delete:1"), failed: true }];
  expect(cacheEvidence(snapshotAt(10), failed).defects, "a failed delete").toHaveLength(1);
  const otherTab: CacheDelete[] = [...removed(8, 12), settled("e:delete:1")];
  expect(cacheEvidence(snapshotAt(10), otherTab).defects, "a settled delete of another document").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10), removed(8, 12), list(9, [], false, "e:keys:1")).defects, "a list of another document").toHaveLength(1);
  const otherCache: CacheDelete[] = [...removed(8, 12), settled("d:delete:1", "another-cache")];
  expect(cacheEvidence(snapshotAt(10), otherCache).defects, "a delete of another cache").toHaveLength(1);
  expect(cacheEvidence(snapshotAt(10, [SEED]), foundNone).defects, "the name list still holds it").toHaveLength(1);
});

// Round 7: a name list that fails is a lookup error, not a cache name. The page keeps its seeded
// cache, but with a failed list and no delete report the evidence is missing, never a defect.
test("a failed cache lookup is missing evidence, not a cache defect", async ({ page, context }) => {
  const render = await firstRenderOf(page, context, "clear-in-the-same-task-after-the-write", {
    failCacheLookup: true,
  });
  await waitForCacheAnswers([render]);
  expect(render.caches, "a failed list gives no name list").toBeUndefined();
  expect(render.lookupError, "the lookup error").toContain("the name list failed");
  const evidence = cacheEvidence(render, []);
  expect(evidence.defects, "no observed defect").toEqual([]);
  expect(evidence.missing.join("\n")).toContain("the name list failed");
});

test("a failed cache lookup is resolved only by a delete report", () => {
  const failed = { ...snapshotAt(10), lookupError: "Error: the name list failed" };
  const ended: CacheDelete[] = [{ call: "c", name: SEED, start: 8, done: 9, deleted: true }];
  const late: CacheDelete[] = [{ call: "c", name: SEED, start: 11, done: 12, deleted: true }];
  expect(cacheEvidence(failed, []).missing, "no delete report").toHaveLength(1);
  expect(cacheEvidence(failed, []).defects, "no delete report").toEqual([]);
  expect(cacheEvidence(failed, ended), "a delete that ended before").toEqual({ defects: [], missing: [] });
  expect(cacheEvidence(failed, late).defects, "a delete that started after").toHaveLength(1);
});
