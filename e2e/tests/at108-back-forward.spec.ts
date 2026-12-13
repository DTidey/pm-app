// Packet 034 AC2 (AT-108, AC-29, DEC-29.5): Back and Forward after sign-out show no signed-in
// data. Then user B signs in in the same tab and uses Back and Forward through the history
// entries of user A. No view shows data of A. The entries are full page loads, so the browser
// can restore them from the back-forward cache (this project keeps the cache on).
import { expect, test } from "@playwright/test";

import {
  cacheRestores,
  expectIdOnlyAddresses,
  expectSignedInAs,
  expectSignedOut,
  firstUserTexts,
  historyStep,
  historyWriteProblems,
  sessionEndPhases,
  currentAccount,
  isApplicationAddress,
  onlyFirst,
  onlyFirstIds,
  project,
  recordAddresses,
  recordApiCaching,
  recordHistoryWrites,
  recordTabs,
  restoreFrameProblems,
  visibleData,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import {
  CREATE_TASK,
  MY_TASKS,
  PROJECTS,
  USERS,
  signIn,
  signOut,
  signedInText,
} from "./support";

const first = USERS.owner;
const second = USERS.viewer;
// At most this many steps in one direction. The history holds the Dex pages of each sign-in.
const MAX_STEPS = 8;

test("Back and Forward after sign-out, and for the next user, show no data of A (AT-108)", async ({
  page,
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const addresses = recordAddresses(page);
  const reports = tabs.reportsOf(page);
  let filteredPath = "";

  // Round 3 (packet 048): the accounts and the write indexes of the session phases.
  let firstAccount = "";
  let endFrom = 0;
  const firstData = await test.step("A signs in", async () => {
    await signIn(page, first);
    firstAccount = await currentAccount(page);
    await page.goto("/projects");
    return visibleData(page);
  });
  const forbidden = forbiddenTexts(first, [
    ...firstData.projects.map((item) => item.name),
    ...firstData.titles,
  ]);

  await test.step("A opens the list, a board and a task page as full page loads, then the list", async () => {
    const warehouse = project(firstData, "Data warehouse");
    const task = firstData.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    await page.goto(`/projects/${warehouse.id}`);
    await expect(page.getByRole("region", { name: /^To Do \(\d+\)$/ })).toBeVisible();
    await page.goto(`/tasks/${task?.id}`);
    await expect(page.getByRole("heading", { level: 2, name: /\(T-\d+\)$/ })).toBeVisible();
    // Round 5 (PM-37 A): in the same document, A returns to the board and sets a team filter.
    // The address and the history entry then hold the filter, stamped with the account of A.
    await page.getByRole("link", { name: "Back to board" }).click();
    await page.getByRole("button", { name: "Show filters" }).click();
    await page.getByRole("checkbox", { name: "Platform" }).check();
    await expect(page).toHaveURL(/\?team=[0-9a-f-]{36}$/);
    filteredPath = new URL(page.url()).pathname;
    // Sign-out replaces the current history entry (web/src/api.ts), so the task page entry stays
    // in the history only when the user leaves it first. The link uses client routing.
    await page.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(page.getByRole("link", { name: "Data warehouse" })).toBeVisible();
  });

  await test.step("A signs out, then Back loads the filtered board entry fresh: no filter", async () => {
    tabs.arm();
    endFrom = historyWrites.length;
    await signOut(page);
    // The sign-out replaced the document of the filtered entry, so Back loads it fresh, with no
    // account in memory. The confirmed 401 drops the query and the state of the stamped entry.
    const from = reports.mark();
    expect(await historyStep(page, "back"), "the filtered board entry of A").toBe(true);
    await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
    expect(new URL(page.url()).pathname).toBe(filteredPath);
    await expect.poll(() => new URL(page.url()).search, { message: "the filter query" }).toBe("");
    expect(await page.evaluate(() => window.history.state), "the history state").toBeNull();
    const fresh = reports.reports
      .slice(from)
      .some((report) => report.event === "pageshow" && !report.persisted && report.path === filteredPath);
    expect(fresh, "a fresh load of the filtered entry").toBe(true);
    await expectSignedOut(page, forbidden);
    expect(await historyStep(page, "forward"), "back to the signed-out page").toBe(true);
    expect(new URL(page.url()).pathname).toBe("/auth/signed-out");
  });

  let backSteps = 0;
  await test.step("Back after sign-out: the signed-out shell on every page of A", async () => {
    const seenAfterSignOut: string[] = [];
    while (backSteps < MAX_STEPS && new URL(page.url()).pathname !== "/projects") {
      expect(await historyStep(page, "back"), "a Back entry").toBe(true);
      backSteps += 1;
      expect(isApplicationAddress(page.url()), page.url()).toBe(true);
      seenAfterSignOut.push(new URL(page.url()).pathname);
      await expectSignedOut(page, forbidden);
    }
    expect(seenAfterSignOut.some((path) => path.startsWith("/tasks/")), "the task page").toBe(true);
    expect(new URL(page.url()).pathname, "Back reaches the list entry of A").toBe("/projects");
  });

  await test.step("Forward after sign-out: the signed-out shell, then the signed-out page", async () => {
    for (let step = 0; step < backSteps; step += 1) {
      expect(await historyStep(page, "forward"), "a Forward entry").toBe(true);
      if (isApplicationAddress(page.url())) {
        await expectSignedOut(page, forbidden);
      }
    }
    expect(new URL(page.url()).pathname).toBe("/auth/signed-out");
  });

  const signInFrom = reports.mark();
  const secondFrom = historyWrites.length;
  let secondAccount = "";
  const secondData = await test.step("B signs in in the same tab", async () => {
    await signIn(page, second);
    secondAccount = await currentAccount(page);
    return visibleData(page);
  });
  // A's data that B cannot read, A's user bar, and the controls that a Portfolio viewer never
  // gets ("My tasks", "Create task", the search label of a Contributor).
  // Round 2 (packet 048): the IDs that only A reads. No history state of B names them.
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbiddenForSecond = [
    ...firstUserTexts(first, onlyFirst(firstData, secondData)),
    MY_TASKS,
    CREATE_TASK,
    "Search projects and tasks",
  ];

  const seen: string[] = [];
  await test.step("B uses Back through the entries of A: no data of A", async () => {
    let steps = 0;
    while (steps < MAX_STEPS && new URL(page.url()).pathname !== "/projects") {
      expect(await historyStep(page, "back"), "a Back entry").toBe(true);
      steps += 1;
      if (isApplicationAddress(page.url())) {
        seen.push(new URL(page.url()).pathname);
        await expectSignedInAs(page, second, forbiddenForSecond, hiddenForSecond);
      }
    }
    expect(new URL(page.url()).pathname, "Back reaches the list entry of A").toBe("/projects");
    expect(seen.some((path) => path.startsWith("/tasks/")), "the task page entry").toBe(true);
    backSteps = steps;
  });

  await test.step("B uses Forward back to the newest entry: no data of A", async () => {
    for (let step = 0; step < backSteps; step += 1) {
      expect(await historyStep(page, "forward"), "a Forward entry").toBe(true);
      if (isApplicationAddress(page.url())) {
        await expectSignedInAs(page, second, forbiddenForSecond, hiddenForSecond);
      }
    }
    expect(new URL(page.url()).pathname).toBe("/");
    await expect(page.getByText(signedInText(second))).toBeVisible();
  });

  await test.step("no frame showed data of A, and every address holds IDs only", async () => {
    console.log(`Back and Forward: pages of B ${JSON.stringify(seen)}`);
    expect(reports.leaks(0, forbidden, signInFrom), "frames before B signs in").toEqual([]);
    // During and after the sign-in of B, B's own user bar is allowed, but not A's.
    expect(reports.leaks(signInFrom, forbiddenForSecond), "frames of B").toEqual([]);
    // Round 4 (F6): each restore from the back-forward cache has its own first-frame report, so
    // the frame check read the first painted frame of every restore.
    console.log(`Back and Forward: restores from the cache ${cacheRestores(reports.reports)}`);
    expect(cacheRestores(reports.reports), "restores from the back-forward cache").toBeGreaterThan(0);
    expect(restoreFrameProblems(reports.reports), "restores without a first frame").toEqual([]);
    expectIdOnlyAddresses(addresses, forbidden);
    const second = { from: secondFrom, account: secondAccount, hidden: hiddenForSecond };
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom, second);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
