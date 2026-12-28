// Packet 032 AC11 (AT-64.1 to AT-64.7, AT-64.9, RT-04, NT-03): live notifications and the polling
// fallback, with two browser sessions. User A (owner) assigns user B (contributor) to tasks
// through the API. The whole live path runs: the outbox, the hub, Nginx, the WebSocket and the
// notification feed of the web client.
//
// The blocked case closes every WebSocket of B in the test. It drives the page timers with the
// Playwright clock, so a 60-second interval passes at once. The production code has no test-only
// interval: the clock runs the same 60-second `setInterval` of the client.
import { type BrowserContext, type Page, type Request, expect, test } from "@playwright/test";

import { USERS, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
const PROJECT = `Live notifications ${RUN}`;
const MARKER = "x-pm-interaction";
const COUNT_PATH = "/api/v1/me/notifications/unread-count";
const LIST_PATH = "/api/v1/me/notifications";
// Round 3: the 60 seconds of RT-04 and DEC-45.7, independent of the client constant.
const MINUTE = 60_000;

// One API write in the page of A, with the CSRF token of the session and no user-action marker.
async function write(page: Page, method: string, path: string, body: unknown): Promise<Record<string, unknown>> {
  const answer = await page.evaluate(
    async ({ method: verb, path: target, body: payload }) => {
      const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
      const headers = { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token };
      const response = await fetch(target, { method: verb, headers, body: JSON.stringify(payload) });
      return { status: response.status, body: (await response.json()) as Record<string, unknown> };
    },
    { method, path, body },
  );
  expect(answer.status, `${method} ${path}`).toBeLessThan(300);
  return answer.body;
}

// A signs in, creates a project and one task for each title, and returns the task IDs. The
// project name holds no task title: the AT-108 cases let a Portfolio viewer read project names,
// but they treat a task title in a page of the viewer as a leak.
async function tasksOfA(a: Page, label: string, titles: string[]): Promise<string[]> {
  await signIn(a, USERS.owner);
  const project = await write(a, "POST", "/api/v1/projects", {
    name: `${PROJECT} ${label}`,
    priority: "medium",
    visibility: "organisation",
  });
  const teams = await openJson<{ items: { id: string; name: string }[] }>(a, "/api/v1/teams?limit=200");
  const platform = teams.items.find((team) => team.name === "Platform");
  expect(platform, "the team Platform").toBeDefined();
  const ids: string[] = [];
  for (const title of titles) {
    const created = await write(a, "POST", "/api/v1/tasks", { title, team_id: platform?.id, project_id: project.id });
    ids.push(String(created.id));
  }
  return ids;
}

async function assign(a: Page, taskId: string, userId: string): Promise<void> {
  await write(a, "POST", `/api/v1/tasks/${taskId}/assignees`, { user_id: userId });
}

// The unread count in the user bar: "Inbox" is 0, "Inbox (3 unread)" is 3.
async function unread(page: Page): Promise<number> {
  const label = (await page.getByRole("link", { name: /^Inbox( \(\d+ unread\))?$/ }).textContent()) ?? "";
  const found = /\((\d+) unread\)/.exec(label);
  return found === null ? 0 : Number(found[1]);
}

function inboxLink(page: Page, count: number) {
  return page.getByRole("link", { name: count === 0 ? "Inbox" : `Inbox (${count} unread)`, exact: true });
}

// The live socket of B passes through unchanged, unless `blocked()` is true: then the test closes
// it at once, as a network that blocks WebSocket. The state counts the confirmed user
// subscriptions and the `notifications.changed` frames.
// `confirmed` runs when the server confirms a user subscription, before the page gets the frame.
// Packet 143: `open` counts the confirmed subscriptions of the sockets that are still open. A page
// that navigates closes its socket, and its old confirmation still counts in `confirmed`.
async function watchLive(context: BrowserContext, blocked: () => boolean, confirmed: () => void = () => undefined) {
  const state = { confirmed: 0, frames: 0, open: 0 };
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    if (blocked()) {
      void route.close({ code: 1011, reason: "blocked by the test" });
      return;
    }
    let userSub = "";
    let subscribed = false;
    const server = route.connectToServer();
    const ended = () => {
      if (subscribed) {
        subscribed = false;
        state.open -= 1;
      }
    };
    // A close handler turns off the default forwarding, so each handler forwards the close. The
    // close to the server goes through a client socket, which can send only 1000 and 3000 to 4999.
    route.onClose((code, reason) => {
      ended();
      const sendable = code === 1000 || (code !== undefined && code >= 3000 && code <= 4999);
      void server.close(sendable ? { code, reason } : {}).catch(() => undefined);
    });
    server.onClose((code, reason) => {
      ended();
      void route.close({ code, reason }).catch(() => undefined);
    });
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("user:")) {
        userSub = String(sent.sub);
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      if (frame.sub === userSub && frame.type === "subscribed") {
        state.confirmed += 1;
        if (!subscribed) {
          subscribed = true;
          state.open += 1;
        }
        confirmed();
      }
      if (frame.sub === userSub && frame.type === "notifications.changed") {
        state.frames += 1;
      }
      route.send(message);
    });
  });
  return state;
}

// The count and list reads of the notification feed in one page.
function recordFeed(page: Page) {
  const reads: { kind: "count" | "list"; marker: string | undefined }[] = [];
  page.on("request", (request: Request) => {
    const path = new URL(request.url()).pathname;
    if (path === COUNT_PATH || path === LIST_PATH) {
      reads.push({ kind: path === COUNT_PATH ? "count" : "list", marker: request.headers()[MARKER] });
    }
  });
  return reads;
}

// Round 3: let the tasks of the page run without a move of its paused clock. React renders and
// starts its requests in MessageChannel tasks, which the Playwright clock does not fake.
async function settlePage(page: Page): Promise<void> {
  await page.evaluate(async () => {
    for (let turn = 0; turn < 10; turn += 1) {
      await new Promise((resolve) => {
        const channel = new MessageChannel();
        channel.port1.onmessage = () => resolve(undefined);
        channel.port2.postMessage(0);
      });
    }
  });
}

// The count reads of the feed so far, from the `fetch` wrapper of the blocked case.
async function pollCount(page: Page): Promise<number> {
  await settlePage(page);
  return page.evaluate(() => (window as unknown as { pmPolls: number[] }).pmPolls.length);
}

// Move the paused clock in steps of `step` ms until a poll runs. False after `limit` steps.
async function stepUntilPoll(page: Page, step: number, limit: number): Promise<boolean> {
  const start = await pollCount(page);
  for (let count = 0; count < limit; count += 1) {
    await page.clock.runFor(step);
    if ((await pollCount(page)) > start) {
      return true;
    }
  }
  return false;
}

async function markPage(page: Page): Promise<void> {
  await page.evaluate(() => {
    (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
  });
}

async function stillMarked(page: Page): Promise<boolean | undefined> {
  return page.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive);
}

test("an assignment reaches the open inbox and the count of B live (AT-64.1, AT-64.2)", async ({ browser }) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const a = await contextA.newPage();
  const live = await watchLive(contextB, () => false);
  const inboxTab = await contextB.newPage();
  const otherTab = await contextB.newPage();
  const title = `Live assignment ${RUN}`;
  const [taskId] = await tasksOfA(a, "live", [title]);

  const contributorId = await test.step("B opens the inbox in one tab and My tasks in another", async () => {
    await signIn(inboxTab, USERS.contributor);
    await inboxTab.goto("/inbox");
    await expect(inboxTab.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await otherTab.goto("/");
    await expect(otherTab.getByRole("link", { name: /^Inbox/ })).toBeVisible();
    // Packet 143: the subscriptions of the two open pages. The socket of the sign-in page closed.
    await expect.poll(() => live.open, { message: "the user subscriptions of the two tabs of B" }).toBe(2);
    await markPage(inboxTab);
    await markPage(otherTab);
    return (await openJson<{ id: string }>(inboxTab, "/api/v1/me")).id;
  });
  // Packet 143: the label reads "Inbox" until the first count loads, so the count before the
  // assignment comes from the server, and both tabs must show it first.
  const before = (await openJson<{ unread: number }>(otherTab, COUNT_PATH)).unread;
  await expect(inboxLink(inboxTab, before)).toBeVisible();
  await expect(inboxLink(otherTab, before)).toBeVisible();

  await test.step("A assigns B: the inbox row and both counts update with no reload", async () => {
    await assign(a, taskId, contributorId);
    await expect(inboxTab.getByRole("link", { name: title })).toBeVisible();
    await expect(inboxLink(inboxTab, before + 1)).toBeVisible();
    await expect(inboxLink(otherTab, before + 1)).toBeVisible();
    expect(live.frames, "notifications.changed frames").toBeGreaterThanOrEqual(2);
  });

  await test.step("a Mark read in one tab lowers the count in the other tab", async () => {
    await inboxTab.getByRole("button", { name: new RegExp(`^Mark read: T-\\d+ ${title}$`) }).click();
    await expect(inboxLink(otherTab, before)).toBeVisible();
    await expect(inboxLink(inboxTab, before)).toBeVisible();
  });

  await test.step("the pages of B never reloaded", async () => {
    expect(await stillMarked(inboxTab), "the marker of the inbox tab").toBe(true);
    expect(await stillMarked(otherTab), "the marker of the other tab").toBe(true);
  });

  await contextA.close();
  await contextB.close();
});

test("with a blocked socket, B polls every 60 seconds and gets live delivery back (AT-64.3 to AT-64.7)", async ({
  browser,
}) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const a = await contextA.newPage();
  let blocked = true;
  // Round 2: the index of the feed reads at the moment the server confirms the subscription.
  const confirmedAt = { reads: -1 };
  const live = await watchLive(contextB, () => blocked, () => {
    confirmedAt.reads = reads.length;
  });
  await contextB.clock.install();
  const b = await contextB.newPage();
  const reads = recordFeed(b);
  const polled = `Polled assignment ${RUN}`;
  const missed = `Missed assignment ${RUN}`;
  const later = `Live again ${RUN}`;
  const [polledId, missedId, laterId] = await tasksOfA(a, "blocked", [polled, missed, later]);

  const contributorId = await test.step("B opens the inbox. The socket is blocked", async () => {
    await signIn(b, USERS.contributor);
    await b.goto("/inbox");
    await expect(b.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await expect(b.getByText(/ shown$|^No notifications\.$/)).toBeVisible();
    expect(live.confirmed, "no confirmed subscription while blocked").toBe(0);
    return (await openJson<{ id: string }>(b, "/api/v1/me")).id;
  });

  await test.step("AT-64.3: in 120 seconds the client polls twice, without the marker", async () => {
    // The interval started when the page loaded, less than 60 seconds ago. Two ticks fall in
    // the next 120 seconds of the paused clock.
    await b.clock.pauseAt(new Date(Date.now() + 1_000));
    // Round 3: the page time of each count read, from a wrapper of `fetch` in this page only.
    await b.evaluate(() => {
      const original = window.fetch.bind(window);
      const polls: number[] = [];
      (window as unknown as { pmPolls: number[] }).pmPolls = polls;
      window.fetch = (input, init) => {
        if (String(input).endsWith("/unread-count")) {
          polls.push(Date.now());
        }
        return original(input, init);
      };
    });
    reads.length = 0;
    await b.clock.runFor(2 * MINUTE);
    await expect.poll(() => reads.filter((read) => read.kind === "count").length).toBe(2);
    await expect.poll(() => reads.filter((read) => read.kind === "list").length).toBe(2);
    expect(reads.filter((read) => read.marker !== undefined), "reads with the marker").toEqual([]);
  });

  await test.step("AT-64.4: a new notification shows within one polling interval", async () => {
    const before = await unread(b);
    await assign(a, polledId, contributorId);
    // The server holds the new notification, but the paused clock runs no poll, and the socket
    // is blocked: the page does not show it yet. This read is not a feed read of the client.
    const server = await openJson<{ unread: number }>(b, COUNT_PATH);
    expect(server.unread, "the unread count on the server").toBe(before + 1);
    await expect(b.getByRole("link", { name: polled })).toHaveCount(0);
    await expect(inboxLink(b, before)).toBeVisible();
    // The next poll comes within one interval, and it shows the row.
    expect(await stepUntilPoll(b, 1_000, 61), "a poll within 60 seconds").toBe(true);
    await expect(b.getByRole("link", { name: polled })).toBeVisible();
    await expect(inboxLink(b, before + 1)).toBeVisible();
    expect(live.confirmed, "no confirmed subscription while blocked").toBe(0);
  });

  await test.step("AT-64.3 (round 3): no poll at 59,999 ms after the last poll, one at 60,000 ms", async () => {
    // The last poll ran in the last 1-second step. The next one is due 59 to 60 seconds later:
    // find it to the millisecond, then check the interval after it.
    const start = await pollCount(b);
    await b.clock.runFor(MINUTE - 1_000);
    expect(await pollCount(b), "polls 59 seconds after the last one").toBe(start);
    expect(await stepUntilPoll(b, 1, 1_000), "the next poll to the millisecond").toBe(true);
    const found = await pollCount(b);
    await b.clock.runFor(MINUTE - 1);
    expect(await pollCount(b), "polls at 59,999 ms").toBe(found);
    await b.clock.runFor(1);
    expect(await pollCount(b), "polls at 60,000 ms").toBe(found + 1);
    expect(reads.filter((read) => read.marker !== undefined), "reads with the marker").toEqual([]);
  });

  await test.step("AT-64.6, AT-64.9: the socket returns, and the list and the count reload", async () => {
    await assign(a, missedId, contributorId);
    blocked = false;
    await b.clock.resume();
    const start = reads.length;
    // The reconnect waits up to 30 seconds of backoff. The clock moves it on in 5-second steps.
    await expect
      .poll(
        async () => {
          if (live.confirmed === 0) {
            await b.clock.fastForward(5_000);
          }
          return live.confirmed;
        },
        { message: "the user subscription of B after the socket returns", timeout: 60_000 },
      )
      .toBe(1);
    await expect(b.getByRole("link", { name: missed })).toBeVisible();
    // Round 2: exactly one reload after `subscribed`: one count read and one list read. No poll
    // runs while the connection is open.
    const sinceConfirmed = () => reads.slice(confirmedAt.reads);
    await expect.poll(() => sinceConfirmed().filter((read) => read.kind === "count").length).toBe(1);
    expect(sinceConfirmed().filter((read) => read.kind === "list"), "list reads after subscribed").toHaveLength(1);
    expect(reads.slice(start).filter((read) => read.marker !== undefined), "reads with the marker").toEqual([]);
  });

  await test.step("AT-64.5, AT-64.7: live delivery resumes, and no notification shows twice", async () => {
    const before = await unread(b);
    await assign(a, laterId, contributorId);
    await expect(b.getByRole("link", { name: later })).toBeVisible({ timeout: 5_000 });
    await expect(inboxLink(b, before + 1)).toBeVisible();
    expect(live.frames, "notifications.changed frames").toBeGreaterThanOrEqual(1);
    for (const title of [polled, missed, later]) {
      await expect(b.getByRole("link", { name: title }), title).toHaveCount(1);
    }
    // Round 2: since `subscribed`, one reload for it and one for the frame. No poll ran.
    const since = reads.slice(confirmedAt.reads);
    expect(since.filter((read) => read.kind === "count"), "count reads since subscribed").toHaveLength(2);
    expect(since.filter((read) => read.kind === "list"), "list reads since subscribed").toHaveLength(2);
  });

  await contextA.close();
  await contextB.close();
});
