// Packet 029 round 2 (PM-108 A, AT-108, AC-29 rule 7): a tab that the server evicted with 4003
// (connection_limit) has no live socket. User A opens the board of Data warehouse in one tab. A
// second tab of the same session then opens ten more live sockets, so the oldest connection of
// the session, the board tab, closes with 4003 and waits. (Eleven board tabs stall the navigation
// of the last tab in Chromium, so plain sockets fill the limit.) A signs out in the second tab.
// The session-end signal over BroadcastChannel reaches the evicted tab, which clears with no
// focus. Every frame of that tab passes the strict check.
// Round 3 (PM-109 A, finding 4): the second case has no sign-out. B signs in through Dex in a
// fresh tab, and the callback ends the session of A. The evicted tab of A has no socket for the
// 4001. Round 7 (DEC-48): the fresh-document signal is gone. The network comes back (`online`),
// the live client of the evicted tab reconnects, and the server refuses the `hello` of A with
// 1008, before any valid frame. The client reads /me, and the answer of B runs the
// account-change purge. The tab gets no focus and no user action.
import { type Page, expect, test } from "@playwright/test";

import {
  currentAccount,
  expectIdOnlyAddresses,
  expectSignedInAs,
  expectSignedOut,
  firstUserTexts,
  historyWriteProblems,
  loginOnDex,
  onlyFirst,
  onlyFirstIds,
  project,
  recordAddresses,
  recordApiCaching,
  recordHistoryWrites,
  recordTabs,
  sessionEndPhases,
  visibleData,
  waitForStableView,
} from "./browser-state";
import { forbiddenTexts } from "./leaks";
import { USERS, signIn, signOut } from "./support";

const person = USERS.owner;
// The P limit of ARCHITECTURE.md 6.8: 10 connections for each session. With the board tab and
// the app socket of the second tab, ten more sockets pass the limit.
const EXTRA_SOCKETS = 10;

// Ten plain sockets of the session of the page: the registry closes the oldest connection of the
// session with 4003.
async function fillSessionLimit(page: Page): Promise<void> {
  await page.evaluate((count) => {
    const url = `wss://${location.host}/api/v1/live`;
    const held = Array.from({ length: count }, () => new WebSocket(url, "pm.live.v1"));
    (window as unknown as { pmE2eSockets?: WebSocket[] }).pmE2eSockets = held;
  }, EXTRA_SOCKETS);
}

test("a tab evicted with 4003 clears with no focus when another tab signs out (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const first = await context.newPage();
  const addresses = [recordAddresses(first)];

  const data = await test.step("A signs in and reads the data of the session", async () => {
    await signIn(first, person);
    return visibleData(first);
  });
  const firstAccount = await currentAccount(first);
  const boardPath = `/projects/${project(data, "Data warehouse").id}`;
  const forbidden = forbiddenTexts(person, [...data.projects.map((item) => item.name), ...data.titles]);

  const other = await context.newPage();
  addresses.push(recordAddresses(other));
  await test.step("A opens the board, then ten more sockets in a second tab: the board tab loses its socket", async () => {
    await first.goto(boardPath);
    await expect(first.getByText("Live", { exact: true })).toBeVisible();
    await other.goto("/projects");
    await expect(other.getByRole("link", { name: "Data warehouse" })).toBeVisible();
    // The session now has two live connections. Ten more sockets of the same session make the
    // registry close the oldest one, the board tab, with 4003 (P limit of ARCHITECTURE.md 6.8).
    await fillSessionLimit(other);
    // The evicted tab shows Reconnecting and does not reconnect on a timer (web/src/live.ts).
    await expect(first.getByText(/^Reconnecting/)).toBeVisible();
  });
  const evicted = first;
  await waitForStableView(evicted);

  const endFrom = historyWrites.length;
  await test.step("A signs out in another tab", async () => {
    tabs.arm();
    await signOut(other);
  });

  await test.step("the evicted tab clears with no focus: the session signal reached it", async () => {
    await expectSignedOut(evicted, forbidden);
  });

  await test.step("no frame of the evicted tab after the sign-out showed data of A", async () => {
    expect(tabs.reportsOf(evicted).leaks(0, forbidden), "frames of the evicted tab").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const phases = sessionEndPhases(historyWrites, firstAccount, endFrom);
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

test("a fresh-tab sign-in of B clears the evicted tab of A with no focus (AT-108)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const first = await context.newPage();
  const addresses = [recordAddresses(first)];
  const data = await test.step("A signs in and opens the board", async () => {
    await signIn(first, person);
    return visibleData(first);
  });
  const firstAccount = await currentAccount(first);
  const boardPath = `/projects/${project(data, "Data warehouse").id}`;

  await test.step("a second tab of A fills the session limit, then closes: the board tab waits", async () => {
    await first.goto(boardPath);
    await expect(first.getByText("Live", { exact: true })).toBeVisible();
    const other = await context.newPage();
    addresses.push(recordAddresses(other));
    await other.goto("/projects");
    await expect(other.getByRole("link", { name: "Data warehouse" })).toBeVisible();
    await fillSessionLimit(other);
    await expect(first.getByText(/^Reconnecting/)).toBeVisible();
    await other.close();
  });
  await waitForStableView(first);

  const switchFrom = historyWrites.length;
  const fresh = await context.newPage();
  addresses.push(recordAddresses(fresh));
  const secondData = await test.step("B signs in through Dex in a fresh tab", async () => {
    tabs.arm();
    await fresh.goto("/auth/login");
    await loginOnDex(fresh, USERS.contributor);
    return visibleData(fresh);
  });
  const secondAccount = await currentAccount(fresh);
  const hiddenForSecond = onlyFirstIds(data, secondData);
  const forbidden = firstUserTexts(person, onlyFirst(data, secondData));

  await test.step("the evicted tab of A reconnects and shows only B, with no focus", async () => {
    await first.evaluate(() => window.dispatchEvent(new Event("online")));
    await expectSignedInAs(first, USERS.contributor, forbidden, hiddenForSecond);
  });

  await test.step("no frame of the evicted tab after the switch showed data of A", async () => {
    expect(tabs.reportsOf(first).leaks(0, forbidden), "frames of the evicted tab").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), forbidden);
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: switchFrom, context: { account: secondAccount, hidden: hiddenForSecond } },
    ];
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
