// Packet 034 AC1 (AT-108, AC-29, DEC-29.5): user A has two tabs, with a board and a task page.
// A signs out in one tab. Both tabs clear the history state, the stored data and every view of
// A. The other tab learns of the sign-out at its next focus. The live part, a push to the other
// tab at once, is packet 029.
import { expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectSignedOut,
  focusTab,
  project,
  recordAddresses,
  recordApiCaching,
  recordTabs,
  shownText,
  staleFrames,
  visibleData,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import { USERS, column, escapeRegExp, signIn, signOut, signedInText } from "./support";

const person = USERS.owner;

test("sign-out in one tab clears the signed-in state in both tabs (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const tabs = await recordTabs(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = [one, two].map(recordAddresses);

  let forbidden: string[] = [];
  await test.step("A signs in in tab one and opens the list", async () => {
    await focusTab(context, one);
    await signIn(one, person);
    await one.getByRole("link", { name: "Projects", exact: true }).click();
    await expect(one.getByRole("link", { name: "Private budget" })).toBeVisible();
  });

  await test.step("tab two: the board of Data warehouse, then a task page", async () => {
    await focusTab(context, two);
    await two.goto("/projects");
    const data = await visibleData(two);
    forbidden = forbiddenTexts(person, [...data.projects.map((item) => item.name), ...data.titles]);
    const warehouse = project(data, "Data warehouse");
    const task = data.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    await two.getByRole("link", { name: "Data warehouse" }).click();
    await expect(column(two, "To Do")).toBeVisible();
    await two.getByRole("link", { name: task?.title ?? "" }).first().click();
    const heading = new RegExp(`^${escapeRegExp(task?.title ?? "")} \\(T-\\d+\\)$`);
    await expect(two.getByRole("heading", { level: 2, name: heading })).toBeVisible();
  });

  const reportsOne = tabs.reportsOf(one);
  const reportsTwo = tabs.reportsOf(two);
  const shownBefore = await shownText(two);
  await test.step("A signs out in tab one: tab one shows the signed-out page", async () => {
    await focusTab(context, one);
    tabs.arm();
    await signOut(one);
    await expect(one.getByText("You are signed out of the service.")).toBeVisible();
    const state = await one.evaluate(() => ({
      history: window.history.state,
      storage: [localStorage.length, sessionStorage.length],
    }));
    expect(state).toEqual({ history: null, storage: [0, 0] });
  });

  await test.step("tab two gets the focus: it shows the sign-in link and no data of A", async () => {
    await focusTab(context, two);
    await expectSignedOut(two, forbidden);
  });

  await test.step("Back in tab two: no data of A", async () => {
    await two.goBack({ waitUntil: "commit" });
    await expectSignedOut(two, forbidden);
  });

  await test.step("no frame of either tab after the sign-out showed data of A", async () => {
    // Tab one clears before it renders. Tab two learns of the sign-out at its focus (focusLeaks).
    const userBar = signedInText(person);
    const leaks = [
      ...reportsOne.leaks(0, forbidden),
      ...reportsTwo.focusLeaks(0, forbidden, userBar, shownBefore),
    ];
    const stale = staleFrames(reportsTwo.reports, userBar);
    console.log(`two tabs: frames of tab two before it heard of the sign-out: ${stale}`);
    test.info().annotations.push({ type: "frames before the session check", description: `${stale}` });
    expect(leaks, "frames with signed-in content or data of A after the sign-out").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
