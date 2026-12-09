// Packet 034 AC5 (AT-108, AC-29 rule 7, SES-01): session expiry. The e2e stack sets the idle
// limit to its minimum, 60 seconds (PM_SESSION_IDLE_SECONDS, MIN_IDLE_SECONDS). The server adds
// a tolerance of 30 seconds (IDLE_TOLERANCE). User A leaves two tabs open until the session
// expires. Each tab shows no signed-in data at its next focus, and the next action signs in
// again.
import { expect, test } from "@playwright/test";

import {
  expectIdOnlyAddresses,
  expectSignedOut,
  focusLeaks,
  focusTab,
  loginOnDex,
  project,
  recordAddresses,
  recordApiCaching,
  recordTabs,
  shownText,
  staleFrames,
  visibleData,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import { PROJECTS, USERS, column, escapeRegExp, signIn, signedInText } from "./support";

const person = USERS.contributor;
// The idle limit of the e2e stack plus the server tolerance is 90 seconds. The last activity
// write can be 30 seconds old, so the session ends 60 to 90 seconds after the last user action.
const EXPIRY_WAIT = 150_000;

test("an expired session shows no signed-in data, and the next action signs in again (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const tabs = await recordTabs(context);
  const [one, two] = [await context.newPage(), await context.newPage()];
  const addresses = [one, two].map(recordAddresses);

  const data = await test.step("A signs in in tab one and opens a task page", async () => {
    await focusTab(context, one);
    await signIn(one, person);
    await one.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(one.getByRole("link", { name: "Data warehouse" })).toBeVisible();
    const visible = await visibleData(one);
    const warehouse = project(visible, "Data warehouse");
    const task = visible.tasks.find((item) => item.projectId === warehouse.id);
    expect(task, "a task of Data warehouse").toBeDefined();
    await one.getByRole("link", { name: "Data warehouse" }).click();
    await one.getByRole("link", { name: task?.title ?? "" }).first().click();
    const heading = new RegExp(`^${escapeRegExp(task?.title ?? "")} \\(T-\\d+\\)$`);
    await expect(one.getByRole("heading", { level: 2, name: heading })).toBeVisible();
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

  const shownBefore = [await shownText(one), await shownText(two)];
  await test.step("wait without user action until the server ends the session", async () => {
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

  await test.step("tab one gets the focus: the sign-in link and no data of A", async () => {
    await focusTab(context, one);
    await expectSignedOut(one, forbidden);
  });

  await test.step("tab two gets the focus: the sign-in link and no data of A", async () => {
    await focusTab(context, two);
    await expectSignedOut(two, forbidden);
  });

  const signInFrom = tabs.reportsOf(one).mark();
  await test.step("the next action in tab one signs in again", async () => {
    await focusTab(context, one);
    await one.getByRole("link", { name: "Sign in" }).click();
    await loginOnDex(one, person);
    await expect(one.getByText(signedInText(person))).toBeVisible();
  });

  await test.step("no frame after the expiry showed signed-in data before the new sign-in", async () => {
    // Both tabs learn of the expiry at their focus (focusLeaks). The new sign-in comes later.
    const userBar = signedInText(person);
    const beforeSignIn = tabs.reportsOf(one).reports.slice(0, signInFrom);
    const leaks = [
      ...focusLeaks(beforeSignIn, forbidden, userBar, shownBefore[0]),
      ...tabs.reportsOf(two).focusLeaks(0, forbidden, userBar, shownBefore[1]),
    ];
    const stale = [beforeSignIn, tabs.reportsOf(two).reports].map((list) => staleFrames(list, userBar));
    console.log(`session expiry: frames of the tabs before the session check: ${stale}`);
    test.info().annotations.push({ type: "frames before the session check", description: `${stale}` });
    expect(leaks, "frames with signed-in content or data of A after the expiry").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
