// Packet 034 AC1 (AT-108, AC-29, DEC-29.5): user A has two tabs, with a board and a task page.
// A signs out in one tab. Both tabs clear the history state, the stored data and every view of
// A. The other tab learns of the sign-out at its next focus. The live part, a push to the other
// tab at once, is packet 029. Round 3: seeded entries in both tabs and the board return state of
// tab two prove the purge. User B then signs in, and the shared storage is empty before B's first
// signed-in view.
import { expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectSignedInAs,
  expectSignedOut,
  firstUserTexts,
  focusTab,
  historyWriteProblems,
  sessionEndPhases,
  currentAccount,
  onlyFirst,
  onlyFirstIds,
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
import {
  CREATE_TASK,
  MY_TASKS,
  USERS,
  column,
  escapeRegExp,
  signIn,
  signOut,
  signedInText,
} from "./support";

const person = USERS.owner;
const second = USERS.viewer;
const ALL_SEEDS = ["localStorage", "sessionStorage", "Cache Storage"];

test("sign-out in one tab clears the signed-in state in both tabs (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = [one, two].map(recordAddresses);

  // Round 4 (F5): tab one also signs out from a task page with a board return state.
  let taskPath = "";
  // Round 3 (packet 048): the accounts and the write indexes of the session phases.
  let firstAccount = "";
  let endFrom = 0;
  const data = await test.step("A signs in in tab one and opens a task page from the board", async () => {
    await focusTab(context, one);
    await signIn(one, person);
    firstAccount = await currentAccount(one);
    await one.getByRole("link", { name: "Projects", exact: true }).click();
    await expect(one.getByRole("link", { name: "Private budget" })).toBeVisible();
    const visible = await visibleData(one);
    const warehouse = project(visible, "Data warehouse");
    const task = visible.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    taskPath = `/tasks/${task?.id}`;
    await one.getByRole("link", { name: "Data warehouse" }).click();
    await expect(column(one, "To Do")).toBeVisible();
    await one.getByRole("link", { name: task?.title ?? "" }).first().click();
    await expect(one).toHaveURL(new RegExp(`${taskPath}$`));
    expect((await returnState(one))?.projectId, "the board return state of tab one").toBe(
      warehouse.id,
    );
    return visible;
  });

  await test.step("tab two: the board of Data warehouse, then a task page", async () => {
    await focusTab(context, two);
    await two.goto("/projects");
    const visible = data;
    const warehouse = project(visible, "Data warehouse");
    const task = visible.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    await two.getByRole("link", { name: "Data warehouse" }).click();
    await expect(column(two, "To Do")).toBeVisible();
    await two.getByRole("link", { name: task?.title ?? "" }).first().click();
    const heading = new RegExp(`^${escapeRegExp(task?.title ?? "")} \\(T-\\d+\\)$`);
    await expect(two.getByRole("heading", { level: 2, name: heading })).toBeVisible();
    expect((await returnState(two))?.projectId, "the board return state of tab two").toBe(
      warehouse.id,
    );
  });
  const forbidden = forbiddenTexts(person, [
    ...data.projects.map((item) => item.name),
    ...data.titles,
  ]);

  await test.step("seed entries that the purge must remove, in both tabs", async () => {
    for (const page of [one, two]) {
      await seedBrowserStorage(page);
      expect(await storedSeeds(page)).toEqual(ALL_SEEDS);
    }
  });

  const reportsOne = tabs.reportsOf(one);
  const reportsTwo = tabs.reportsOf(two);
  const shownBefore = await shownText(two);
  await test.step("A signs out in tab one: tab one shows the signed-out page", async () => {
    await focusTab(context, one);
    tabs.arm();
    const writesBefore = historyWrites.length;
    endFrom = writesBefore;
    await signOut(one);
    await expect(one.getByText("You are signed out of the service.")).toBeVisible();
    expect(await returnState(one), "the history state of tab one").toBeNull();
    // The purge replaced the state of the task page entry at its own address first, so the
    // board return state of that entry is gone (round 4, F5).
    const purge = historyWrites.slice(writesBefore).find((write) => write.method === "replaceState");
    expect(purge, "the purge of the task page entry").toBeDefined();
    expect(new URL(purge?.url ?? "https://x.invalid/").pathname).toBe(taskPath);
    expect(purge?.state, "the state of the task page entry after the purge").toBeNull();
    expect(await storedSeeds(one), "seeded entries of tab one after the sign-out").toEqual([]);
  });

  await test.step("tab two gets the focus: the sign-in link, no return state, no seeds", async () => {
    // Tab two still holds its own session storage until it learns of the sign-out.
    expect(await storedSeeds(two), "the session storage of tab two before its focus").toEqual([
      "sessionStorage",
    ]);
    await focusTab(context, two);
    await expectSignedOut(two, forbidden);
    expect(await returnState(two), "the board return state of tab two").toBeNull();
    expect(await storedSeeds(two), "seeded entries of tab two after the sign-out").toEqual([]);
  });

  await test.step("Back in tab two: no data of A", async () => {
    await two.goBack({ waitUntil: "commit" });
    await expectSignedOut(two, forbidden);
  });

  const signInFrom = reportsOne.mark();
  const secondFrom = historyWrites.length;
  await test.step("B signs in in tab one: the shared storage is empty before B's first view", async () => {
    await focusTab(context, one);
    await one.goto("/");
    expect(await storedSeeds(one), "seeded entries before B signs in").toEqual([]);
    await signIn(one, second);
    expect(await storedSeeds(one), "seeded entries at B's first view").toEqual([]);
  });
  const secondData = await visibleData(one);
  const secondAccount = await currentAccount(one);
  // Round 2 (packet 048): the IDs that only A reads. No history state of B names them.
  const hiddenForSecond = onlyFirstIds(data, secondData);
  const forbiddenForSecond = [
    ...firstUserTexts(person, onlyFirst(data, secondData)),
    MY_TASKS,
    CREATE_TASK,
    "Search projects and tasks",
  ];
  await expectSignedInAs(one, second, forbiddenForSecond, hiddenForSecond);

  await test.step("no frame of either tab after the sign-out showed data of A", async () => {
    // Tab one clears before it renders. Tab two learns of the sign-out at its focus (focusLeaks,
    // the known gap until packet 029, David, PM-23 A).
    const userBar = signedInText(person);
    const leaks = [
      ...reportsOne.leaks(0, forbidden, signInFrom),
      ...reportsOne.leaks(signInFrom, forbiddenForSecond),
      ...reportsTwo.focusLeaks(0, forbidden, userBar, shownBefore),
    ];
    const stale = staleFrames(reportsTwo.reports, userBar);
    console.log(`two tabs: frames of tab two before it heard of the sign-out: ${stale}`);
    test.info().annotations.push({ type: "frames before the session check", description: `${stale}` });
    expect(leaks, "frames with signed-in content or data of A after the sign-out").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const second = { from: secondFrom, account: secondAccount, hidden: hiddenForSecond };
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom, second);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
