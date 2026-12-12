// Packet 034 AC4 (AT-108, AC-29, DEC-29.5): an account switch to a second Dex user in the same
// browser, with no sign-out. User A has a search term (packet 037), a My tasks filter and a board
// filter (packet 024) in two tabs. User B signs in in a third tab, and the callback ends the
// session of A. Each tab of A shows only B at its next focus: no search term, no filter and no
// data of A.
import { expect, test } from "@playwright/test";

import {
  backAndForward,
  expectIdOnlyAddresses,
  expectRestoredFromCache,
  expectSignedInAs,
  firstUserTexts,
  focusTab,
  historyStep,
  historyWriteProblems,
  loginOnDex,
  onlyFirst,
  ownTaskOpening,
  project,
  recordAddresses,
  recordApiCaching,
  recordCacheNotUsed,
  recordHistoryWrites,
  recordTabs,
  returnState,
  seedBrowserStorage,
  shownText,
  staleFrames,
  storedSeeds,
  visibleData,
} from "./browser-state";
import { MY_TASKS, PROJECTS, USERS, card, column, signIn, signedInText } from "./support";

const first = USERS.owner;
const second = USERS.contributor;
// A project that only A can read (README "Synthetic users").
const SEARCH_TERM = "Private budget";
// Round 3: a board filter of A that keeps one known task visible: T-1 "Agree the page list" of
// Website relaunch, team Platform (the demo fixture). B can read this task too, so the term is
// not a forbidden text. The checks read the filter summary and the field instead.
const TEXT_TERM = "page list";
const KNOWN_TASK = "Agree the page list";
const SEARCH_LABEL = "Search projects and tasks";
// Any document outside the application. Leaving a page by a normal navigation puts its document
// in the back-forward cache.
const OTHER_DOCUMENT = "/dex/.well-known/openid-configuration";

test("an account switch in the same browser shows none of the data of A (AT-108)", async ({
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

  const firstData = await test.step("A signs in in tab one and searches", async () => {
    await focusTab(context, one);
    await signIn(one, first);
    await one.getByRole("searchbox", { name: SEARCH_LABEL }).fill(SEARCH_TERM);
    await one.getByRole("button", { name: "Search", exact: true }).click();
    await expect(one).toHaveURL(/\/search$/);
    await expect(one.getByRole("link", { name: SEARCH_TERM })).toBeVisible();
    return visibleData(one);
  });

  await test.step("tab one: My tasks with a filter of A", async () => {
    await one.getByRole("link", { name: MY_TASKS, exact: true }).click();
    await expect(one.getByRole("heading", { name: MY_TASKS })).toBeVisible();
    await one.getByRole("checkbox", { name: "Done" }).check();
    await expect(one).toHaveURL(/\/my-tasks\?state=/);
    await expect(one.getByRole("button", { name: "Clear filters" })).toBeVisible();
  });

  const website = project(firstData, "Website relaunch");
  await test.step("tab two: a board with a text filter and a team filter of A", async () => {
    await focusTab(context, two);
    await two.goto("/projects");
    await two.getByRole("link", { name: "Website relaunch" }).click();
    await expect(column(two, "To Do")).toBeVisible();
    await two.getByRole("button", { name: "Show filters" }).click();
    await two.getByLabel("Title or ID").fill(TEXT_TERM);
    await two.getByRole("button", { name: "Apply" }).click();
    await expect(two.getByText(`title or ID contains "${TEXT_TERM}"`)).toBeVisible();
    await two.getByRole("checkbox", { name: "Platform" }).check();
    await expect(two).toHaveURL(/\?team=[0-9a-f-]{36}$/);
    await expect(card(column(two, "To Do"), KNOWN_TASK)).toBeVisible();
  });

  // Packet 048: the account of A, from the task opening of A on the task page of tab two.
  let firstAccount = "";
  await test.step("tab two: the return from the known task restores the filter for A", async () => {
    await card(column(two, "To Do"), KNOWN_TASK).getByRole("link", { name: KNOWN_TASK }).click();
    await expect(two).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    await two.getByRole("link", { name: "Back to board" }).click();
    await expect(two.getByText(`title or ID contains "${TEXT_TERM}"`)).toBeVisible();
    await expect(card(column(two, "To Do"), KNOWN_TASK)).toBeVisible();
    // Open the task again: tab two waits on the task page, with the board return state of A.
    await card(column(two, "To Do"), KNOWN_TASK).getByRole("link", { name: KNOWN_TASK }).click();
    await expect(two.getByRole("heading", { level: 2, name: new RegExp(`^${KNOWN_TASK} `) })).toBeVisible();
    expect((await returnState(two))?.projectId, "the board return state of A").toBe(website.id);
    const opening = await ownTaskOpening(two);
    await expect.poll(() => returnState(two), "the task opening of A").toMatchObject(opening);
    firstAccount = String(opening.account);
  });

  await test.step("seed the session storage of tabs one and two", async () => {
    for (const page of [one, two]) {
      await seedBrowserStorage(page, false);
      expect(await storedSeeds(page)).toEqual(["sessionStorage"]);
    }
  });

  // Round 2: tab three keeps the board of Private budget of A in the back-forward cache.
  let privatePath = "";
  await test.step("tab three: the board of Private budget as a full page load, then another document", async () => {
    await focusTab(context, three);
    privatePath = `/projects/${project(firstData, SEARCH_TERM).id}`;
    await three.goto(privatePath);
    await expect(three.getByRole("heading", { level: 2, name: /^Private budget \(/ })).toBeVisible();
    await three.goto(OTHER_DOCUMENT);
  });

  const shownBefore = [await shownText(one), await shownText(two)];
  const secondData = await test.step("tab three: B signs in through Dex in the same browser", async () => {
    tabs.arm();
    await focusTab(context, three);
    await three.goto("/auth/login");
    await loginOnDex(three, second);
    return visibleData(three);
  });
  const forbidden = [
    ...firstUserTexts(first, onlyFirst(firstData, secondData)),
    SEARCH_TERM,
  ];
  // The text filter is never in an address or a history state (KX-07).
  const notInAddresses = [...forbidden, TEXT_TERM];
  await expectSignedInAs(three, second, forbidden);

  await test.step("tab one gets the focus: B on My tasks with the default filters", async () => {
    await focusTab(context, one);
    await expectSignedInAs(one, second, forbidden);
    await expect(one.getByRole("heading", { name: MY_TASKS })).toBeVisible();
    expect(new URL(one.url()).search, "the filter of A in the address").toBe("");
    await expect(one.getByRole("checkbox", { name: "Done" })).not.toBeChecked();
    await expect(one.getByRole("button", { name: "Clear filters" })).toHaveCount(0);
    await expect(one.getByRole("searchbox", { name: SEARCH_LABEL })).toHaveValue("");
    expect(await storedSeeds(one), "the session storage of tab one").toEqual([]);
  });

  await test.step("tab one goes Back to the search entry of A: the prompt, no results", async () => {
    await one.goBack({ waitUntil: "commit" });
    await expect(one).toHaveURL(/\/search$/);
    await expect(one.getByText(/^Enter a project name, a task title/)).toBeVisible();
    await expectSignedInAs(one, second, forbidden);
  });

  await test.step("B uses Back and Forward in tab one through the entries of A", async () => {
    await backAndForward(one, "/", 4, () => expectSignedInAs(one, second, forbidden));
    await expect(one).toHaveURL(/\/search$/);
    expect(await historyStep(one, "forward"), "the My tasks entry").toBe(true);
    await expect(one).toHaveURL(/\/my-tasks$/);
    await expectSignedInAs(one, second, forbidden);
  });

  await test.step("tab two gets the focus: B on the task page, with no return state of A", async () => {
    await focusTab(context, two);
    await expectSignedInAs(two, second, forbidden);
    await expect(two.getByRole("heading", { level: 2, name: new RegExp(`^${KNOWN_TASK} `) })).toBeVisible();
    // Packet 048: the purge removed the state of A. The task page of B then writes the task
    // opening of B, stamped with the account of B. Any key of A, or the account of A, fails.
    const own = await ownTaskOpening(two);
    expect(own.account, "the account of B").not.toBe(firstAccount);
    expect(own.openingProjectId, "the project of the task, as B reads it").toBe(website.id);
    await expect.poll(() => returnState(two), "only the task opening of B").toEqual(own);
    expect(await storedSeeds(two), "the session storage of tab two").toEqual([]);
  });

  await test.step("B returns to the board from the task: the filter stays empty", async () => {
    await two.getByRole("link", { name: "Back to board" }).click();
    await expect(column(two, "To Do")).toBeVisible();
    expect(new URL(two.url()).search, "the filter of A in the address").toBe("");
    await expect(two.getByText("No filters.")).toBeVisible();
    await two.getByRole("button", { name: "Show filters" }).click();
    await expect(two.getByLabel("Title or ID")).toHaveValue("");
    await expect(two.getByRole("checkbox", { name: "Platform" })).not.toBeChecked();
    await expectSignedInAs(two, second, forbidden);
  });

  await test.step("B goes Back to the filtered board entry of A: the filter stays empty", async () => {
    // Round 4 (PM-33 A, F2): the history of tab two holds the board entry that A filtered, with
    // the team filter in its address. Back reaches it through the task page.
    expect(await historyStep(two, "back"), "the task page entry").toBe(true);
    await expect(two).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    expect(await historyStep(two, "back"), "the filtered board entry of A").toBe(true);
    await expect(two).toHaveURL(new RegExp(`/projects/${website.id}$`));
    await expect(two.getByText("No filters.")).toBeVisible();
    await two.getByRole("button", { name: "Show filters" }).click();
    await expect(two.getByLabel("Title or ID")).toHaveValue("");
    await expect(two.getByRole("checkbox", { name: "Platform" })).not.toBeChecked();
    expect(await returnState(two), "the state of the entry of A").toBeNull();
    await expectSignedInAs(two, second, forbidden);
    expect(await historyStep(two, "forward"), "the task page entry").toBe(true);
    expect(await historyStep(two, "forward"), "the board entry of B").toBe(true);
    await expect(column(two, "To Do")).toBeVisible();
    await expect(two.getByText("No filters.")).toBeVisible();
    await expectSignedInAs(two, second, forbidden);
  });

  await test.step("tab three: the project list of B", async () => {
    await focusTab(context, three);
    await three.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(three.getByRole("link", { name: "Website relaunch" })).toBeVisible();
    await expectSignedInAs(three, second, forbidden);
  });

  await test.step("tab three: Back to the board of A from the cache, then Forward, as B", async () => {
    const check = () => expectSignedInAs(three, second, forbidden);
    const from = tabs.reportsOf(three).mark();
    await backAndForward(three, privatePath, 6, check, async () => {
      expectRestoredFromCache(tabs.reportsOf(three).reports, privatePath, cacheNotUsed, from);
      // B cannot read Private budget, so the board shows the answer for a missing project.
      await expect(three.getByRole("alert")).toHaveText("This project was not found.");
    });
  });

  await test.step("no frame of any tab after the switch showed data of A", async () => {
    // Tab three shows only B after the switch. Tabs one and two learn of the switch at their
    // focus (focusLeaks, the known gap until packet 029, David, PM-23 A).
    const userBar = signedInText(first);
    const leaks = [
      ...tabs.reportsOf(one).focusLeaks(0, forbidden, userBar, shownBefore[0]),
      ...tabs.reportsOf(two).focusLeaks(0, forbidden, userBar, shownBefore[1]),
      ...tabs.reportsOf(three).leaks(0, forbidden),
    ];
    const stale = [one, two].map((page) => staleFrames(tabs.reportsOf(page).reports, userBar));
    console.log(`account switch: frames of tabs one and two before the switch check: ${stale}`);
    test.info().annotations.push({ type: "frames before the session check", description: `${stale}` });
    expect(leaks, "frames with data of A after the switch").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), notInAddresses);
    expect(historyWriteProblems(historyWrites, notInAddresses), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
