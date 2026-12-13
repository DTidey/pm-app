// Packet 029 round 2 (PM-108 A, AT-108, AC-29 rule 7): a tab that the server evicted with 4003
// (connection_limit) has no live socket. User A opens the board of Data warehouse in eleven tabs
// of one session, so the oldest live connection closes with 4003 and its tab waits. A signs out
// in another tab. The session-end signal over BroadcastChannel reaches the evicted tab, which
// clears with no focus. Every frame of that tab passes the strict check.
import { type Page, expect, test } from "@playwright/test";

import {
  currentAccount,
  expectIdOnlyAddresses,
  expectSignedOut,
  historyWriteProblems,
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
import { USERS, column, signIn, signOut } from "./support";

const person = USERS.owner;
// The P limit of ARCHITECTURE.md 6.8: 10 connections for each session. The eleventh evicts one.
const TABS = 11;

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

  const pages: Page[] = [first];
  await test.step(`A opens the board in ${TABS} tabs: one tab loses its live connection`, async () => {
    await first.goto(boardPath);
    await expect(first.getByText("Live", { exact: true })).toBeVisible();
    for (let n = 1; n < TABS; n++) {
      const page = await context.newPage();
      addresses.push(recordAddresses(page));
      await page.goto(boardPath);
      await expect(column(page, "To Do")).toBeVisible();
      pages.push(page);
    }
    // The registry closes the oldest connection of the session with 4003. Its tab shows
    // Reconnecting and does not reconnect on a timer (web/src/live.ts).
    await expect
      .poll(async () => {
        const states = await Promise.all(pages.map((page) => page.getByText(/^Reconnecting/).count()));
        return states.filter((count) => count > 0).length;
      }, { message: "one evicted tab" })
      .toBe(1);
  });
  const states = await Promise.all(pages.map((page) => page.getByText(/^Reconnecting/).count()));
  const evicted = pages[states.findIndex((count) => count > 0)];
  const other = pages.find((page) => page !== evicted) as Page;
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
