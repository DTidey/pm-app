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

// The problems of one application address: a forbidden text in it, an unknown query key, or a
// value that its key does not allow.
export function addressProblems(address: string, forbidden: string[]): string[] {
  const url = new URL(address);
  const decoded = decodeURIComponent(url.pathname + url.search + url.hash);
  const problems = forbidden
    .filter((text) => decoded.includes(text))
    .map((text) => `${address} holds "${text}"`);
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
export async function visibleData(page: Page): Promise<Visible> {
  return page.evaluate(async () => {
    const read = async (path: string) => {
      const response = await fetch(path, { cache: "no-store" });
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
// KNOWN GAP until packet 029 (David, PM-23 A, 2026-12-09): the frame that the focus refresh
// renders before /me answers is accepted here. In an account switch it can show the refetched
// answer of B under the user bar of A. The live channel of packet 029 clears every tab at once
// and drops the queued refetch. Then this check becomes the strict check (`leaks`). The check:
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
// path, and no reason from Chromium.
export function expectRestoredFromCache(reports: Report[], path: string, reasons: string[]): void {
  expect(reasons, "reasons why Back did not use the back-forward cache").toEqual([]);
  const restored = reports.some(
    (report) => report.event === "pageshow" && report.persisted && report.path === path,
  );
  expect(restored, `pageshow with persisted true for ${path}`).toBe(true);
}

// Round 2: entries that the app must purge at a session end (clearBrowserState() in
// web/src/api.ts clears localStorage, sessionStorage and every Cache Storage cache). The app
// itself stores nothing there, so a test seeds them. A skipped purge leaves them.
export const SEED = "pm-e2e-034-seed";

export async function seedBrowserStorage(page: Page): Promise<void> {
  await page.evaluate(async (seed) => {
    localStorage.setItem(seed, seed);
    sessionStorage.setItem(seed, seed);
    const cache = await caches.open(seed);
    await cache.put(`/${seed}`, new Response(seed));
  }, SEED);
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
// no data there (DEC-29.5).
export async function expectNoStoredData(page: Page, forbidden: string[]): Promise<void> {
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
    storage: [localStorage.length, sessionStorage.length],
    caches: "caches" in window ? (await caches.keys()).length : 0,
  }));
  for (const text of forbidden) {
    expect(state.text, `page text holds "${text}"`).not.toContain(text);
    expect(state.fields.join("\n"), `a form field holds "${text}"`).not.toContain(text);
    expect(state.history, `history state holds "${text}"`).not.toContain(text);
  }
  expect(state.storage, "localStorage and sessionStorage").toEqual([0, 0]);
  expect(state.caches, "Cache Storage").toBe(0);
}

// The signed-out shell of the application: the sign-in link, no user bar, no stored data, and
// GET /api/v1/me answers 401.
export async function expectSignedOut(page: Page, forbidden: string[]): Promise<void> {
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText(SIGNED_IN_PREFIX)).toHaveCount(0);
  await expect(page.getByRole("button", { name: SIGN_OUT })).toHaveCount(0);
  await expectNoStoredData(page, forbidden);
  const status = await page.evaluate(async () => (await fetch("/api/v1/me")).status);
  expect(status, "GET /api/v1/me").toBe(401);
}

// The view of user B: B's user bar, and none of A's texts.
export async function expectSignedInAs(
  page: Page,
  person: SyntheticUser,
  forbidden: string[],
): Promise<void> {
  await expect(page.getByText(signedInText(person))).toBeVisible();
  await expectNoStoredData(page, forbidden);
}
