// Packet 015 AC9 (N-017, DEC-29.5, 03-access-control AC-29 C part): after sign-out, the browser
// Back button shows no signed-in content and no user data.
//
// Review round 2: this project starts Chromium without Playwright's default switch
// --disable-back-forward-cache (playwright.config.ts). The signed-in history entries come from
// full document loads, so Back can restore them from the back-forward cache or the HTTP cache.
// The test records which path happened, and fails when it cannot prove one of them.
import { type Page, expect, test } from "@playwright/test";

import { type Named, USERS, signIn, signOut } from "./support";

// At most this many Back steps. The history before the application holds the Dex pages.
const MAX_BACK_STEPS = 6;
// Reasons that come from the browser set-up, not from the page. With one of them, the test
// proves nothing about the back-forward cache, so it fails.
const SET_UP_REASONS = [
  "BackForwardCacheDisabled",
  "BackForwardCacheDisabledByCommandLine",
  "BackForwardCacheDisabledForDelegate",
  "BackForwardCacheDisabledForPrerender",
];

interface BoardColumnData {
  items: { title: string }[];
}

// One report of the recorder in the page.
interface Report {
  event: "pagehide" | "pageshow" | "first-frame" | "change";
  persisted: boolean;
  path: string;
  text: string;
}

// How the browser showed a page after Back.
interface Restore {
  path: string;
  // "back-forward-cache": the old document came back (pageshow with persisted true).
  // "new-document": the browser loaded a new document, from the HTTP cache or the network.
  // "same-document": a history entry of the same document (pushState), no new document.
  how: "back-forward-cache" | "new-document" | "same-document";
  navigationType: string;
  // Chromium's reasons when it did not restore the page from the back-forward cache. The web
  // API masks the internal reasons, so the DevTools protocol event gives the names.
  notRestoredReasons: string[];
  cacheNotUsedReasons: string[];
  // 0 bytes: the document came from the HTTP cache.
  transferSize: number;
}

// The names and titles that the session can see, read in the page with the session cookie.
// An in-page read adds no history entry.
async function sessionData(page: Page, projectId: string): Promise<string[]> {
  return page.evaluate(async (id) => {
    const read = async (path: string) => (await fetch(path, { cache: "no-store" })).json();
    const projects = (await read("/api/v1/projects")) as { items: Named[] };
    const board = (await read(`/api/v1/projects/${id}/board`)) as { columns: BoardColumnData[] };
    return [
      ...projects.items.map((project) => project.name),
      ...board.columns.flatMap((boardColumn) => boardColumn.items.map((item) => item.title)),
    ];
  }, projectId);
}

function isApplicationPage(url: string): boolean {
  const path = new URL(url).pathname;
  return !path.startsWith("/dex") && !path.startsWith("/auth/");
}

// The navigation entry of the current document. For a page from the back-forward cache, the
// entry is the one of the original load, so the pageshow report decides that case.
async function navigationEntry(
  page: Page,
): Promise<Omit<Restore, "how" | "path" | "cacheNotUsedReasons">> {
  return page.evaluate(() => {
    const entry = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming & {
      notRestoredReasons?: { reasons?: { reason: string }[] | null } | null;
    };
    const reasons = entry.notRestoredReasons?.reasons ?? [];
    return {
      navigationType: entry.type,
      notRestoredReasons: reasons.map((item) => item.reason),
      transferSize: entry.transferSize,
    };
  });
}

async function expectNoSessionContent(page: Page, secrets: string[]): Promise<void> {
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText("Signed in as")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);
  const text = await page.locator("body").innerText();
  for (const secret of secrets) {
    expect(text, `page text after Back holds "${secret}"`).not.toContain(secret);
  }
  const storage = await page.evaluate(() => [localStorage.length, sessionStorage.length]);
  expect(storage, "localStorage and sessionStorage").toEqual([0, 0]);
  const status = await page.evaluate(async () => (await fetch("/api/v1/me")).status);
  expect(status, "GET /api/v1/me").toBe(401);
}

test("Back after sign-out shows no signed-in content and no user data (N-017)", async ({
  page,
  context,
}) => {
  // A recorder in every document. It reports pagehide and pageshow with `persisted`, the page
  // text at the first frame after a pageshow (the text that the browser paints), and the page
  // text after every change. Only reports after the first Back count as leaks.
  const reports: Report[] = [];
  let armed = false;
  await context.exposeBinding("pmE2eReport", (_source, report: Report) => {
    if (armed) {
      reports.push(report);
    }
  });
  await context.addInitScript(() => {
    const target = window as unknown as { pmE2eReport?: (report: unknown) => Promise<void> };
    const send = (event: string, persisted = false) =>
      void target.pmE2eReport?.({
        event,
        persisted,
        path: location.pathname,
        text: document.body?.innerText ?? "",
      });
    new MutationObserver(() => send("change")).observe(document, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    window.addEventListener("pagehide", (event) => send("pagehide", event.persisted));
    window.addEventListener("pageshow", (event) => {
      send("pageshow", event.persisted);
      requestAnimationFrame(() => send("first-frame", event.persisted));
    });
  });

  // Chromium only: the DevTools protocol names each reason why Back did not use the cache.
  const cacheNotUsed: string[][] = [];
  const devtools = await context.newCDPSession(page);
  await devtools.send("Page.enable");
  devtools.on("Page.backForwardCacheNotUsed", (event) => {
    cacheNotUsed.push(event.notRestoredExplanations.map((item) => item.reason));
  });

  let secrets: string[] = [];
  let boardPath = "";
  await test.step("sign in as contributor and open the list and a board as full page loads", async () => {
    await signIn(page, USERS.contributor);
    await page.getByRole("link", { name: "Website relaunch" }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]{36}$/);
    boardPath = new URL(page.url()).pathname;
    // Full document loads, not client routing: each one is its own history entry with its own
    // document, which the browser can keep in the back-forward cache.
    await page.goto("/projects");
    await expect(page.getByRole("link", { name: "Website relaunch" })).toBeVisible();
    await page.goto(boardPath);
    await expect(page.getByRole("region", { name: /^To Do \(\d+\)$/ })).toBeVisible();
    secrets = await sessionData(page, boardPath.split("/").pop() ?? "");
    expect(secrets).toContain("Website relaunch");
    expect(secrets.length).toBeGreaterThan(5);
  });

  await test.step("sign out", async () => {
    await signOut(page);
  });

  const restores: Restore[] = [];
  await test.step("Back until the browser leaves the application: no session content", async () => {
    armed = true;
    for (let step = 0; step < MAX_BACK_STEPS; step += 1) {
      const before = page.url();
      const timeOrigin = await page.evaluate(() => performance.timeOrigin);
      const shownFrom = reports.length;
      const notUsedFrom = cacheNotUsed.length;
      // A page from the back-forward cache fires no load event, so wait for the commit only.
      // expectNoSessionContent() then waits for the signed-out state of the page.
      await page.goBack({ waitUntil: "commit" });
      if (page.url() === before || !isApplicationPage(page.url())) {
        break;
      }
      await expectNoSessionContent(page, secrets);
      const path = new URL(page.url()).pathname;
      const restored = reports
        .slice(shownFrom)
        .some((report) => report.event === "pageshow" && report.persisted && report.path === path);
      const entry = await navigationEntry(page);
      const cacheNotUsedReasons = cacheNotUsed.slice(notUsedFrom).flat();
      const sameDocument = (await page.evaluate(() => performance.timeOrigin)) === timeOrigin;
      const how = restored ? "back-forward-cache" : sameDocument ? "same-document" : "new-document";
      restores.push({ path, how, ...entry, cacheNotUsedReasons });
    }
  });

  await test.step("prove the restore path of each page, then check for leaks", async () => {
    const summary = JSON.stringify(restores, null, 2);
    console.log(`Back restore paths:\n${summary}`);
    test.info().annotations.push({ type: "Back restore paths", description: summary });
    expect(restores.length, "application pages reached with Back").toBeGreaterThanOrEqual(2);
    // The first Back goes to /projects, a full page load that the browser left by a normal
    // navigation. The browser must restore it from the back-forward cache, or name the page
    // reasons why not. Without either, no cached restore was attempted, and the test fails.
    const [first] = restores;
    expect(first.path, "the first Back shows the list page").toBe("/projects");
    expect(first.how, "the first Back loads a document").not.toBe("same-document");
    for (const restore of restores.filter((item) => item.how === "new-document")) {
      expect(restore.navigationType, `${restore.path}: a history navigation`).toBe("back_forward");
      expect(restore.cacheNotUsedReasons, `${restore.path}: reasons`).not.toEqual([]);
      for (const reason of SET_UP_REASONS) {
        expect(restore.cacheNotUsedReasons, `${restore.path}: set-up reason`).not.toContain(reason);
      }
    }
    const leaks = reports.filter(
      (report) =>
        report.event !== "pageshow" && secrets.some((secret) => report.text.includes(secret)),
    );
    expect(leaks, "page text with session data after Back").toEqual([]);
  });
});
