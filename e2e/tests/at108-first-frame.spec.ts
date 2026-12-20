// Packet 071 (AT-108, AC-29, DEC-29.5, DEC-50.9): the history state and the browser storage of
// each tab before its first render and at its first frame after a session end. The recorder of
// first-frame.ts reads them in the page at the moment that a tab learns of the end, at its first
// change of the document after that moment and at its first animation frame, before the paint.
// - sign-out: tab one before its first render (AT-108.1), tab two in the background (AT-108.19,
//   AT-108.35, AT-108.36)
// - account switch: tabs one and two of A in the background while B signs in in tab three
//   (AT-108.21, AT-108.37, AT-108.38)
// - session expiry: tabs one and two of A in the background (AT-108.24, AT-108.39, AT-108.40).
// Headless Chromium shows every tab as visible (packet 034 probe), so a background tab still
// paints frames before it hears of the end. A hidden tab paints none. The first frame of a
// background tab is therefore its first frame after it learns of the end.
// Known failure: the Cache Storage still holds the seeded cache at the first render (and in the
// switch and expiry cases at the first frame). knownCacheFailure() marks these checks.
// Each case also seeds every storage area and keeps a board return state of A in the history of
// each tab, so a skipped purge leaves an entry that the checks find.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import {
  type Visible,
  currentAccount,
  expectIdOnlyAddresses,
  expectSignedOut,
  firstUserTexts,
  focusTab,
  historyWriteProblems,
  loginOnDex,
  onlyFirst,
  onlyFirstIds,
  project,
  recordAddresses,
  recordApiCaching,
  recordHistoryWrites,
  recordTabs,
  returnState,
  seedBrowserStorage,
  sessionEndPhases,
  storedSeeds,
  visibleData,
  waitForStableView,
} from "./browser-state";
import {
  type FirstFrames,
  type Snapshot,
  cacheProblems,
  expectStateBeforePurge,
  expectWrittenRender,
  firstWatch,
  historyProblems,
  recordFirstFrames,
  storageProblems,
  waitForWatch,
} from "./first-frame";
import { forbiddenTexts } from "./leaks";
import { type SyntheticUser, USERS, column, signIn, signOut, signedInText } from "./support";

const ALL_SEEDS = ["localStorage", "sessionStorage", "Cache Storage"];
const BOARD = "Data warehouse";
// The idle limit of the e2e stack plus the server tolerance is 90 seconds (refer to
// at108-session-expiry.spec.ts). The session ends 60 to 90 seconds after the last user action.
const EXPIRY_WAIT = 150_000;

// A task page of the board, opened from the board: the history entry holds the board return
// state of A.
async function openTaskFromBoard(page: Page, data: Visible): Promise<void> {
  const board = project(data, BOARD);
  const task = data.tasks.find((item) => item.projectId === board.id);
  expect(task, `a task of ${BOARD}`).toBeDefined();
  await page.goto("/projects");
  await page.getByRole("link", { name: BOARD, exact: true }).click();
  await expect(column(page, "To Do")).toBeVisible();
  await page.getByRole("link", { name: task?.title ?? "" }).first().click();
  await expect(page).toHaveURL(new RegExp(`/tasks/${task?.id}$`));
  await expect.poll(async () => (await returnState(page))?.projectId, "the board return state").toBe(board.id);
}

// A signs in in tab one. Both tabs open a task page from the board, and every storage area of
// both tabs gets a seeded entry.
async function prepareTwoTabs(
  context: BrowserContext,
  [one, two]: Page[],
  person: SyntheticUser,
): Promise<{ data: Visible; firstAccount: string }> {
  const data = await test.step("A signs in in tab one and both tabs open a task page", async () => {
    await focusTab(context, one);
    await signIn(one, person);
    const visible = await visibleData(one);
    await openTaskFromBoard(one, visible);
    await focusTab(context, two);
    await openTaskFromBoard(two, visible);
    return visible;
  });
  const firstAccount = await currentAccount(one);
  await test.step("seed entries that the purge must remove, in both tabs", async () => {
    for (const page of [one, two]) {
      await seedBrowserStorage(page);
      expect(await storedSeeds(page)).toEqual(ALL_SEEDS);
    }
  });
  // Packet 029: the focus refresh of each tab ends first, so no render of the valid session
  // follows the arm.
  await waitForStableView(one);
  await waitForStableView(two);
  return { data, firstAccount };
}

// The problems of the Cache Storage in the snapshots of each case, for its known failure below.
const cacheFindings = new Map<string, string[]>();

function recordCacheFindings(key: string, snapshots: Snapshot[], frames: FirstFrames): void {
  const found = snapshots.flatMap((snapshot) => cacheProblems(snapshot, frames.deletes));
  cacheFindings.set(key, found);
  test.info().annotations.push({ type: "Cache Storage", description: JSON.stringify(found) });
  console.log(`${key}: Cache Storage problems ${JSON.stringify(found)}`);
}

// Known application failure (packet 071): clearBrowserState() in web/src/api.ts clears the
// Cache Storage asynchronously, and the tab renders its loading view before the delete ends.
// The first render, and in the switch and expiry cases also the first frame, still find the
// seeded cache. The test packet does not fix the application, so this test is expected to fail.
// When the application clears the Cache Storage before it renders, Playwright reports this test
// as passing unexpectedly, and the mark must go.
function knownCacheFailure(key: string, cases: string): void {
  test.fail(`${cases}: the Cache Storage holds no cache of A before the first render and frame (${key})`, () => {
    const found = cacheFindings.get(key);
    test.skip(found === undefined, `the ${key} case did not record its snapshots`);
    expect(found, "Cache Storage at the first render and frame").toEqual([]);
  });
}

test("sign-out: tab one before its first render, tab two before its first frame (AT-108)", async ({
  context,
}) => {
  const person = USERS.owner;
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const frames = await recordFirstFrames(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = [one, two].map(recordAddresses);
  const { data, firstAccount } = await prepareTwoTabs(context, [one, two], person);
  const forbidden = forbiddenTexts(person, [...data.projects.map((item) => item.name), ...data.titles]);

  await focusTab(context, one);
  await waitForStableView(one);
  const [markOne, markTwo] = [frames.of(one).length, frames.of(two).length];
  const endFrom = historyWrites.length;
  const cacheOfSignOut: Snapshot[] = [];
  tabs.arm();
  await test.step("A signs out in tab one", async () => {
    await signOut(one);
  });

  await test.step("tab two clears with no focus: the sign-in link", async () => {
    await expectSignedOut(two, forbidden);
  });

  await test.step("AT-108.1: tab one holds no state of A before its first render", async () => {
    // Round 4: tab one can go straight to the signed-out page with no render in the old document.
    // So the test waits for the signal and the start of the signed-out page only.
    const signedOutStart = () =>
      frames.of(one).slice(markOne).some((item) => item.moment === "start" && item.path === "/auth/signed-out");
    await waitForWatch(frames, one, markOne, ["signal"], "tab one");
    await expect.poll(signedOutStart, { message: "tab one: the start of the signed-out page" }).toBe(true);
    const after = frames.of(one).slice(markOne);
    const signal = after.find((item) => item.moment === "signal");
    // Tab two can hear of the end first (4001) and tell tab one through the session channel,
    // before tab one handles its own logout answer. The first signal starts the watch.
    expect(signal?.signal, "the signal of tab one").toMatch(/^(sign-out answer|session channel|live close 4001)$/);
    // Round 4: no cache control here. The server ends the session at the logout, so tab two can
    // delete the shared seeded cache before tab one handles its answer. leak-check.spec.ts holds
    // the cache control on a static page.
    expectStateBeforePurge(signal as Snapshot, "tab one");
    // The signed-out page of the API is a new document. Its start comes before its first render.
    const signedOut = after.find((item) => item.moment === "start" && item.path === "/auth/signed-out") as Snapshot;
    // A render of the old document before the signed-out page is optional. If one came, it is the
    // first render after the signal, so it holds no state of A and comes from a wrapped write.
    const render = after.find(
      (item) => item.moment === "render" && item.document === signal?.document && item.time < signedOut.time,
    );
    if (render !== undefined) {
      expectWrittenRender(render, "tab one");
    }
    const shown = render === undefined ? [signedOut] : [render, signedOut];
    expect(shown.flatMap(historyProblems), "AT-108.1: the history state").toEqual([]);
    expect(shown.flatMap(storageProblems), "AT-108.1: localStorage and sessionStorage").toEqual([]);
    cacheOfSignOut.push(...shown);
  });

  await test.step("AT-108.19, AT-108.35, AT-108.36: tab two before its first render and frame", async () => {
    await waitForWatch(frames, two, markTwo, ["signal", "render", "frame"], "tab two");
    const watch = firstWatch(frames.of(two), markTwo, "tab two");
    expectStateBeforePurge(watch.signal, "tab two");
    expect(historyProblems(watch.frame), "AT-108.19: the history state at the first frame").toEqual([]);
    const shown = [watch.render, watch.frame];
    expect(shown.flatMap(storageProblems), "AT-108.36: localStorage and sessionStorage").toEqual([]);
    expect(historyProblems(watch.render), "the history state at the first render").toEqual([]);
    cacheOfSignOut.push(...shown);
    recordCacheFindings("sign-out", cacheOfSignOut, frames);
  });

  await test.step("no frame of either tab after the sign-out showed data of A", async () => {
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...tabs.reportsOf(two).leaks(0, forbidden)];
    expect(leaks, "frames with signed-in content or data of A after the sign-out").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

knownCacheFailure("sign-out", "AT-108.1, AT-108.35");

test("account switch: both tabs of A before their first frame (AT-108)", async ({ context }) => {
  const first = USERS.owner;
  const second = USERS.contributor;
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const frames = await recordFirstFrames(context);
  const [one, two, three] = [await context.newPage(), await context.newPage(), await context.newPage()];
  const addresses = [one, two].map(recordAddresses);
  const { data, firstAccount } = await prepareTwoTabs(context, [one, two], first);

  const marks = [frames.of(one).length, frames.of(two).length];
  const endFrom = historyWrites.length;
  const cacheOf: Snapshot[] = [];
  tabs.arm();
  const secondData = await test.step("tab three: B signs in through Dex in the same browser", async () => {
    await focusTab(context, three);
    await three.goto("/auth/login");
    await loginOnDex(three, second);
    return visibleData(three);
  });
  const secondAccount = await currentAccount(three);
  const forbidden = firstUserTexts(first, onlyFirst(data, secondData));

  await test.step("tabs one and two show B with no focus", async () => {
    for (const page of [one, two]) {
      await expect(page.getByText(signedInText(second))).toBeVisible();
    }
  });

  const named: [Page, number, string][] = [
    [one, marks[0], "tab one"],
    [two, marks[1], "tab two"],
  ];
  await test.step("AT-108.21, AT-108.37, AT-108.38: each tab of A before its first render and frame", async () => {
    for (const [page, mark, name] of named) {
      await waitForWatch(frames, page, mark, ["signal", "render", "frame"], name);
      const watch = firstWatch(frames.of(page), mark, name);
      expectStateBeforePurge(watch.signal, name);
      const shown = [watch.render, watch.frame];
      expect(historyProblems(watch.frame), `AT-108.21: ${name}, history state`).toEqual([]);
      expect(shown.flatMap(storageProblems), `AT-108.38: ${name}`).toEqual([]);
      expect(historyProblems(watch.render), `${name}: history state at the render`).toEqual([]);
      cacheOf.push(...shown);
    }
    recordCacheFindings("switch", cacheOf, frames);
  });

  await test.step("no frame of either tab of A after the switch showed data of A", async () => {
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...tabs.reportsOf(two).leaks(0, forbidden)];
    expect(leaks, "frames with data of A after the switch").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    // The writes of A until the switch, then the purge writes and the writes of B.
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: endFrom, context: { account: secondAccount, hidden: onlyFirstIds(data, secondData) } },
    ];
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

knownCacheFailure("switch", "AT-108.37");

test("session expiry: both tabs of A before their first frame (AT-108)", async ({ context }) => {
  const person = USERS.contributor;
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const frames = await recordFirstFrames(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = [one, two].map(recordAddresses);
  const { data, firstAccount } = await prepareTwoTabs(context, [one, two], person);
  const forbidden = forbiddenTexts(person, [...data.projects.map((item) => item.name), ...data.titles]);

  const marks = [frames.of(one).length, frames.of(two).length];
  const endFrom = historyWrites.length;
  const cacheOf: Snapshot[] = [];
  tabs.arm();
  await test.step("wait with no user action and no focus until both tabs show the sign-in link", async () => {
    // No in-page read: a 401 of the test itself would start the watch of the tab.
    for (const page of [one, two]) {
      await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible({ timeout: EXPIRY_WAIT });
    }
  });

  const named: [Page, number, string][] = [
    [one, marks[0], "tab one"],
    [two, marks[1], "tab two"],
  ];
  await test.step("AT-108.24, AT-108.39, AT-108.40: each tab before its first render and frame", async () => {
    for (const [page, mark, name] of named) {
      await waitForWatch(frames, page, mark, ["signal", "render", "frame"], name);
      const watch = firstWatch(frames.of(page), mark, name);
      expectStateBeforePurge(watch.signal, name);
      const shown = [watch.render, watch.frame];
      expect(historyProblems(watch.frame), `AT-108.24: ${name}, history state`).toEqual([]);
      expect(shown.flatMap(storageProblems), `AT-108.40: ${name}`).toEqual([]);
      expect(historyProblems(watch.render), `${name}: history state at the render`).toEqual([]);
      cacheOf.push(...shown);
    }
    recordCacheFindings("expiry", cacheOf, frames);
  });

  await test.step("both tabs are signed out, and no frame after the expiry showed data of A", async () => {
    for (const page of [one, two]) {
      await expectSignedOut(page, forbidden);
    }
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...tabs.reportsOf(two).leaks(0, forbidden)];
    expect(leaks, "frames with signed-in content or data of A after the expiry").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

knownCacheFailure("expiry", "AT-108.39");
