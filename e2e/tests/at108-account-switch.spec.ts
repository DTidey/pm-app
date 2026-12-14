// Packet 034 AC4 (AT-108, AC-29, DEC-29.5): an account switch to a second Dex user in the same
// browser, with no sign-out. User A has a search term (packet 037), a My tasks filter and a board
// filter (packet 024) in two tabs. User B signs in in a third tab, and the callback ends the
// session of A. Packet 029: the live channel ends the connections of A at once (4001), so each
// tab of A shows only B with no focus: no search term, no filter and no data of A. Every frame
// passes the strict check, and the old page of A sends no read after the switch.
import { type Page, type Request, type Route, expect, test } from "@playwright/test";

import {
  type HistoryWrite,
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
  onlyFirstIds,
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
  storedSeeds,
  visibleData,
  waitForStableView,
} from "./browser-state";
import { MY_TASKS, type Named, PROJECTS, USERS, card, column, signIn, signedInText } from "./support";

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
// Packet 029: the live endpoint (web/src/live.ts).
const LIVE = /\/api\/v1\/live$/;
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
  let secondAccount = "";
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

  // Packet 029 round 3 (PM-109 A): the fresh document of tab three posted "session-changed", so
  // tabs one and two of A mounted their screens again. Their answers belong to the valid session
  // of A. The hold of the task reads and the recorder start when both views are stable.
  await waitForStableView(one);
  await waitForStableView(two);
  // Round 2 (packet 048): the history writes of tab two after the switch, and each read of the
  // known task by tab two, with the number of those writes at its request and at its answer.
  const switchMark = historyWrites.length;
  const tabTwoWrites = () => historyWrites.slice(switchMark).filter((write) => write.page === two);
  const knownTaskPath = `/api/v1/tasks/${firstData.tasks.find((task) => task.title === KNOWN_TASK)?.id}`;
  // Round 4 (packet 048): tab two holds each read of the known task after the switch. Packet 029:
  // the live channel purges the tab before any read of the old page, so no read from before the
  // purge exists. The released reads get the real answer of the server.
  const hold = await holdTaskReads(two, knownTaskPath, () => tabTwoWrites().length, continueRead);

  const secondData = await test.step("tab three: B signs in through Dex in the same browser", async () => {
    tabs.arm();
    await focusTab(context, three);
    await three.goto("/auth/login");
    await loginOnDex(three, second);
    return visibleData(three);
  });
  // Round 2 (packet 048): the IDs that only A reads. No history state of B names them.
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbidden = [
    ...firstUserTexts(first, onlyFirst(firstData, secondData)),
    SEARCH_TERM,
  ];
  // The text filter is never in an address or a history state (KX-07).
  const notInAddresses = [...forbidden, TEXT_TERM];
  await expectSignedInAs(three, second, forbidden, hiddenForSecond);

  await test.step("tab one shows B with no focus: My tasks with the default filters", async () => {
    await expectSignedInAs(one, second, forbidden, hiddenForSecond);
    await expect(one.getByRole("heading", { name: MY_TASKS })).toBeVisible();
    expect(new URL(one.url()).search, "the filter of A in the address").toBe("");
    await expect(one.getByRole("checkbox", { name: "Done" })).not.toBeChecked();
    await expect(one.getByRole("button", { name: "Clear filters" })).toHaveCount(0);
    await expect(one.getByRole("searchbox", { name: SEARCH_LABEL })).toHaveValue("");
    expect(await storedSeeds(one), "the session storage of tab one").toEqual([]);
  });

  await test.step("tab one goes Back to the search entry of A: the prompt, no results", async () => {
    await focusTab(context, one);
    await one.goBack({ waitUntil: "commit" });
    await expect(one).toHaveURL(/\/search$/);
    await expect(one.getByText(/^Enter a project name, a task title/)).toBeVisible();
    await expectSignedInAs(one, second, forbidden, hiddenForSecond);
  });

  await test.step("B uses Back and Forward in tab one through the entries of A", async () => {
    await backAndForward(one, "/", 4, () => expectSignedInAs(one, second, forbidden, hiddenForSecond));
    await expect(one).toHaveURL(/\/search$/);
    expect(await historyStep(one, "forward"), "the My tasks entry").toBe(true);
    await expect(one).toHaveURL(/\/my-tasks$/);
    await expectSignedInAs(one, second, forbidden, hiddenForSecond);
  });

  await test.step("tab two shows B with no focus: the task page, with no return state of A", async () => {
    const evidence = await expectOwnOpeningOfB(two, hold, tabTwoWrites, firstAccount, {
      bar: signedInText(second),
      heading: new RegExp(`^${KNOWN_TASK} `),
      check: () => expectSignedInAs(two, second, forbidden, hiddenForSecond),
      realProject: website.id,
      writtenProject: website.id,
      oldRead: "none",
    });
    secondAccount = evidence.account;
    expect(await storedSeeds(two), "the session storage of tab two").toEqual([]);
  });

  await test.step("B returns to the board from the task: the filter stays empty", async () => {
    await focusTab(context, two);
    await two.getByRole("link", { name: "Back to board" }).click();
    await expect(column(two, "To Do")).toBeVisible();
    // Round 4 (packet 048): the board of packet 034, Website relaunch, with no query and only the
    // account stamp of B in its new entry.
    expect(new URL(two.url()).pathname, "the board of B").toBe(`/projects/${website.id}`);
    expect(new URL(two.url()).search, "the filter of A in the address").toBe("");
    await expect.poll(() => returnState(two), "the state of the board entry of B").toEqual({
      account: secondAccount,
    });
    await expect(two.getByText("No filters.")).toBeVisible();
    await two.getByRole("button", { name: "Show filters" }).click();
    await expect(two.getByLabel("Title or ID")).toHaveValue("");
    await expect(two.getByRole("checkbox", { name: "Platform" })).not.toBeChecked();
    await expectSignedInAs(two, second, forbidden, hiddenForSecond);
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
    await expectSignedInAs(two, second, forbidden, hiddenForSecond);
    expect(await historyStep(two, "forward"), "the task page entry").toBe(true);
    expect(await historyStep(two, "forward"), "the board entry of B").toBe(true);
    await expect(column(two, "To Do")).toBeVisible();
    await expect(two.getByText("No filters.")).toBeVisible();
    await expectSignedInAs(two, second, forbidden, hiddenForSecond);
  });

  await test.step("tab three: the project list of B", async () => {
    await focusTab(context, three);
    await three.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(three.getByRole("link", { name: "Website relaunch" })).toBeVisible();
    await expectSignedInAs(three, second, forbidden, hiddenForSecond);
  });

  await test.step("tab three: Back to the board of A from the cache, then Forward, as B", async () => {
    const check = () => expectSignedInAs(three, second, forbidden, hiddenForSecond);
    const from = tabs.reportsOf(three).mark();
    await backAndForward(three, privatePath, 6, check, async () => {
      expectRestoredFromCache(tabs.reportsOf(three).reports, privatePath, cacheNotUsed, from);
      // B cannot read Private budget, so the board shows the answer for a missing project.
      await expect(three.getByRole("alert")).toHaveText("This project was not found.");
    });
  });

  await test.step("no frame of any tab after the switch showed data of A", async () => {
    // Packet 029 replaces the focus check of packet 034 (PM-23 A): every tab uses the strict check.
    const leaks = [
      ...tabs.reportsOf(one).leaks(0, forbidden),
      ...tabs.reportsOf(two).leaks(0, forbidden),
      ...tabs.reportsOf(three).leaks(0, forbidden),
    ];
    expect(leaks, "frames with data of A after the switch").toEqual([]);
    expectIdOnlyAddresses(addresses.flat(), notInAddresses);
    // Round 2 (packet 048): after the switch, every write holds only the account of B and no ID
    // that only A reads. Round 3: before the switch, every stamp is the account of A.
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: switchMark, context: { account: secondAccount, hidden: hiddenForSecond } },
    ];
    expect(historyWriteProblems(historyWrites, notInAddresses, phases), "history writes").toEqual([]);
    expect(caching, "API answers without Cache-Control: no-store").toEqual([]);
  });
});

// Packet 029 round 7 (DEC-48): this case keeps the server evidence of packet 051. Its tab one has
// no live delivery (a silent live mock), so it learns of the switch at its focus, and its old read
// of A gets 401 session_changed from the server.
// Round 4 (packet 048): the task opening of B comes from the answer to B, not from the memory of
// A. A and B read the same task in the same project, so the test changes the project of the
// answer to B: the held reads get the real answer with Data warehouse as the project. B reads Data
// warehouse, and the opening of A names Website relaunch.
test("after an account switch the task opening comes from the answer to B (AT-108)", async ({
  context,
}) => {
  // Packet 029 round 7: the live connection opens, but the mock never sends a frame or a close.
  await context.routeWebSocket(LIVE, () => undefined);
  const historyWrites = await recordHistoryWrites(context);
  // Packet 029 round 2 (finding 9): the strict frame check of both tabs around the switch.
  const tabs = await recordTabs(context);
  const [one, two] = [await context.newPage(), await context.newPage()];

  const firstData = await test.step("A signs in in tab one and opens the known task from the board", async () => {
    await focusTab(context, one);
    await signIn(one, first);
    const data = await visibleData(one);
    await one.goto(`/projects/${project(data, "Website relaunch").id}`);
    await card(column(one, "To Do"), KNOWN_TASK).getByRole("link", { name: KNOWN_TASK }).click();
    await expect(one.getByRole("heading", { level: 2, name: new RegExp(`^${KNOWN_TASK} `) })).toBeVisible();
    return data;
  });
  const website = project(firstData, "Website relaunch");
  const warehouse = project(firstData, "Data warehouse");
  const opening = await ownTaskOpening(one);
  await expect.poll(() => returnState(one), "the task opening of A").toMatchObject(opening);
  const firstAccount = String(opening.account);

  const switchMark = historyWrites.length;
  const tabOneWrites = () => historyWrites.slice(switchMark).filter((write) => write.page === one);
  const knownTaskPath = `/api/v1/tasks/${String(opening.openingTaskId)}`;
  // Packet 051 round 3: the token of A, from the /me answer of tab one before the switch. The test
  // compares it and never prints it.
  const tokenOfA = await one.evaluate(async () => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    return me.csrf_token;
  });
  const forwarded: Forwarded[] = [];
  const answer = warehouseAnswer(knownTaskPath, warehouse, forwarded, tokenOfA);
  const hold = await holdTaskReads(one, knownTaskPath, () => tabOneWrites().length, answer);

  const secondData = await test.step("tab two: B signs in through Dex in the same browser", async () => {
    await focusTab(context, two);
    tabs.arm();
    await two.goto("/auth/login");
    await loginOnDex(two, second);
    return visibleData(two);
  });
  const hiddenForSecond = onlyFirstIds(firstData, secondData);
  const forbidden = firstUserTexts(first, onlyFirst(firstData, secondData));
  expect(hiddenForSecond, "B reads Data warehouse").not.toContain(warehouse.id);

  let secondAccount = "";
  await test.step("tab one gets the focus: the opening of B names the project of the answer", async () => {
    await focusTab(context, one);
    const evidence = await expectOwnOpeningOfB(one, hold, tabOneWrites, firstAccount, {
      bar: signedInText(second),
      heading: new RegExp(`^${KNOWN_TASK} `),
      check: () => expectSignedInAs(one, second, forbidden, hiddenForSecond),
      realProject: website.id,
      writtenProject: warehouse.id,
      oldRead: "released",
    });
    secondAccount = evidence.account;
  });

  await test.step("no frame of either tab after the switch showed data of A", async () => {
    const leaks = [...tabs.reportsOf(one).leaks(0, forbidden), ...tabs.reportsOf(two).leaks(0, forbidden)];
    expect(leaks, "frames with data of A after the switch").toEqual([]);
  });

  // Packet 051 round 2 (DEC-48): the old read of A carries the token of A. The server answers its
  // forwarded copy with 401 session_changed, recorded before the held request is fulfilled or
  // found cancelled. The reads of B carry the token of B and get 200. Round 3: each held read
  // carries exactly the token of A or exactly the token of B. An empty or other header fails.
  await test.step("the old read of A gets 401 session_changed from the server", async () => {
    const summary = JSON.stringify(forwarded.map(({ ofA, ofB, status }) => ({ ofA, ofB, status })));
    expect(forwarded.every((each) => each.ofA !== each.ofB), `each read carries the token of A or B: ${summary}`).toBe(true);
    const ofA = forwarded.filter((each) => each.ofA);
    expect(ofA.length, `reads with the token of A: ${summary}`).toBeGreaterThan(0);
    for (const each of ofA) {
      expect(each.status, "the status of the old read").toBe(401);
      expect(JSON.parse(each.body), "the body of the old read").toEqual(SESSION_CHANGED_BODY);
    }
    for (const each of forwarded.filter((read) => read.ofB)) {
      expect(each.status, "the status of a read of B").toBe(200);
    }
  });

  await test.step("every history write holds only the account of its phase", async () => {
    const phases = [
      { from: 0, context: { account: firstAccount } },
      { from: switchMark, context: { account: secondAccount, hidden: hiddenForSecond } },
    ];
    expect(historyWriteProblems(historyWrites, forbidden, phases), "history writes").toEqual([]);
  });
});

// Round 2 (packet 048): one history write in the evidence of the write order. It names the keys
// and the account, never a value.
function describeWrite(write: HistoryWrite, second: string, first: string): string {
  const path = new URL(write.url).pathname.replace(/[0-9a-f-]{36}/g, "<id>");
  if (write.state === null || typeof write.state !== "object") {
    return `${write.method} ${path} ${String(write.state)}`;
  }
  const record = write.state as Record<string, unknown>;
  const owner = record.account === second ? "B" : record.account === first ? "A" : "other";
  return `${write.method} ${path} ${Object.keys(record).sort().join("+")} (account ${owner})`;
}

function sameState(state: unknown, expected: Record<string, unknown>): boolean {
  if (state === null || typeof state !== "object") {
    return false;
  }
  const record = state as Record<string, unknown>;
  const keys = Object.keys(expected);
  return Object.keys(record).length === keys.length && keys.every((key) => record[key] === expected[key]);
}

// Round 3 (packet 048): the header of the real read that answers a held read. The hold lets it
// pass, and the evidence does not count it.
const BYPASS = "x-pm-e2e-bypass";

// Round 4 (packet 048): the held reads of the known task in one tab. `requested` and `answered`
// count the writes of the tab after the switch at the request and at the end of each read.
interface HeldRead {
  requested: number;
  outcome: string;
  release: () => void;
}
type Answer = (page: Page, route: Route) => Promise<string>;
interface TaskReadHold {
  held: HeldRead[];
  loads: { requested: number; answered: number; status: number }[];
  releaseAfterPurge: () => void;
  releaseBeforePurge: () => void;
  stop: () => Promise<void>;
}

async function holdTaskReads(page: Page, path: string, writes: () => number, answer: Answer): Promise<TaskReadHold> {
  const held: HeldRead[] = [];
  const loads: TaskReadHold["loads"] = [];
  const requests = new Map<Request, number>();
  let passAfterPurge = false;
  const isTaskRead = (request: Request) =>
    request.method() === "GET" && new URL(request.url()).pathname === path && request.headers()[BYPASS] === undefined;
  page.on("request", (request) => {
    if (isTaskRead(request)) {
      requests.set(request, writes());
    }
  });
  // The status of each read is part of the evidence. A failed read has the status 0.
  const finished = (request: Request, answered: number, status: number) => {
    const requested = requests.get(request);
    if (requested !== undefined) {
      loads.push({ requested, answered, status });
    }
  };
  page.on("requestfinished", (request) => {
    const answered = writes();
    void request.response().then(
      (response) => finished(request, answered, response?.status() ?? 0),
      () => finished(request, answered, 0),
    );
  });
  page.on("requestfailed", (request) => finished(request, writes(), 0));
  const hold = async (route: Route) => {
    if (!isTaskRead(route.request())) {
      await route.fallback();
      return;
    }
    let release = () => {};
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    const read: HeldRead = { requested: writes(), outcome: "held", release };
    held.push(read);
    if (passAfterPurge && read.requested >= 1) {
      release();
    }
    await gate;
    read.outcome = await answer(page, route);
  };
  const isPath = (url: URL) => url.pathname === path;
  await page.route(isPath, hold);
  return {
    held,
    loads,
    releaseBeforePurge: () => held.filter((read) => read.requested === 0).forEach((read) => read.release()),
    releaseAfterPurge: () => {
      passAfterPurge = true;
      held.filter((read) => read.requested >= 1).forEach((read) => read.release());
    },
    stop: async () => {
      held.forEach((read) => read.release());
      await page.unroute(isPath, hold);
    },
  };
}

// The real answer of the server.
async function continueRead(_page: Page, route: Route): Promise<string> {
  try {
    await route.continue();
    return "continued";
  } catch (error) {
    return `not continued: ${String(error).split("\n")[0]}`;
  }
}

interface OpeningChecks {
  bar: string;
  heading: RegExp;
  check: () => Promise<void>;
  // The project of the task as B reads it, and the project that the opening of B must name.
  realProject: string;
  writtenProject: string;
  // Packet 029 round 7: "none" when the live channel purges the tab before any read of the old
  // page. "released" when the tab has no live delivery, so its focus sends the old read of A.
  oldRead: "none" | "released";
}

// Round 4 (packet 048): the task page of B after the switch, with the held reads. The state stays
// null while they wait. The reads after the purge go first, and the opening of B follows them.
// Packet 029: the old page of A sends no read after the switch (expectNoOldRead).
async function expectOwnOpeningOfB(
  page: Page,
  hold: TaskReadHold,
  writesOf: () => HistoryWrite[],
  firstAccount: string,
  checks: OpeningChecks,
): Promise<{ account: string }> {
  await expect(page.getByText(checks.bar)).toBeVisible();
  const afterPurge = () => hold.held.filter((read) => read.requested >= 1).length;
  await expect.poll(afterPurge, "a held task read after the purge").toBeGreaterThan(0);
  await checks.check();
  expect(await returnState(page), "the state while the reads wait").toBeNull();
  const whileHeld = writesOf().map((write) => write.state);
  expect(whileHeld, "the writes while the reads wait").toEqual(whileHeld.map(() => null));
  const releasedAt = writesOf().length;
  hold.releaseAfterPurge();
  await expect(page.getByRole("heading", { level: 2, name: checks.heading })).toBeVisible();
  const opened = (write: HistoryWrite) => JSON.stringify(write.state ?? null).includes("openingTaskId");
  await expect.poll(() => writesOf().some(opened), "a task opening write").toBe(true);
  const writes = writesOf();
  if (checks.oldRead === "released") {
    await expectOldReadChangesNothing(page, hold, writesOf);
  } else {
    expectNoOldRead(hold);
  }
  const loads = [...hold.loads];
  await hold.stop();
  const own = await ownTaskOpening(page);
  const account = String(own.account);
  expect(own.account, "the account of B").not.toBe(firstAccount);
  expect(own.openingProjectId, "the project of the task, as B reads it").toBe(checks.realProject);
  const expected = { ...own, openingProjectId: checks.writtenProject };
  const evidence = [
    `writes ${writes.map((write) => describeWrite(write, account, firstAccount)).join(" | ")}`,
    `released after write ${releasedAt}`,
    `held reads ${JSON.stringify(hold.held.map(({ requested, outcome }) => ({ requested, outcome })))}`,
    `task reads ${JSON.stringify(loads)}`,
  ].join("; ");
  console.log(`account switch: the task page of B after the switch: ${evidence}`);
  test.info().annotations.push({ type: "write order", description: evidence });
  expectWriteOrder(writes, loads, expected, releasedAt);
  await expect.poll(() => returnState(page), "only the task opening of B").toEqual(expected);
  return { account };
}

// Packet 029 (closes the known gap of packet 048, PM-23 A): the live channel purges the tab of A
// before the tab gets the focus, so the old page of A sends no read of the known task. Every read
// of the tab starts after the purge.
function expectNoOldRead(hold: TaskReadHold) {
  const old = hold.held.filter((read) => read.requested === 0).map((read) => read.outcome);
  expect(old, "a read of the old page of A from before the purge").toEqual([]);
  const ended = hold.loads.filter((load) => load.requested === 0);
  expect(ended, "an ended read from before the purge").toEqual([]);
}

// Round 4 (F3): release the old read from before the purge. Wait until it ends, and until the page
// painted three times. The writes, the state and the view stay as they were.
async function expectOldReadChangesNothing(page: Page, hold: TaskReadHold, writesOf: () => HistoryWrite[]) {
  // The page of B first ends its own reads, for example the people of the assignee picker. Then
  // the view stays the same over two reads.
  await expect(page.getByText("Add assignee", { exact: true }).first()).toBeVisible();
  let last = "";
  const stable = async () => {
    const now = await shownText(page);
    const same = now === last;
    last = now;
    return same;
  };
  await expect.poll(stable, { message: "a stable view of B", intervals: [250] }).toBe(true);
  const before = { writes: writesOf().length, state: await returnState(page), view: await shownText(page) };
  const old = hold.held.filter((read) => read.requested === 0).length;
  expect(old, "the old task read from before the purge").toBeGreaterThan(0);
  hold.releaseBeforePurge();
  const ended = () => hold.loads.filter((load) => load.requested === 0).length;
  await expect.poll(ended, "the end of the old task read").toBeGreaterThanOrEqual(old);
  // Packet 051 round 2: a request that the page aborted ends early. The answer function of each
  // old read must also finish, so its server answer is known before the checks below.
  const answered = () => hold.held.filter((read) => read.requested === 0 && read.outcome !== "held").length;
  await expect.poll(answered, "the answer of the old task read").toBeGreaterThanOrEqual(old);
  await page.evaluate(
    () =>
      new Promise<void>((done) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => done())))),
  );
  expect(writesOf().length, "writes after the old read").toBe(before.writes);
  expect(await returnState(page), "the state after the old read").toEqual(before.state);
  expect(await shownText(page), "the view after the old read").toBe(before.view);
}

// The purge first, every write before the opening null, the opening after the release, and a
// 200 read after the purge that ends between the release and the opening.
function expectWriteOrder(
  writes: HistoryWrite[],
  loads: TaskReadHold["loads"],
  expected: Record<string, unknown>,
  releasedAt: number,
) {
  expect(writes.length, "writes after the switch").toBeGreaterThan(0);
  expect(writes[0].state, "the first write after the switch: the purge").toBeNull();
  const at = writes.findIndex((write) => sameState(write.state, expected));
  expect(at, "the write of the task opening of B").toBeGreaterThan(0);
  expect(at, "the opening of B comes after the release").toBeGreaterThanOrEqual(releasedAt);
  expect(writes.slice(0, at).map((write) => write.state), "the writes before it").toEqual(
    Array.from({ length: at }, () => null),
  );
  const byLoadOfB = loads.some(
    (load) => load.status === 200 && load.requested >= 1 && load.answered >= releasedAt && load.answered <= at,
  );
  expect(byLoadOfB, "a 200 task read after the purge ends before the opening").toBe(true);
}

// Packet 051 round 2: the fixed body of a read whose token is not the token of the session.
const SESSION_CHANGED_BODY = {
  type: "session_changed",
  title: "The session changed. Read /api/v1/me again.",
  status: 401,
};

// Packet 051 round 2: the server answer to the forwarded copy of one held read. Round 3: `ofA` and
// `ofB` tell whether the held read carried exactly the token of A, or exactly the token of the
// current /me of the page (B). The token values stay out of the record.
interface Forwarded {
  ofA: boolean;
  ofB: boolean;
  status: number;
  body: string;
}

// Round 3 (packet 048): the real answer of the server for B, read in the page with the session
// cookie of B. A 200 body gets Data warehouse as its project. Any other status passes through
// unchanged. A read that the page cancelled cannot get an answer.
// Packet 051 (DEC-48): the real read carries the token of the held read. A read of A from before
// the switch therefore gets the real 401 session_changed. Round 2: each server answer is recorded
// before the fulfil, so a cancelled held request still leaves its evidence.
function warehouseAnswer(path: string, warehouse: Named, forwarded: Forwarded[], tokenOfA: string): Answer {
  return async (page, route) => {
    const sent = route.request().headers()["x-pm-csrf-token"];
    const token = sent ?? "";
    const real = await page.evaluate(
      async ({ url, header, token }) => {
        const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
        const headers = { [header]: "1", "X-PM-CSRF-Token": token };
        const response = await fetch(url, { cache: "no-store", headers });
        return { status: response.status, body: await response.text(), current: me.csrf_token };
      },
      { url: path, header: BYPASS, token },
    );
    const ofA = sent !== undefined && sent !== "" && sent === tokenOfA;
    const ofB = sent !== undefined && sent !== "" && sent === real.current;
    forwarded.push({ ofA, ofB, status: real.status, body: real.body });
    let body = real.body;
    if (real.status === 200) {
      const task = JSON.parse(body) as { project: Record<string, unknown> | null };
      body = JSON.stringify({ ...task, project: { ...task.project, id: warehouse.id, name: warehouse.name } });
    }
    const headers = { "content-type": "application/json", "cache-control": "no-store" };
    try {
      await route.fulfill({ status: real.status, headers, body });
      return `fulfilled ${real.status}`;
    } catch (error) {
      return `not fulfilled: ${String(error).split("\n")[0]}`;
    }
  };
}
