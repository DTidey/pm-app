// Packet 034 (AT-108, AC-29, DEC-29.5): the shared steps of the browser state cases. Each case
// signs in in real browser tabs of one context, ends or switches the session, and then checks
// every view, the browser storage, the history state and the addresses for the data of the old
// session.
import { type BrowserContext, type Page, expect } from "@playwright/test";

import { type Leak, type Report, installRecorderScript, leakingReports } from "./leaks";
import {
  type Named,
  SIGN_OUT,
  SIGNED_IN_PREFIX,
  type SyntheticUser,
  signedInText,
} from "./support";

// Query values that an address of the application can hold: an ID or an option key (DEC-29.5:
// URLs hold IDs only). A name, a title or a search term never matches.
const ADDRESS_VALUE = /^(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[a-z_]+)$/;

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

// The frame check of a tab that learns of a session end only at its next focus (packet 034).
// Until the tab hears from the server, it keeps the view that it already shows (AC-29 rule 9:
// content already shown cannot be recalled), and its focus refresh can render that view again.
// Packet 029 removes this boundary: the live channel purges the tab at once and drops a queued
// refetch. The check:
// - before the first frame without the user bar of A, a frame shows no text of A that was not
//   already on the screen before the session ended
// - from that frame on, no frame shows any text of A.
export function focusLeaks(
  reports: Report[],
  forbidden: string[],
  userBar: string,
  shownBefore: string,
): Leak[] {
  const shown = reports.filter((report) => report.event !== "pageshow");
  const settled = shown.findIndex((report) => !report.text.includes(userBar));
  const stale = settled === -1 ? shown : shown.slice(0, settled);
  const after = settled === -1 ? [] : shown.slice(settled);
  const fresh = forbidden.filter((text) => !shownBefore.includes(text));
  return [...leakingReports(stale, fresh), ...leakingReports(after, forbidden)];
}

// The frames of a tab before its first frame without the user bar of A.
export function staleFrames(reports: Report[], userBar: string): number {
  const shown = reports.filter((report) => report.event !== "pageshow");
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
        leaks: (from, forbidden, to) => leakingReports(reports().slice(from, to), forbidden),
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
// query value is an ID or an option key.
export function expectIdOnlyAddresses(addresses: string[], forbidden: string[]): void {
  const shown = addresses.filter(isApplicationAddress);
  expect(shown.length, "application addresses").toBeGreaterThan(0);
  for (const address of shown) {
    const url = new URL(address);
    const decoded = decodeURIComponent(url.pathname + url.search + url.hash);
    for (const text of forbidden) {
      expect(decoded, `address ${address} holds "${text}"`).not.toContain(text);
    }
    for (const [key, value] of url.searchParams) {
      expect(value, `address ${address}: query ${key}`).toMatch(ADDRESS_VALUE);
    }
  }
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

// The text that a tab shows now, before the session ends in another tab or on the server.
export async function shownText(page: Page): Promise<string> {
  return page.evaluate(() => document.body.innerText);
}

// The page text, the values of the form fields and the history state of the current entry hold
// no forbidden text. The browser storage and the Cache Storage are empty: the application keeps
// no data there (DEC-29.5).
export async function expectNoStoredData(page: Page, forbidden: string[]): Promise<void> {
  const state = await page.evaluate(async () => ({
    text: document.body.innerText,
    fields: Array.from(document.forms)
      .flatMap((form) => Array.from(form.elements))
      .map((element) => (element as HTMLInputElement).value ?? ""),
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
