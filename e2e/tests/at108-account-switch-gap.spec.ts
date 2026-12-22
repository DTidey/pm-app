// Packet 080 (AT-108, AC-29, DEC-29.5, DEC-50.7): the account-switch parts that the run record of
// Increment 2 lists as Gap.
// - AT-108.5 and AT-108.6: the account switch with a silent live channel, where tab one learns of
//   the switch at its focus. The case of at108-account-switch.spec.ts checks its history writes,
//   but no address and no Cache-Control header. This case records both.
// - AT-108.22 and AT-108.23: A has two tabs in the background, B signs in in a third tab. A has a
//   real Cache Storage entry (a cached page of A that holds a name of A) and a board filter
//   ("page list"). No frame of a background tab shows the filter or the cached page of A, and the
//   purge deletes the entry before a background tab shows B.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import {
  SEED,
  currentAccount,
  expectIdOnlyAddresses,
  expectSignedInAs,
  firstUserTexts,
  focusTab,
  historyWriteProblems,
  loginOnDex,
  onlyFirst,
  onlyFirstIds,
  project,
  recordAddresses,
  recordApiCaching,
  recordHistoryWrites,
  recordTabs,
  seedBrowserStorage,
  storedSeeds,
  visibleData,
  waitForStableView,
} from "./browser-state";
import { recordFirstFrames } from "./first-frame";
import { type Leak, type Report, isShown } from "./leaks";
import { USERS, card, column, signIn, signedInText } from "./support";

const first = USERS.owner;
const second = USERS.contributor;
// T-1 "Agree the page list" of Website relaunch, team Platform (the demo fixture). B can read
// this task, so the bare term is not a forbidden text. The filter summary and a field that holds
// exactly the term are (AT-108.23).
const TEXT_TERM = "page list";
const KNOWN_TASK = "Agree the page list";
const FILTER_SUMMARY = `title or ID contains "${TEXT_TERM}"`;
// A project that only A can read (README "Synthetic users").
const PRIVATE = "Private budget";
const LIVE = /\/api\/v1\/live$/;
const ALL_SEEDS = ["localStorage", "sessionStorage", "Cache Storage"];

// AT-108.23: a frame whose text holds a line that is exactly the filter term. The recorder of
// leaks.ts adds each visible field value as its own line, so this finds the filter field of A.
function fieldLeaks(reports: Report[]): Leak[] {
  return reports
    .filter(isShown)
    .filter((report) => report.text.split("\n").some((line) => line.trim() === TEXT_TERM))
    .map((report) => ({ event: report.event, path: report.path, found: [`field value "${TEXT_TERM}"`] }));
}

// AT-108.22: the time of the first change of each document whose text shows the user bar of B,
// on the clock of first-frame.ts (performance.timeOrigin + performance.now()).
async function recordFirstViewOf(context: BrowserContext, bar: string): Promise<Map<Page, number>> {
  const shown = new Map<Page, number>();
  await context.exposeBinding("pmE2eGapShows", (source, time: number) => {
    if (!shown.has(source.page)) {
      shown.set(source.page, time);
    }
  });
  await context.addInitScript((text: string) => {
    const target = window as unknown as { pmE2eGapShows?: (time: number) => Promise<void> };
    let sent = false;
    new MutationObserver(() => {
      if (!sent && (document.body?.innerText ?? "").includes(text)) {
        sent = true;
        void target.pmE2eGapShows?.(performance.timeOrigin + performance.now());
      }
    }).observe(document, { childList: true, subtree: true, characterData: true });
  }, bar);
  return shown;
}

// AT-108.6: the number of `/api/v1/` answers, so that an empty list of Cache-Control problems
// comes from answers that were read, not from no answer at all.
function countApiAnswers(context: BrowserContext): { count: number } {
  const seen = { count: 0 };
  context.on("response", (response) => {
    if (new URL(response.url()).pathname.startsWith("/api/v1/")) {
      seen.count += 1;
    }
  });
  return seen;
}

test("an account switch with a silent live channel keeps every address ID-only and every answer no-store (AT-108.5, AT-108.6)", async ({
  context,
}) => {
  // As the second case of at108-account-switch.spec.ts: the live connection opens, but the mock
  // never sends a frame or a close. Tab one learns of the switch at its focus.
  await context.routeWebSocket(LIVE, () => undefined);
  const caching = recordApiCaching(context);
  const answers = countApiAnswers(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  const [one, two] = [await context.newPage(), await context.newPage()];
  const addresses = [one, two].map(recordAddresses);

  const firstData = await test.step("A signs in in tab one and opens the known task from the board", async () => {
    await focusTab(context, one);
    await signIn(one, first);
    const data = await visibleData(one);
    await one.goto(`/projects/${project(data, "Website relaunch").id}`);
    await card(column(one, "To Do"), KNOWN_TASK).getByRole("link", { name: KNOWN_TASK }).click();
    await expect(one.getByRole("heading", { level: 2, name: new RegExp(`^${KNOWN_TASK} `) })).toBeVisible();
    return data;
  });
  const firstAccount = await currentAccount(one);
  await waitForStableView(one);

  const switchMark = historyWrites.length;
  const secondData = await test.step("tab two: B signs in through Dex in the same browser", async () => {
    await focusTab(context, two);
    tabs.arm();
    await two.goto("/auth/login");
    await loginOnDex(two, second);
    return visibleData(two);
  });
  const secondAccount = await currentAccount(two);
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbidden = firstUserTexts(first, onlyFirst(firstData, secondData));
  // AT-108.5: an address holds no name, title or field value at all, also none that B can read.
  const notInAddresses = [
    ...forbidden,
    ...firstData.projects.map((item) => item.name),
    ...firstData.titles,
    TEXT_TERM,
  ];

  await test.step("tab one gets the focus and shows B on the task page", async () => {
    await focusTab(context, one);
    await expect(one.getByRole("heading", { level: 2, name: new RegExp(`^${KNOWN_TASK} `) })).toBeVisible();
    await expectSignedInAs(one, second, forbidden, hiddenForSecond);
  });

  await test.step("AT-108.5, AT-108.6: every address, every history write and every API answer", async () => {
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...tabs.reportsOf(two).leaks(0, forbidden)];
    expect(leaks, "frames with data of A after the switch").toEqual([]);
    // Both tabs: the board and task addresses of A, the Dex round trip and the addresses of B.
    expect(addresses[0].length, "the addresses of tab one").toBeGreaterThan(2);
    // Control: the address of the task page that A opened is in the list that the check reads.
    expect(addresses[0].some((address) => new URL(address).pathname.startsWith("/tasks/")), "a task address").toBe(true);
    expect(notInAddresses, "the forbidden list holds the title of the opened task").toContain(KNOWN_TASK);
    expectIdOnlyAddresses(addresses.flat(), notInAddresses);
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: switchMark, context: { account: secondAccount, hidden: hiddenForSecond } },
    ];
    // Control: history writes of both accounts are in the list that the check reads.
    expect(switchMark, "history writes of A").toBeGreaterThan(0);
    expect(historyWrites.length, "history writes of B").toBeGreaterThan(switchMark);
    expect(historyWriteProblems(historyWrites, notInAddresses, phases), "history writes").toEqual([]);
    expect(answers.count, "API answers read").toBeGreaterThan(0);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

test("account switch: no frame of a background tab shows the filter or the cached page of A (AT-108.22, AT-108.23)", async ({
  context,
}) => {
  const caching = recordApiCaching(context);
  const answers = countApiAnswers(context);
  const historyWrites = await recordHistoryWrites(context);
  const tabs = await recordTabs(context);
  // The frames of A are recorded too, so that the frame checks below have a positive control: the
  // same checks find the data and the filter of A in the frames before the switch.
  tabs.arm();
  const frames = await recordFirstFrames(context);
  const viewOfB = await recordFirstViewOf(context, signedInText(second));
  const [one, two, three] = [await context.newPage(), await context.newPage(), await context.newPage()];
  const addresses = [one, two, three].map(recordAddresses);

  // Tab one shows the project list of A, with Private budget, a name that only A reads.
  const firstData = await test.step("A signs in in tab one and opens the project list", async () => {
    await focusTab(context, one);
    await signIn(one, first);
    const data = await visibleData(one);
    await one.goto("/projects");
    await expect(one.getByRole("link", { name: PRIVATE })).toBeVisible();
    return data;
  });
  const firstAccount = await currentAccount(one);
  const website = project(firstData, "Website relaunch");
  const privateBoard = project(firstData, PRIVATE);

  await test.step("tab two: the board of A with a text filter and a team filter", async () => {
    await focusTab(context, two);
    await two.goto(`/projects/${website.id}`);
    await expect(column(two, "To Do")).toBeVisible();
    await two.getByRole("button", { name: "Show filters" }).click();
    await two.getByLabel("Title or ID").fill(TEXT_TERM);
    await two.getByRole("button", { name: "Apply" }).click();
    await expect(two.getByText(FILTER_SUMMARY)).toBeVisible();
    await two.getByRole("checkbox", { name: "Platform" }).check();
    await expect(two).toHaveURL(/\?team=[0-9a-f-]{36}$/);
    await expect(card(column(two, "To Do"), KNOWN_TASK)).toBeVisible();
    await expect(two.getByLabel("Title or ID")).toHaveValue(TEXT_TERM);
  });

  await test.step("AT-108.22: a cached page of A in the Cache Storage, and every storage area seeded", async () => {
    for (const page of [one, two]) {
      await seedBrowserStorage(page);
      expect(await storedSeeds(page)).toEqual(ALL_SEEDS);
    }
    // The cached page of the private board holds its name, which only A reads.
    await one.evaluate(
      async ({ seed, path, body }) => {
        const cache = await caches.open(seed);
        await cache.put(path, new Response(body, { headers: { "content-type": "text/plain" } }));
      },
      { seed: SEED, path: `/projects/${privateBoard.id}`, body: `<h2>${PRIVATE}</h2>` },
    );
    const cached = await two.evaluate(
      async ({ seed, path }) => (await (await caches.open(seed)).match(path))?.text(),
      { seed: SEED, path: `/projects/${privateBoard.id}` },
    );
    expect(cached, "tab two finds the cached page of A").toBe(`<h2>${PRIVATE}</h2>`);
  });

  await waitForStableView(one);
  await waitForStableView(two);
  const switchMark = historyWrites.length;
  const [markOne, markTwo] = [tabs.reportsOf(one).mark(), tabs.reportsOf(two).mark()];
  const secondData = await test.step("tab three: B signs in through Dex in the same browser", async () => {
    await focusTab(context, three);
    await three.goto("/auth/login");
    await loginOnDex(three, second);
    return visibleData(three);
  });
  const secondAccount = await currentAccount(three);
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbidden = [...firstUserTexts(first, onlyFirst(firstData, secondData)), FILTER_SUMMARY];
  expect(forbidden, "the name in the cached page is data of A only").toContain(PRIVATE);

  await test.step("tab one shows B with no focus, with no stored data", async () => {
    await expectSignedInAs(one, second, forbidden, hiddenForSecond);
    expect(await storedSeeds(one), "the seeded entries in tab one").toEqual([]);
  });

  await test.step("tab two shows B with no focus: the board with no filter of A", async () => {
    await expectSignedInAs(two, second, forbidden, hiddenForSecond);
    await expect(two.getByText("No filters.")).toBeVisible();
    await expect.poll(() => new URL(two.url()).search, "the filter of A in the address").toBe("");
    expect(await storedSeeds(two), "the seeded entries in tab two").toEqual([]);
  });

  await test.step("AT-108.22: the purge deleted the cached page before each background tab showed B", async () => {
    const shownAt = [viewOfB.get(one), viewOfB.get(two)];
    expect(shownAt.every((time) => time !== undefined), "the first view of B in tabs one and two").toBe(true);
    const removed = () => frames.deletes.filter((item) => item.name === SEED && item.deleted === true && item.done !== undefined);
    await expect.poll(() => removed().length, "the delete of the seeded cache").toBeGreaterThan(0);
    const done = Math.min(...removed().map((item) => item.done as number));
    for (const [index, time] of shownAt.entries()) {
      expect(done, `tab ${index + 1}: the cache delete ended before the first view of B`).toBeLessThanOrEqual(time as number);
    }
  });

  await test.step("AT-108.23: the filter field of B is empty", async () => {
    await two.getByRole("button", { name: "Show filters" }).click();
    await expect(two.getByLabel("Title or ID")).toHaveValue("");
    await expect(two.getByRole("checkbox", { name: "Platform" })).not.toBeChecked();
  });

  await test.step("control: the same checks find the data and the filter of A before the switch", async () => {
    const found = (page: Page, mark: number) =>
      tabs.reportsOf(page).leaks(0, forbidden, mark).flatMap((leak) => leak.found);
    expect(found(one, markOne), "tab one showed the private project of A").toContain(PRIVATE);
    expect(found(two, markTwo), "tab two showed the filter summary of A").toContain(FILTER_SUMMARY);
    const before = fieldLeaks(tabs.reportsOf(two).reports.slice(0, markTwo));
    expect(before.length, "tab two showed the filter field of A").toBeGreaterThan(0);
  });

  await test.step("no frame of a background tab showed the filter, the cached page or other data of A", async () => {
    const leaks = [...tabs.reportsOf(one).leaks(markOne, forbidden), ...tabs.reportsOf(two).leaks(markTwo, forbidden)];
    expect(leaks, "AT-108.22, AT-108.23: frames with data of A after the switch").toEqual([]);
    const fields = [
      ...fieldLeaks(tabs.reportsOf(one).reports.slice(markOne)),
      ...fieldLeaks(tabs.reportsOf(two).reports.slice(markTwo)),
    ];
    expect(fields, "AT-108.23: frames with the filter field of A").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), [...forbidden, TEXT_TERM]);
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: switchMark, context: { account: secondAccount, hidden: hiddenForSecond } },
    ];
    expect(historyWrites.length, "history writes of B").toBeGreaterThan(switchMark);
    expect(historyWriteProblems(historyWrites, [...forbidden, TEXT_TERM], phases), "history writes").toEqual([]);
    expect(answers.count, "API answers read").toBeGreaterThan(0);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});
