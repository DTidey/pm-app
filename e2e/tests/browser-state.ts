// Packet 034 (AT-108, AC-29, DEC-29.5): the shared steps of the browser state cases. Each case
// signs in in real browser tabs of one context, ends or switches the session, and then checks
// every view, the browser storage, the history state and the addresses for the data of the old
// session.
import { type BrowserContext, type Page, expect } from "@playwright/test";

import { type Leak, type Report, installRecorderScript, isShown, leakingReports } from "./leaks";
import {
  type Named,
  SIGN_OUT,
  SIGNED_IN_PREFIX,
  type SyntheticUser,
  signedInText,
} from "./support";

// The query keys that an address of the application can hold, and the values of each key
// (DEC-29.5: URLs hold IDs only). The board writes the order and the filters (packets 017 and
// 024), My tasks its filters (packet 024). Any other key, for example a search term `q`, and any
// other value fail. Round 2: a lowercase word such as "confidential" no longer passes.
const ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export const ADDRESS_QUERY: Record<string, RegExp> = {
  sort: /^(?:task_id|title|state_entered_at|updated_at)$/,
  dir: /^(?:asc|desc)$/,
  assignment: /^(?:me|unassigned|people)$/,
  assignee: ID,
  team: ID,
  project: ID,
  state: /^(?:todo|in_progress|blocked|done)$/,
  origin: /^(?:project|operational)$/,
};

// Round 3: the routes of web/src/route.ts. A route ID is a full UUID. Any other path fails.
const UUID = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}";
export const ADDRESS_PATHS: RegExp[] = [
  /^\/$/,
  /^\/projects$/,
  new RegExp(`^/projects/${UUID}$`),
  new RegExp(`^/tasks/${UUID}$`),
  /^\/my-tasks$/,
  /^\/inbox$/, // packet 031
  /^\/search$/,
  /^\/admin\/users$/,
  /^\/admin\/teams$/,
  new RegExp(`^/admin/teams/${UUID}$`),
];

// The problems of one application address: a forbidden text in it, a path that is not a route
// with a full ID, a fragment, an unknown query key, or a value that its key does not allow.
export function addressProblems(address: string, forbidden: string[]): string[] {
  const url = new URL(address);
  const decoded = decodeURIComponent(url.pathname + url.search + url.hash);
  const problems = forbidden
    .filter((text) => decoded.includes(text))
    .map((text) => `${address} holds "${text}"`);
  if (!ADDRESS_PATHS.some((path) => path.test(url.pathname))) {
    problems.push(`${address}: the path is not a route with a full ID`);
  }
  if (url.hash !== "") {
    problems.push(`${address}: unexpected fragment ${url.hash}`);
  }
  for (const [key, value] of url.searchParams) {
    const allowed = Object.hasOwn(ADDRESS_QUERY, key) ? ADDRESS_QUERY[key] : undefined;
    if (allowed === undefined) {
      problems.push(`${address}: unknown query key ${key}`);
    } else if (!allowed.test(value)) {
      problems.push(`${address}: query ${key} has the value "${value}"`);
    }
  }
  return problems;
}

// Round 3: the history state that the app writes is null or the board return state
// (web/src/route.ts, BoardReturn): exactly `projectId`, a full ID, and `query`, a page query of
// known keys and values. Round 4 (PM-33 A): a write can also name its `account`, a full ID, with
// or without the board return. Packet 048: the task page also writes its opening
// (rememberTaskOpening(), packet 043 round 3): `openingTaskId`, a full ID, and
// `openingProjectId`, a full ID or null, always with the `account` that wrote it.
// Round 2: each key is compared on its own, never as a joined list, so a key name that holds a
// comma is an unknown key.
// Packet 079 (KX-07 usable position, DEC-52.15): a board return can also hold `position`, the
// random key of the board visit in page memory: exactly 20 lower-case letters, and only with the
// board return. It is no count and no offset.
const STATE_GROUPS = [["account"], ["projectId", "query"], ["openingTaskId", "openingProjectId"]];
const STATE_KEYS = [...STATE_GROUPS.flat(), "position"];

// What a check knows about the page of the state. `path`: the path of the entry, so a task
// opening belongs to its own task page only. `account`: the signed-in account, or null on a
// signed-out page. `hidden`: IDs that the signed-in account cannot read.
export interface StateContext {
  path?: string;
  account?: string | null;
  hidden?: string[];
}

export function returnStateProblems(
  state: unknown,
  forbidden: string[],
  context: StateContext = {},
): string[] {
  if (state === null || state === undefined) {
    return [];
  }
  const text = JSON.stringify(state);
  // Round 3: the forbidden texts are matched in the raw and in the decoded form.
  const decoded = safeDecode(text);
  const problems = forbidden
    .filter((item) => text.includes(item) || decoded.includes(item))
    .map((item) => `holds "${item}"`);
  if (typeof state !== "object" || Array.isArray(state)) {
    return [...problems, `not an object: ${text}`];
  }
  const record = state as Record<string, unknown>;
  problems.push(...keyProblems(record), ...accountProblems(record, context));
  if (Object.hasOwn(record, "openingTaskId") || Object.hasOwn(record, "openingProjectId")) {
    problems.push(...openingProblems(record, context));
  }
  if (Object.hasOwn(record, "projectId") || Object.hasOwn(record, "query")) {
    problems.push(...boardReturnProblems(record, forbidden, context));
  }
  if (Object.hasOwn(record, "position")) {
    problems.push(...positionProblems(record));
  }
  return problems;
}

// Packet 079: the position key has the key form and belongs to a board return.
function positionProblems(record: Record<string, unknown>): string[] {
  const problems: string[] = [];
  const { position } = record;
  if (typeof position !== "string" || !/^[a-z]{20}$/.test(position)) {
    problems.push(`position is not a key of 20 letters: ${JSON.stringify(position)}`);
  }
  if (!Object.hasOwn(record, "projectId")) {
    problems.push("position without a board return");
  }
  return problems;
}

// Every key is a known key, and each key group is complete. An empty object fails.
function keyProblems(record: Record<string, unknown>): string[] {
  const keys = Object.keys(record);
  const problems = keys.filter((key) => !STATE_KEYS.includes(key)).map((key) => `unknown key ${JSON.stringify(key)}`);
  if (keys.length === 0) {
    problems.push("an empty state");
  }
  for (const group of STATE_GROUPS) {
    const present = group.filter((key) => Object.hasOwn(record, key));
    if (present.length > 0 && present.length < group.length) {
      problems.push(`incomplete key group ${group.join(" and ")}`);
    }
  }
  return problems;
}

// The account stamp is a full ID. A signed-out page holds no stamp. A signed-in page holds only
// the stamp of its own account.
function accountProblems(record: Record<string, unknown>, context: StateContext): string[] {
  if (!Object.hasOwn(record, "account")) {
    return [];
  }
  const { account } = record;
  if (typeof account !== "string" || !ID.test(account)) {
    return [`account ${String(account)}`];
  }
  if (context.account === null) {
    return [`account ${account} on a signed-out page`];
  }
  if (context.account !== undefined && account !== context.account) {
    return [`account ${account} is not the signed-in account`];
  }
  return [];
}

// Packet 048: the task opening holds IDs only, with the account that wrote it. On a known path it
// names the task of the page. A signed-out page holds no opening, and no opening names an ID that
// the signed-in account cannot read.
function openingProblems(record: Record<string, unknown>, context: StateContext): string[] {
  const problems: string[] = [];
  const { openingTaskId, openingProjectId } = record;
  if (typeof openingTaskId !== "string" || !ID.test(openingTaskId)) {
    problems.push(`openingTaskId ${String(openingTaskId)}`);
  } else if (context.path !== undefined && context.path !== `/tasks/${openingTaskId}`) {
    problems.push(`openingTaskId ${openingTaskId} on the path ${context.path}`);
  }
  if (openingProjectId !== null && (typeof openingProjectId !== "string" || !ID.test(openingProjectId))) {
    problems.push(`openingProjectId ${String(openingProjectId)}`);
  }
  if (!Object.hasOwn(record, "account")) {
    problems.push("a task opening without an account");
  }
  if (context.account === null) {
    problems.push("a task opening on a signed-out page");
  }
  problems.push(...hiddenProblems([openingTaskId, openingProjectId], context));
  return problems;
}

// Round 3: a value that holds an ID of `hidden`, in any letter case, in the raw or the decoded form.
function hiddenProblems(values: unknown[], context: StateContext): string[] {
  const hidden = (context.hidden ?? []).map((id) => id.toLowerCase());
  return values
    .filter((value): value is string => typeof value === "string")
    .filter((value) => {
      const forms = [value, safeDecode(value)].map((form) => form.toLowerCase());
      return hidden.some((id) => forms.some((form) => form.includes(id)));
    })
    .map((value) => `${value} names an ID that the signed-in account cannot read`);
}

// One decoding step that never throws: a malformed escape keeps the raw text.
function safeDecode(text: string): string {
  try {
    return decodeURIComponent(text);
  } catch {
    return text;
  }
}

// Round 3: every key and value of a page query, decoded by URLSearchParams.
function queryValues(query: string): string[] {
  return [...new URLSearchParams(query)].flat();
}

function boardReturnProblems(
  record: Record<string, unknown>,
  forbidden: string[],
  context: StateContext,
): string[] {
  const problems: string[] = [];
  if (typeof record.projectId !== "string" || !ID.test(record.projectId)) {
    problems.push(`projectId ${String(record.projectId)}`);
  }
  problems.push(...hiddenProblems([record.projectId], context));
  if (typeof record.query !== "string") {
    problems.push(`query ${String(record.query)}`);
  } else {
    const project = typeof record.projectId === "string" ? record.projectId : "x";
    const address = `https://pm.localhost/projects/${project}?${record.query}`;
    problems.push(...addressProblems(address, forbidden).map((item) => `query: ${item}`));
    problems.push(...hiddenProblems([record.query, ...queryValues(record.query)], context));
  }
  return problems;
}

// Round 3: every pushState and replaceState of every document of the context, from its start,
// also the writes that a later purge replaces.
// Round 2: `page` is the tab that wrote, for the write order of one tab.
export interface HistoryWrite {
  method: string;
  url: string;
  state: unknown;
  page?: Page;
}

export async function recordHistoryWrites(context: BrowserContext): Promise<HistoryWrite[]> {
  const writes: HistoryWrite[] = [];
  await context.exposeBinding("pmE2eHistory", (source, write: HistoryWrite) => {
    writes.push({ ...write, page: source.page });
  });
  await context.addInitScript(() => {
    const target = window as unknown as { pmE2eHistory?: (write: unknown) => Promise<void> };
    for (const method of ["pushState", "replaceState"] as const) {
      const original = history[method].bind(history);
      history[method] = (state: unknown, unused: string, url?: string | URL | null) => {
        original(state, unused, url);
        void target.pmE2eHistory?.({ method, url: location.href, state: structuredClone(state) });
      };
    }
  });
  return writes;
}

// Round 3 (packet 048): one phase of a write log: the writes from index `from` until the next
// phase, and what the test knows of the session in that phase.
export interface WritePhase {
  from: number;
  context: Omit<StateContext, "path">;
}

// The problems of the recorded history writes of the application: each address and each state.
// The third argument is what the caller knows of the writes: one context for every write, or
// phases that start at index 0, in ascending order, for example A, signed out, then B.
export function historyWriteProblems(
  writes: HistoryWrite[],
  forbidden: string[],
  known: Omit<StateContext, "path"> | WritePhase[] = {},
): string[] {
  const phases = Array.isArray(known) ? known : [{ from: 0, context: known }];
  const shown = writes.filter((write) => isApplicationAddress(write.url));
  const problems = shown.length === 0 ? ["no history write recorded"] : [];
  if (phases[0]?.from !== 0 || phases.some((phase, index) => index > 0 && phase.from < phases[index - 1].from)) {
    problems.push(`phases must start at 0 in ascending order: ${phases.map((phase) => phase.from)}`);
  }
  phases.forEach((phase, index) => {
    const to = index + 1 < phases.length ? phases[index + 1].from : writes.length;
    for (const write of writes.slice(phase.from, to).filter((item) => isApplicationAddress(item.url))) {
      problems.push(...addressProblems(write.url, forbidden));
      const path = new URL(write.url).pathname;
      const state = returnStateProblems(write.state, forbidden, { ...phase.context, path });
      problems.push(...state.map((item) => `write ${writes.indexOf(write)} ${write.url}: ${item}`));
    }
  });
  return problems;
}

// Round 3 (packet 048): the phases of a write log with a session end. The writes of A run until
// the purge, the signed-out writes run from the purge, and the writes of B run from `second.from`
// when B signs in later. The purge is the first purge write at `endFrom` or later.
export function sessionEndPhases(
  writes: HistoryWrite[],
  first: string,
  endFrom: number,
  second?: { from: number; account: string; hidden: string[] },
): WritePhase[] {
  const purge = purgeIndex(writes, endFrom);
  expect(purge, "the purge write at the session end").toBeGreaterThanOrEqual(0);
  const phases: WritePhase[] = [
    { from: 0, context: { account: first } },
    { from: purge, context: { account: null } },
  ];
  if (second !== undefined) {
    expect(second.from, "B signs in after the purge").toBeGreaterThan(purge);
    phases.push({ from: second.from, context: { account: second.account, hidden: second.hidden } });
  }
  return phases;
}

// Round 3 (packet 048): the index of the purge at a session end: the first `replaceState` of a
// null state at index `from` or later. -1 when there is none.
export function purgeIndex(writes: HistoryWrite[], from: number): number {
  return writes.findIndex(
    (write, index) =>
      index >= from && write.method === "replaceState" && write.state === null && isApplicationAddress(write.url),
  );
}

interface BoardData {
  columns: { items: { id: string; title: string }[] }[];
}

// What one user can read: the project names, and the task titles of each board that the user
// can open. A Portfolio viewer opens no board, so the board read answers 403 and adds nothing.
export interface Visible {
  projects: Named[];
  titles: string[];
  tasks: { id: string; title: string; projectId: string }[];
}

// An in-page read with the session cookie. It adds no history entry and no activity: the reads
// carry no X-PM-Interaction marker, so they are background traffic (SES-01 item 3).
// Packet 051 (DEC-48): each read carries the token of GET /api/v1/me.
export async function visibleData(page: Page): Promise<Visible> {
  return page.evaluate(async () => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const read = async (path: string) => {
      const response = await fetch(path, { cache: "no-store", headers: { "X-PM-CSRF-Token": me.csrf_token } });
      return response.ok ? response.json() : null;
    };
    const projects = ((await read("/api/v1/projects")) as { items: Named[] }).items;
    const tasks: { id: string; title: string; projectId: string }[] = [];
    for (const project of projects) {
      const board = (await read(`/api/v1/projects/${project.id}/board`)) as BoardData | null;
      for (const item of board?.columns.flatMap((column) => column.items) ?? []) {
        tasks.push({ id: item.id, title: item.title, projectId: project.id });
      }
    }
    return { projects, titles: tasks.map((task) => task.title), tasks };
  });
}

export function project(data: Visible, name: string): Named {
  const found = data.projects.find((item) => item.name === name);
  expect(found, `project ${name}`).toBeDefined();
  return found as Named;
}

// Round 2 (packet 048): the project and task IDs that user A can read and user B cannot.
export function onlyFirstIds(first: Visible, second: Visible): string[] {
  const shared = new Set([...second.projects, ...second.tasks].map((item) => item.id));
  const own = [...first.projects, ...first.tasks].map((item) => item.id);
  return [...new Set(own.filter((id) => !shared.has(id)))];
}

// The names and titles that user A can read and user B cannot. Only these are A's data in a
// view of B: B can legitimately read the shared projects and tasks.
export function onlyFirst(first: Visible, second: Visible): string[] {
  const shared = new Set([...second.projects.map((item) => item.name), ...second.titles]);
  const own = [...first.projects.map((item) => item.name), ...first.titles];
  return [...new Set(own.filter((text) => !shared.has(text)))];
}

// The texts of user A in a view of another signed-in user B: A's user bar and A's data. The
// common screen texts ("Sign out", "My tasks") are not on the list, because B renders them too.
export function firstUserTexts(person: SyntheticUser, data: string[]): string[] {
  return [...new Set([signedInText(person), ...data])];
}

// Real window focus. Playwright emulates focus by default, so every page has focus and no page
// gets a focus event. Without the emulation, bringToFront() gives the page a real focus event,
// as when a person selects the tab. A navigation can turn the emulation on again, so each switch
// turns it off first. Headless Chromium reports every page as visible, so a visibilitychange
// cannot be driven (packet 034 probe, log 2026-12-09).
export async function focusTab(context: BrowserContext, page: Page): Promise<void> {
  const session = await context.newCDPSession(page);
  await session.send("Emulation.setFocusEmulationEnabled", { enabled: false });
  await page.bringToFront();
}

// The reports of one page of the context, after a mark. The recorder of leaks.ts records every
// page of the context, so each report also gets the page that sent it.
export interface TabReports {
  reports: Report[];
  mark: () => number;
  leaks: (from: number, forbidden: string[], to?: number) => Leak[];
  focusLeaks: (from: number, forbidden: string[], userBar: string, shownBefore: string) => Leak[];
}

// Round 2: a frame check over no report proves nothing, so it fails.
const NO_REPORT: Leak[] = [{ event: "change", path: "", found: ["no report recorded"] }];

// The frame check of a tab that learns of a session end only at its next focus (packet 034).
// Until the tab hears from the server, it keeps the view that it already shows (AC-29 rule 9:
// content already shown cannot be recalled), and its focus refresh can render that view again.
// Packet 029 closed the known gap of packet 034 (David, PM-23 A, 2026-12-09): the live channel
// clears every tab at once, so the two-tab, account-switch and expiry cases use the strict check
// (`leaks`). Only a tab without live delivery still uses this check: the screen 401 case, with a
// silent live mock. The check:
// - before the first frame without the user bar of A, a frame shows no text of A that was not
//   already on the screen before the session ended
// - from that frame on, no frame shows any text of A.
export function focusLeaks(
  reports: Report[],
  forbidden: string[],
  userBar: string,
  shownBefore: string,
): Leak[] {
  const shown = reports.filter(isShown);
  if (shown.length === 0) {
    return NO_REPORT;
  }
  const settled = shown.findIndex((report) => !report.text.includes(userBar));
  const stale = settled === -1 ? shown : shown.slice(0, settled);
  const after = settled === -1 ? [] : shown.slice(settled);
  const fresh = forbidden.filter((text) => !shownBefore.includes(text));
  return [...leakingReports(stale, fresh), ...leakingReports(after, forbidden)];
}

// The frames of a tab before its first frame without the user bar of A.
export function staleFrames(reports: Report[], userBar: string): number {
  const shown = reports.filter(isShown);
  const settled = shown.findIndex((report) => !report.text.includes(userBar));
  return settled === -1 ? shown.length : settled;
}

// Record every document of the context from now on (leaks.ts). `armed` decides which reports
// count. The callers arm the recorder at the moment that the session ends or changes.
export async function recordTabs(context: BrowserContext): Promise<{
  reportsOf: (page: Page) => TabReports;
  arm: () => void;
}> {
  const byPage = new Map<Page, Report[]>();
  let armed = false;
  await context.exposeBinding("pmE2eReport", (source, report: Report) => {
    if (!armed) {
      return;
    }
    const list = byPage.get(source.page) ?? [];
    list.push(report);
    byPage.set(source.page, list);
  });
  await installRecorderScript(context);
  return {
    arm: () => {
      armed = true;
    },
    reportsOf: (page: Page) => {
      const reports = () => byPage.get(page) ?? [];
      return {
        get reports() {
          return reports();
        },
        mark: () => reports().length,
        leaks: (from, forbidden, to) => {
          const slice = reports().slice(from, to).filter(isShown);
          return slice.length === 0 ? NO_REPORT : leakingReports(slice, forbidden);
        },
        focusLeaks: (from, forbidden, userBar, shownBefore) =>
          focusLeaks(reports().slice(from), forbidden, userBar, shownBefore),
      };
    },
  };
}

// The Dex login form, from the sign-in link or from /auth/login. Sign-in in a browser with a
// session of another user is the account switch of AT-108: the callback ends the old session.
export async function loginOnDex(page: Page, person: SyntheticUser): Promise<void> {
  await page.getByRole("textbox", { name: /email/i }).fill(person.email);
  await page.getByLabel("Password").fill(person.password);
  await page.getByRole("button", { name: "Login" }).click();
  await expect(page.getByText(signedInText(person))).toBeVisible();
}

// Every address of the main frame, also the pushState and replaceState changes.
export function recordAddresses(page: Page): string[] {
  const addresses: string[] = [];
  page.on("framenavigated", (frame) => {
    if (frame === page.mainFrame()) {
      addresses.push(frame.url());
    }
  });
  return addresses;
}

export function isApplicationAddress(url: string): boolean {
  const path = new URL(url).pathname;
  return !path.startsWith("/dex") && !path.startsWith("/auth/");
}

// No address of the application holds a name, a title, a field value or a search term. Each
// query key is a known key, with a value that the key allows (ADDRESS_QUERY).
export function expectIdOnlyAddresses(addresses: string[], forbidden: string[]): void {
  const shown = addresses.filter(isApplicationAddress);
  expect(shown.length, "application addresses").toBeGreaterThan(0);
  const problems = shown.flatMap((address) => addressProblems(address, forbidden));
  expect(problems, "addresses with data or unknown query values").toEqual([]);
}

// One history step that waits for the commit only: a page from the back-forward cache fires no
// load event. Returns false when the history has no entry in that direction.
export async function historyStep(page: Page, step: "back" | "forward"): Promise<boolean> {
  const before = page.url();
  const options = { waitUntil: "commit" as const };
  await (step === "back" ? page.goBack(options) : page.goForward(options));
  // Round 3: a page outside the application (Dex) gets no check, so wait until its document is
  // complete. Otherwise the next step can start during its navigation, and Chromium detaches the
  // target. A page from the back-forward cache fires no load event, but it is already complete.
  if (!isApplicationAddress(page.url())) {
    await page.waitForFunction(() => document.readyState === "complete");
  }
  return page.url() !== before;
}

// Back until the address has the path `until` (at most `max` steps), then Forward the same
// number of steps. `check` runs on every application page on the way, and `atEnd` once at
// `until`, before the Forward steps. Returns the paths seen.
export async function backAndForward(
  page: Page,
  until: string,
  max: number,
  check: () => Promise<void>,
  atEnd: () => Promise<void> = async () => {},
): Promise<string[]> {
  const seen: string[] = [];
  let steps = 0;
  while (steps < max && new URL(page.url()).pathname !== until) {
    expect(await historyStep(page, "back"), "a Back entry").toBe(true);
    steps += 1;
    if (isApplicationAddress(page.url())) {
      seen.push(new URL(page.url()).pathname);
      await check();
    }
  }
  expect(new URL(page.url()).pathname, `Back reaches ${until}`).toBe(until);
  await atEnd();
  for (let step = 0; step < steps; step += 1) {
    expect(await historyStep(page, "forward"), "a Forward entry").toBe(true);
    if (isApplicationAddress(page.url())) {
      await check();
    }
  }
  return seen;
}

// Chromium only: the DevTools protocol names each reason why a history step did not use the
// back-forward cache. The list grows with each step.
export async function recordCacheNotUsed(context: BrowserContext, page: Page): Promise<string[]> {
  const reasons: string[] = [];
  const devtools = await context.newCDPSession(page);
  await devtools.send("Page.enable");
  devtools.on("Page.backForwardCacheNotUsed", (event) => {
    reasons.push(...event.notRestoredExplanations.map((item) => item.reason));
  });
  return reasons;
}

// The tab came back from the back-forward cache: a pageshow report with persisted true for the
// path, after the mark `from` that the caller takes before the history step, and no reason from
// Chromium. Round 3: a first-frame report of that restore must follow the pageshow, so the
// frame check reads the first painted frame of this navigation.
export function expectRestoredFromCache(
  reports: Report[],
  path: string,
  reasons: string[],
  from = 0,
): void {
  expect(reasons, "reasons why Back did not use the back-forward cache").toEqual([]);
  const after = reports.slice(from);
  const shown = after.find(
    (report) => report.event === "pageshow" && report.persisted && report.path === path,
  );
  expect(shown, `pageshow with persisted true for ${path}`).toBeDefined();
  expect(restoreFrameProblems(after), "first-frame reports of the restores").toEqual([]);
  const frames = after.filter((report) => report.event === "first-frame" && report.show === shown?.show);
  expect(frames.length, `first-frame report of the restore of ${path}`).toBe(1);
}

// Round 4 (F6), round 5 (PM-37 A): every restore from the back-forward cache in the reports has
// exactly one first-frame report with the token of its own pageshow. Two restores of the same
// page cannot share one report. Returns the restores that break the rule.
export function restoreFrameProblems(reports: Report[]): string[] {
  const problems: string[] = [];
  for (const report of reports) {
    if (report.event !== "pageshow" || !report.persisted) {
      continue;
    }
    if (report.show === undefined) {
      problems.push(`restore of ${report.path} has no token`);
      continue;
    }
    const frames = reports.filter(
      (next) => next.event === "first-frame" && next.persisted && next.show === report.show,
    ).length;
    if (frames !== 1) {
      problems.push(`restore ${report.show} of ${report.path} has ${frames} first-frame reports`);
    }
  }
  return problems;
}

export function cacheRestores(reports: Report[]): number {
  return reports.filter((report) => report.event === "pageshow" && report.persisted).length;
}

// Round 2: entries that the app must purge at a session end (clearBrowserState() in
// web/src/api.ts clears localStorage, sessionStorage and every Cache Storage cache). The app
// itself stores nothing there, so a test seeds them. A skipped purge leaves them.
export const SEED = "pm-e2e-034-seed";

// `shared: false` seeds only the session storage of the tab. localStorage and the Cache Storage
// belong to the whole origin, so every tab of the browser sees them.
export async function seedBrowserStorage(page: Page, shared = true): Promise<void> {
  await page.evaluate(
    async ({ seed, all }) => {
      sessionStorage.setItem(seed, seed);
      if (all) {
        localStorage.setItem(seed, seed);
        const cache = await caches.open(seed);
        await cache.put(`/${seed}`, new Response(seed));
      }
    },
    { seed: SEED, all: shared },
  );
}

// The board return state of the current history entry, or null.
export async function returnState(page: Page): Promise<{ projectId?: string } | null> {
  return page.evaluate(() => window.history.state as { projectId?: string } | null);
}

// Packet 048: the only history state that the task page of the signed-in user can hold after an
// account switch: the task opening of that user (rememberTaskOpening(), packet 043 round 3),
// with the account of that user and the project that this user reads for the task. In-page
// reads without the X-PM-Interaction marker, as in visibleData().
// Round 3: each read must answer 200, and each value must be a full ID (or null for the project).
export async function ownTaskOpening(page: Page): Promise<Record<string, unknown>> {
  const account = await currentAccount(page);
  const task = await page.evaluate(async () => {
    const taskId = window.location.pathname.split("/")[2];
    // Packet 051 (DEC-48): the read carries the token of GET /api/v1/me.
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const headers = { "X-PM-CSRF-Token": me.csrf_token };
    const response = await fetch(`/api/v1/tasks/${taskId}`, { cache: "no-store", headers });
    const body = response.ok ? ((await response.json()) as { project?: { id?: unknown } | null }) : null;
    return { taskId, status: response.status, projectId: body?.project === null ? null : body?.project?.id };
  });
  expect(task.status, `GET /api/v1/tasks/${task.taskId}`).toBe(200);
  expect(ID.test(task.taskId), `the task ID ${task.taskId}`).toBe(true);
  const project = task.projectId;
  expect(project === null || (typeof project === "string" && ID.test(project)), `project ${String(project)}`).toBe(true);
  return { account, openingTaskId: task.taskId, openingProjectId: project };
}

// Round 3 (packet 048): the signed-in account of the page. GET /api/v1/me must answer 200 with a
// full ID, so an error answer can never switch the account check off.
export async function currentAccount(page: Page): Promise<string> {
  const me = await page.evaluate(async () => {
    const response = await fetch("/api/v1/me", { cache: "no-store" });
    const body = response.ok ? ((await response.json()) as { id?: unknown }) : null;
    return { status: response.status, id: body?.id };
  });
  expect(me.status, "GET /api/v1/me").toBe(200);
  expect(typeof me.id === "string" && ID.test(me.id), `the account ID ${String(me.id)}`).toBe(true);
  return me.id as string;
}

export async function storedSeeds(page: Page): Promise<string[]> {
  return page.evaluate(async (seed) => {
    const found = [];
    if (localStorage.getItem(seed) !== null) found.push("localStorage");
    if (sessionStorage.getItem(seed) !== null) found.push("sessionStorage");
    if ((await caches.keys()).includes(seed)) found.push("Cache Storage");
    return found;
  }, SEED);
}

// Every API answer to the browser says `Cache-Control: no-store` (DEC-29.5, AT-108).
export function recordApiCaching(context: BrowserContext): string[] {
  const problems: string[] = [];
  context.on("response", (response) => {
    const path = new URL(response.url()).pathname;
    if (!path.startsWith("/api/v1/")) {
      return;
    }
    const header = response.headers()["cache-control"] ?? "";
    if (!header.split(",").map((part) => part.trim()).includes("no-store")) {
      problems.push(`${response.status()} ${path}: Cache-Control "${header}"`);
    }
  });
  return problems;
}

// The text that a tab shows now, before the session ends in another tab or on the server: the
// page text and the values of the visible form fields, as the recorder of leaks.ts reports them.
// Packet 029: the view of a page stays the same over two reads 250 ms apart. A case that arms
// the recorder at a sign-out first lets the focus refresh of the tab end, so a frame of the still
// valid session does not count as a frame after the session end.
export async function waitForStableView(page: Page): Promise<void> {
  let last = "";
  const stable = async () => {
    const now = await shownText(page);
    const same = now === last;
    last = now;
    return same;
  };
  await expect.poll(stable, { message: "a stable view", intervals: [250] }).toBe(true);
}

export async function shownText(page: Page): Promise<string> {
  return page.evaluate(() => {
    const fields = [
      ...Array.from(document.getElementsByTagName("input")),
      ...Array.from(document.getElementsByTagName("textarea")),
      ...Array.from(document.getElementsByTagName("select")),
    ];
    const skipped = ["password", "checkbox", "radio", "hidden"];
    const values = fields
      .filter((field) => !skipped.includes(field.type) && field.checkVisibility())
      .map((field) => field.value)
      .filter((value) => value !== "");
    return [document.body.innerText, ...values].join("\n");
  });
}

// The page text, the values of the form fields and the history state of the current entry hold
// no forbidden text. The browser storage and the Cache Storage are empty: the application keeps
// no data there (DEC-29.5). Round 2 (packet 048): `context` says who is signed in, so the state
// check also fails on the account stamp or the task opening of another account.
export async function expectNoStoredData(
  page: Page,
  forbidden: string[],
  context: Omit<StateContext, "path"> = {},
): Promise<void> {
  const state = await page.evaluate(async () => ({
    text: document.body.innerText,
    fields: [
      ...Array.from(document.getElementsByTagName("input")),
      ...Array.from(document.getElementsByTagName("textarea")),
      ...Array.from(document.getElementsByTagName("select")),
    ]
      .filter((field) => field.type !== "password")
      .map((field) => field.value),
    history: JSON.stringify(window.history.state) ?? "",
    historyState: window.history.state as unknown,
    path: window.location.pathname,
    storage: [localStorage.length, sessionStorage.length],
    caches: "caches" in window ? (await caches.keys()).length : 0,
  }));
  for (const text of forbidden) {
    expect(state.text, `page text holds "${text}"`).not.toContain(text);
    expect(state.fields.join("\n"), `a form field holds "${text}"`).not.toContain(text);
    expect(state.history, `history state holds "${text}"`).not.toContain(text);
  }
  const problems = returnStateProblems(state.historyState, forbidden, { ...context, path: state.path });
  expect(problems, "history state").toEqual([]);
  expect(state.storage, "localStorage and sessionStorage").toEqual([0, 0]);
  expect(state.caches, "Cache Storage").toBe(0);
}

// The signed-out shell of the application: the sign-in link, no user bar, no stored data, and
// GET /api/v1/me answers 401.
export async function expectSignedOut(page: Page, forbidden: string[]): Promise<void> {
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText(SIGNED_IN_PREFIX)).toHaveCount(0);
  await expect(page.getByRole("button", { name: SIGN_OUT })).toHaveCount(0);
  // Round 2: a signed-out page holds no account stamp and no task opening.
  await expectNoStoredData(page, forbidden, { account: null });
  const status = await page.evaluate(async () => (await fetch("/api/v1/me")).status);
  expect(status, "GET /api/v1/me").toBe(401);
}

// The view of user B: B's user bar, and none of A's texts. Round 2 (packet 048): the history
// state holds only the account stamp of B, and no ID in `hidden` (the IDs that only A reads).
export async function expectSignedInAs(
  page: Page,
  person: SyntheticUser,
  forbidden: string[],
  hidden: string[] = [],
): Promise<void> {
  await expect(page.getByText(signedInText(person))).toBeVisible();
  const account = await currentAccount(page);
  await expectNoStoredData(page, forbidden, { account, hidden });
}
