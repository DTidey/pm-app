// Packet 034 AC5 (AT-108, AC-29 rule 7, SES-01): session expiry. The e2e stack sets the idle
// limit to its minimum, 60 seconds (PM_SESSION_IDLE_SECONDS, MIN_IDLE_SECONDS). The server adds
// a tolerance of 30 seconds (IDLE_TOLERANCE). User A leaves three tabs open until the session
// expires. Packet 029: the live channel closes each connection at the deadline (4001), so each
// open tab clears at once, with no focus, and its frames pass the strict check. The next action
// signs in again, as user B. Round 2: the board return state and seeded storage entries prove the purge,
// and B uses Back and Forward and a tab restored from the back-forward cache.
import { expect, test } from "@playwright/test";

import {
  backAndForward,
  expectIdOnlyAddresses,
  expectRestoredFromCache,
  expectSignedInAs,
  expectSignedOut,
  firstUserTexts,
  focusTab,
  historyStep,
  historyWriteProblems,
  sessionEndPhases,
  currentAccount,
  loginOnDex,
  onlyFirst,
  onlyFirstIds,
  project,
  recordAddresses,
  recordApiCaching,
  recordCacheNotUsed,
  recordHistoryWrites,
  recordTabs,
  seedBrowserStorage,
  storedSeeds,
  visibleData,
  waitForStableView,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import {
  CREATE_PROJECT,
  CREATE_TASK,
  MY_TASKS,
  PROJECTS,
  USERS,
  column,
  escapeRegExp,
  signIn,
} from "./support";

const person = USERS.contributor;
const second = USERS.viewer;
// The idle limit of the e2e stack plus the server tolerance is 90 seconds. The last activity
// write can be 30 seconds old, so the session ends 60 to 90 seconds after the last user action.
const EXPIRY_WAIT = 150_000;
// Any document outside the application. Leaving a page by a normal navigation puts its document
// in the back-forward cache.
const OTHER_DOCUMENT = "/dex/.well-known/openid-configuration";

test("an expired session shows no signed-in data, and the next action signs in again (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const [one, two, three] = [
    await context.newPage(),
    await context.newPage(),
    await context.newPage(),
  ];
  const addresses = [one, two, three].map(recordAddresses);
  const cacheNotUsed = await recordCacheNotUsed(context, three);

  let taskPath = "";
  // Round 3 (packet 048): the accounts and the write indexes of the session phases.
  let firstAccount = "";
  let endFrom = 0;
  const data = await test.step("A signs in in tab one and opens a task page from the board", async () => {
    await focusTab(context, one);
    await signIn(one, person);
    firstAccount = await currentAccount(one);
    await one.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(one.getByRole("link", { name: "Data warehouse" })).toBeVisible();
    const visible = await visibleData(one);
    const warehouse = project(visible, "Data warehouse");
    const task = visible.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    taskPath = `/tasks/${task?.id}`;
    await one.getByRole("link", { name: "Data warehouse" }).click();
    await one.getByRole("link", { name: task?.title ?? "" }).first().click();
    const heading = new RegExp(`^${escapeRegExp(task?.title ?? "")} \\(T-\\d+\\)$`);
    await expect(one.getByRole("heading", { level: 2, name: heading })).toBeVisible();
    // The card link of the board (web/src/BoardColumn.tsx) stores the board return state.
    const state = await one.evaluate(() => window.history.state as { projectId?: string } | null);
    expect(state?.projectId, "the board return state before the expiry").toBe(warehouse.id);
    return visible;
  });
  const forbidden = forbiddenTexts(person, [
    ...data.projects.map((item) => item.name),
    ...data.titles,
  ]);

  await test.step("tab two: the board of Data warehouse", async () => {
    await focusTab(context, two);
    await two.goto(`/projects/${project(data, "Data warehouse").id}`);
    await expect(column(two, "To Do")).toBeVisible();
  });

  await test.step("tab three: the task page as a full page load, then another document", async () => {
    await focusTab(context, three);
    await three.goto(taskPath);
    await expect(three.getByRole("heading", { level: 2, name: /\(T-\d+\)$/ })).toBeVisible();
    await three.goto(OTHER_DOCUMENT);
  });

  await test.step("seed entries that the purge must remove, in tabs one and two", async () => {
    for (const page of [one, two]) {
      await seedBrowserStorage(page);
      expect(await storedSeeds(page)).toEqual(["localStorage", "sessionStorage", "Cache Storage"]);
    }
  });

  // Packet 029 round 3 (PM-109 A): each fresh document makes its siblings mount again. The
  // recorder starts when the views are stable.
  await waitForStableView(one);
  await waitForStableView(two);
  await test.step("wait without user action until the server ends the session", async () => {
    // Packet 029: the purge of each tab can come before the poll sees the 401.
    endFrom = historyWrites.length;
    tabs.arm();
    // An in-page read carries the session cookie, but no X-PM-Interaction marker, so it never
    // counts as activity (SES-01 item 3). It changes no view of the application.
    const status = () => one.evaluate(async () => (await fetch("/api/v1/me")).status);
    await expect
      .poll(status, {
        message: "GET /api/v1/me after the idle limit",
        timeout: EXPIRY_WAIT,
        intervals: [5_000],
      })
      .toBe(401);
  });

  await test.step("tab one clears with no focus: the sign-in link, no return state, no seeds", async () => {
    await expectSignedOut(one, forbidden);
    expect(await one.evaluate(() => window.history.state), "the board return state").toBeNull();
    expect(await storedSeeds(one), "seeded entries after the expiry").toEqual([]);
  });

  await test.step("tab two clears with no focus: the sign-in link and no seeds", async () => {
    await expectSignedOut(two, forbidden);
    expect(await storedSeeds(two), "seeded entries after the expiry").toEqual([]);
  });

  const signInFrom = tabs.reportsOf(one).mark();
  const secondFrom = historyWrites.length;
  let secondAccount = "";
  const secondData = await test.step("the next action in tab one signs in again, as B", async () => {
    await focusTab(context, one);
    await one.getByRole("link", { name: "Sign in" }).click();
    await loginOnDex(one, second);
    secondAccount = await currentAccount(one);
    return visibleData(one);
  });
  // A's data that B cannot read, A's user bar, and the controls that a Portfolio viewer never
  // gets.
  // Round 2 (packet 048): the IDs that only A reads. No history state of B names them.
  const hiddenForSecond = onlyFirstIds(data, secondData);
  const forbiddenForSecond = [
    ...firstUserTexts(person, onlyFirst(data, secondData)),
    MY_TASKS,
    CREATE_TASK,
    CREATE_PROJECT,
    "Search projects and tasks",
  ];

  await test.step("B uses Back and Forward in tab one through the entries of A", async () => {
    const seen = await backAndForward(one, "/projects", 8, () =>
      expectSignedInAs(one, second, forbiddenForSecond, hiddenForSecond),
    );
    console.log(`session expiry: pages of B ${JSON.stringify(seen)}`);
    expect(seen, "the task page entry of A").toContain(taskPath);
    expect(new URL(one.url()).pathname).toBe("/");
  });

  await test.step("tab three goes Back: the task page of A comes from the cache and shows B", async () => {
    await focusTab(context, three);
    const from = tabs.reportsOf(three).mark();
    expect(await historyStep(three, "back"), "a Back entry").toBe(true);
    expect(new URL(three.url()).pathname).toBe(taskPath);
    await expectSignedInAs(three, second, forbiddenForSecond, hiddenForSecond);
    expectRestoredFromCache(tabs.reportsOf(three).reports, taskPath, cacheNotUsed, from);
  });

  await test.step("no frame after the expiry showed data of A", async () => {
    // Packet 029 replaces the focus check of packet 034 (PM-23 A): every tab uses the strict check.
    const leaks = [
      ...tabs.reportsOf(one).leaks(0, forbidden, signInFrom),
      ...tabs.reportsOf(two).leaks(0, forbidden),
      ...tabs.reportsOf(one).leaks(signInFrom, forbiddenForSecond),
      ...tabs.reportsOf(three).leaks(0, forbiddenForSecond),
    ];
    expect(leaks, "frames with signed-in content or data of A after the expiry").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const second = { from: secondFrom, account: secondAccount, hidden: hiddenForSecond };
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom, second);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
