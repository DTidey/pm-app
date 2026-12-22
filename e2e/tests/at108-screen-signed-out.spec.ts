// Packet 034 AC5, round 3 (AT-108, AC-29 rule 7, PM-29 A): the session ends on the server while
// a task page is open. At the next focus, the screen refresh and /me both answer 401. The case
// holds one answer until the other has arrived, so each order runs for certain. In both orders
// the tab purges the board return state, the session storage, localStorage and the Cache
// Storage, and shows no data of A. Before PM-29 A, a screen 401 that came first purged nothing.
// Packet 029: a live channel ends the session before the focus, so this case routes the live
// connection to a silent mock (routeWebSocket). The tab then models a tab without live delivery,
// for example on a network that blocks WebSocket, and learns of the session end at its focus.
import { type Page, expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectSignedOut,
  focusTab,
  historyWriteProblems,
  sessionEndPhases,
  currentAccount,
  project,
  recordAddresses,
  recordApiCaching,
  recordHistoryWrites,
  recordTabs,
  returnState,
  seedBrowserStorage,
  shownText,
  staleFrames,
  storedSeeds,
  visibleData,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import { SIGN_OUT, USERS, column, escapeRegExp, signIn, signedInText } from "./support";

const person = USERS.contributor;
const ME = "/api/v1/me";
const SCREEN = "/api/v1/tasks/";
// Packet 029: the live endpoint (web/src/live.ts).
const LIVE = /\/api\/v1\/live$/;
// Each order names the answer that comes first. The other answer waits for it.
const ORDERS = [
  { name: "the screen 401 before the /me 401", first: SCREEN, held: ME },
  { name: "the /me 401 before the screen 401", first: ME, held: SCREEN },
];

// Sign-out through the API only, with no purge in the browser: the server deletes the session,
// and the open page does not know it yet.
async function endSessionOnServer(page: Page): Promise<void> {
  const status = await page.evaluate(async () => {
    const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
    const answer = await fetch("/auth/logout", {
      method: "POST",
      headers: { "X-PM-CSRF-Token": me.csrf_token },
    });
    return answer.status;
  });
  expect(status, "POST /auth/logout").toBe(204);
}

// Hold every request to `held` until a 401 of `first` has arrived. Returns the order of the 401
// answers of both paths.
async function holdUntil(page: Page, held: string, first: string): Promise<string[]> {
  const order: string[] = [];
  let release: () => void = () => {};
  const released = new Promise<void>((resolve) => {
    release = resolve;
  });
  page.on("response", (response) => {
    const path = new URL(response.url()).pathname;
    if (response.status() !== 401) {
      return;
    }
    const kind = path === ME ? ME : path.startsWith(SCREEN) ? SCREEN : "";
    if (kind !== "" && !order.includes(kind)) {
      order.push(kind);
    }
    if (kind === first) {
      release();
    }
  });
  await page.route(
    (url) => (held === ME ? url.pathname === ME : url.pathname.startsWith(held)),
    async (route) => {
      await released;
      await route.continue();
    },
  );
  return order;
}

// Round 4 (PM-33 A, F1): hold the Cache Storage delete of the purge until the test releases it.
// The page reports when the delete waits, so no fixed wait is needed.
interface HeldDelete {
  pmE2eDeletePending?: boolean;
  pmE2eReleaseDelete?: () => void;
}

async function holdCacheDelete(page: Page): Promise<void> {
  await page.evaluate(() => {
    const target = window as unknown as HeldDelete;
    const original = caches.delete.bind(caches);
    const released = new Promise<void>((resolve) => {
      target.pmE2eReleaseDelete = resolve;
    });
    target.pmE2eDeletePending = false;
    caches.delete = async (name: string) => {
      target.pmE2eDeletePending = true;
      await released;
      return original(name);
    };
  });
}

for (const order of ORDERS) {
  test(`a screen 401 and the /me 401 purge the same state: ${order.name} (AT-108)`, async ({
    context,
  }) => {
    // Packet 029: the live connection opens, but the mock never sends a frame or a close.
    await context.routeWebSocket(LIVE, () => undefined);
    const caching = recordApiCaching(context);
    const historyWrites = await recordHistoryWrites(context);
    const tabs = await recordTabs(context);
    const [page, other] = [await context.newPage(), await context.newPage()];
    const addresses = recordAddresses(page);

    // Round 3 (packet 048): the account of A and the write index of the session end.
    let firstAccount = "";
    const data = await test.step("A signs in and opens a task page from the board", async () => {
      await focusTab(context, page);
      await signIn(page, person);
      firstAccount = await currentAccount(page);
      await page.goto("/projects");
      const visible = await visibleData(page);
      const warehouse = project(visible, "Data warehouse");
      const task = visible.tasks.find((item) => item.projectId === warehouse.id);
      expect(task, "a task of Data warehouse").toBeDefined();
      await page.getByRole("link", { name: "Data warehouse" }).click();
      await expect(column(page, "To Do")).toBeVisible();
      await page.getByRole("link", { name: task?.title ?? "" }).first().click();
      const heading = new RegExp(`^${escapeRegExp(task?.title ?? "")} \\(T-\\d+\\)$`);
      await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
      expect((await returnState(page))?.projectId, "the board return state").toBe(warehouse.id);
      await seedBrowserStorage(page);
      expect(await storedSeeds(page)).toEqual(["localStorage", "sessionStorage", "Cache Storage"]);
      return visible;
    });
    const forbidden = forbiddenTexts(person, [
      ...data.projects.map((item) => item.name),
      ...data.titles,
    ]);

    const shownBefore = await shownText(page);
    const endFrom = historyWrites.length;
    const answers = await test.step("the session ends on the server, and one answer waits", async () => {
      await endSessionOnServer(page);
      await holdCacheDelete(page);
      const recorded = await holdUntil(page, order.held, order.first);
      await focusTab(context, other);
      tabs.arm();
      return recorded;
    });

    await test.step("the tab gets the focus: the sign-in link, no return state, no seeds", async () => {
      await focusTab(context, page);
      // F1: while the purge waits for its Cache Storage delete, the signed-out view is not shown
      // yet. Packet 073 (AC-29 rule 7): the tab renders nothing before the purge ends, so the view
      // already shown stays until then (AC-29 rule 9), and the hide follows the purge.
      const pending = () => page.evaluate(() => (window as unknown as HeldDelete).pmE2eDeletePending);
      await expect.poll(pending, { message: "the held Cache Storage delete" }).toBe(true);
      await expect(page.getByRole("link", { name: "Sign in" })).toHaveCount(0);
      // Packet 073 round 6: the signed-in view of A stays until the purge ends. This reverses the
      // hide during the hold of packet 034 (PM-33 A, F1).
      await expect(page.getByRole("button", { name: SIGN_OUT })).toBeVisible();
      await expect(page.getByRole("heading", { level: 2 }).first()).toBeVisible();
      await page.evaluate(() => (window as unknown as HeldDelete).pmE2eReleaseDelete?.());
      await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
      await expect.poll(() => answers.length, { message: "both 401 answers" }).toBe(2);
      expect(answers, "the order of the 401 answers").toEqual([order.first, order.held]);
      await expectSignedOut(page, forbidden);
      expect(await returnState(page), "the board return state").toBeNull();
      expect(await storedSeeds(page), "seeded entries after the 401").toEqual([]);
    });

    await test.step("no frame after the session end showed data of A", async () => {
      // The tab has no live delivery, so it learns of the session end at its focus (focusLeaks).
      // Packet 029 keeps the focus check only for this case.
      const userBar = signedInText(person);
      const reports = tabs.reportsOf(page);
      const leaks = reports.focusLeaks(0, forbidden, userBar, shownBefore);
      const stale = staleFrames(reports.reports, userBar);
      test.info().annotations.push({ type: "frames before the session check", description: `${stale}` });
      expect(leaks, "frames with signed-in content or data of A after the 401").toEqual([]);
      expectIdOnlyAddresses(addresses, forbidden);
      const phases = sessionEndPhases(historyWrites, firstAccount, endFrom);
      expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
      expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
    });
  });
}
