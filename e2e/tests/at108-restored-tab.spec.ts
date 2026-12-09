// Packet 034 AC3 (AT-108, AC-29, DEC-29.5): a tab of user A keeps a board of A in the
// back-forward cache. A signs out in another tab, and user B signs in there. The tab of A then
// goes Back. The browser restores the board document from the cache, and the page shows none of
// A's data, even in the first frame. This project keeps the back-forward cache on.
import { expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectSignedInAs,
  firstUserTexts,
  loginOnDex,
  onlyFirst,
  project,
  recordAddresses,
  recordApiCaching,
  recordTabs,
  visibleData,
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
  const tabs = await recordTabs(context);
  const one = await context.newPage();
  const two = await context.newPage();
  const addresses = recordAddresses(two);

  // Chromium only: the DevTools protocol names each reason why Back did not use the cache.
  const cacheNotUsed: string[] = [];
  const devtools = await context.newCDPSession(two);
  await devtools.send("Page.enable");
  devtools.on("Page.backForwardCacheNotUsed", (event) => {
    cacheNotUsed.push(...event.notRestoredExplanations.map((item) => item.reason));
  });

  await test.step("A signs in in tab one", async () => {
    await signIn(one, first);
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

  const secondData = await test.step("tab one: A signs out, then B signs in", async () => {
    await signOut(one);
    await one.goto("/");
    await one.getByRole("link", { name: "Sign in" }).click();
    await loginOnDex(one, second);
    return visibleData(one);
  });
  const forbidden = [
    ...firstUserTexts(first, onlyFirst(firstData, secondData)),
    MY_TASKS,
    CREATE_TASK,
    "Search projects and tasks",
  ];

  const reports = tabs.reportsOf(two);
  await test.step("tab two goes Back: the board document comes from the cache and shows B", async () => {
    tabs.arm();
    await two.goBack({ waitUntil: "commit" });
    expect(new URL(two.url()).pathname).toBe(boardPath);
    await expectSignedInAs(two, second, forbidden);
    // B cannot read Data warehouse, so the board shows the answer for a missing project.
    await expect(two.getByRole("alert")).toHaveText("This project was not found.");
  });

  await test.step("prove the restore from the cache, then check every frame", async () => {
    const restored = reports.reports.some(
      (report) => report.event === "pageshow" && report.persisted && report.path === boardPath,
    );
    console.log(`restored tab: from the cache ${restored}, reasons ${JSON.stringify(cacheNotUsed)}`);
    expect(cacheNotUsed, "reasons why Back did not use the back-forward cache").toEqual([]);
    expect(restored, "pageshow with persisted true for the board").toBe(true);
    expect(reports.leaks(0, forbidden), "frames with data of A after the restore").toEqual([]);
    expectIdOnlyAddresses(addresses, forbidden);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
