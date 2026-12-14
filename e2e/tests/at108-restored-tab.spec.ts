// Packet 034 AC3 (AT-108, AC-29, DEC-29.5): a tab of user A keeps a board of A in the
// back-forward cache. A signs out in another tab, and user B signs in there. The tab of A then
// goes Back. The browser restores the board document from the cache, and the page shows none of
// A's data, even in the first frame. This project keeps the back-forward cache on. Round 2: the
// recorder starts before the sign-out in tab one, and both tabs must report frames.
import { expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectRestoredFromCache,
  expectSignedInAs,
  firstUserTexts,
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
  visibleData,
  waitForStableView,
} from "./browser-state";
import { CREATE_TASK, MY_TASKS, USERS, signIn, signOut } from "./support";

const first = USERS.owner;
const second = USERS.viewer;
// Any document outside the application. Leaving the board by a normal navigation puts its
// document in the back-forward cache.
const OTHER_DOCUMENT = "/dex/.well-known/openid-configuration";

test("a tab restored from the back-forward cache shows no data of A (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = recordAddresses(two);
  const cacheNotUsed = await recordCacheNotUsed(context, two);

  // Round 3 (packet 048): the accounts and the write indexes of the session phases.
  let firstAccount = "";
  let endFrom = 0;
  let secondFrom = 0;
  let secondAccount = "";
  await test.step("A signs in in tab one", async () => {
    await signIn(one, first);
    firstAccount = await currentAccount(one);
  });

  const firstData = await test.step("tab two: the board of Data warehouse as a full page load", async () => {
    await two.goto("/projects");
    const data = await visibleData(two);
    await two.goto(`/projects/${project(data, "Data warehouse").id}`);
    await expect(two.getByRole("region", { name: /^To Do \(\d+\)$/ })).toBeVisible();
    return data;
  });
  const boardPath = new URL(two.url()).pathname;

  await test.step("tab two leaves the board for another document", async () => {
    await two.goto(OTHER_DOCUMENT);
    expect(new URL(two.url()).pathname).toBe(OTHER_DOCUMENT);
  });

  // Packet 029 rounds 3 and 6: the fresh document of tab two made tab one mount again, and its
  // reads wait for the /me checks of the doubt. Those frames belong to the valid session of A.
  // The recorder starts when the view of tab one is stable.
  await waitForStableView(one);
  const secondData = await test.step("tab one: A signs out, then B signs in", async () => {
    // Round 2: the recorder counts from before the account transition of tab one.
    tabs.arm();
    endFrom = historyWrites.length;
    await signOut(one);
    secondFrom = historyWrites.length;
    await one.goto("/");
    await one.getByRole("link", { name: "Sign in" }).click();
    await loginOnDex(one, second);
    secondAccount = await currentAccount(one);
    return visibleData(one);
  });
  // Round 2 (packet 048): the IDs that only A reads. No history state of B names them.
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbidden = [
    ...firstUserTexts(first, onlyFirst(firstData, secondData)),
    MY_TASKS,
    CREATE_TASK,
    "Search projects and tasks",
  ];

  const reports = tabs.reportsOf(two);
  let restoreFrom = 0;
  await test.step("tab two goes Back: the board document comes from the cache and shows B", async () => {
    restoreFrom = reports.mark();
    await two.goBack({ waitUntil: "commit" });
    expect(new URL(two.url()).pathname).toBe(boardPath);
    await expectSignedInAs(two, second, forbidden, hiddenForSecond);
    // B cannot read Data warehouse, so the board shows the answer for a missing project.
    await expect(two.getByRole("alert")).toHaveText("This project was not found.");
  });

  await test.step("prove the restore from the cache, then check every frame", async () => {
    console.log(`restored tab: reasons ${JSON.stringify(cacheNotUsed)}`);
    expectRestoredFromCache(reports.reports, boardPath, cacheNotUsed, restoreFrom);
    // Tab one clears before it renders, from the sign-out on. Tab two shows only B.
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...reports.leaks(0, forbidden)];
    expect(leaks, "frames with data of A after the sign-out of A").toEqual([]);
    expectIdOnlyAddresses(addresses, forbidden);
    const second = { from: secondFrom, account: secondAccount, hidden: hiddenForSecond };
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom, second);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
