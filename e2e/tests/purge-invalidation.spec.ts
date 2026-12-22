// Packet 070 (AT-64.8, AT-64.10, DEC-45 build-plan condition 2, DEC-50.19): the 90-day
// notification purge on a connected inbox, in the browser. User A (owner) assigns user B
// (contributor) to two tasks and then moves one of them to a restricted project that B cannot
// read. B opens the inbox. The host ages one notification and runs the purge operator command
// through the purge channel (purge-channel.ts). The whole live path runs: the purge transaction,
// the outbox, the hub, Nginx, the WebSocket and the notification feed of the web client.
import { type BrowserContext, type Page, type Request, expect, test } from "@playwright/test";

import { ageAndPurge, purgeLine } from "./purge-channel";
import { USERS, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
// The project names hold no task title: the AT-108 cases treat a task title as a leak.
const PROJECT = `Purge invalidation ${RUN}`;
const COUNT_PATH = "/api/v1/me/notifications/unread-count";
const LIST_PATH = "/api/v1/me/notifications";

// One API write in the page of A, with the CSRF token of the session and no user-action marker.
async function write(
  page: Page,
  method: string,
  path: string,
  body: unknown,
  ifMatch?: number,
): Promise<Record<string, unknown>> {
  const answer = await page.evaluate(
    async ({ method: verb, path: target, body: payload, ifMatch: revision }) => {
      const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        "X-PM-CSRF-Token": me.csrf_token,
      };
      if (revision !== undefined) {
        headers["If-Match"] = `"${revision}"`;
      }
      const response = await fetch(target, { method: verb, headers, body: JSON.stringify(payload) });
      return { status: response.status, body: (await response.json()) as Record<string, unknown> };
    },
    { method, path, body, ifMatch },
  );
  expect(answer.status, `${method} ${path}`).toBeLessThan(300);
  return answer.body;
}

// The status of one API read in the page, with the CSRF token of the session.
async function readStatus(page: Page, path: string): Promise<number> {
  return page.evaluate(async (target) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const response = await fetch(target, { cache: "no-store", headers: { "X-PM-CSRF-Token": me.csrf_token } });
    return response.status;
  }, path);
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

// The live sockets of one page pass through unchanged. Review round 3: the watch is armed on the
// inbox page before its document loads, so it sees every socket of that document. It counts the
// sockets, every user subscribe request and every `subscribed` answer to any of these requests.
// Review round 5: it keeps every server frame after the confirmation, apart from heartbeats, with
// its type and subscription. `confirmed` runs before the page gets the confirmation.
async function watchLive(page: Page, confirmed: () => void) {
  const state = {
    sockets: 0,
    subscribes: 0,
    confirmed: 0,
    confirmedSub: "",
    after: [] as { type: string; sub: string }[],
  };
  await page.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    state.sockets += 1;
    const userSubs = new Set<string>();
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("user:")) {
        userSubs.add(String(sent.sub));
        state.subscribes += 1;
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      if (state.confirmed > 0 && frame.type !== "heartbeat") {
        state.after.push({ type: String(frame.type), sub: String(frame.sub) });
      }
      if (frame.type === "subscribed" && userSubs.has(String(frame.sub))) {
        state.confirmed += 1;
        state.confirmedSub = String(frame.sub);
        confirmed();
      }
      route.send(message);
    });
  });
  return state;
}

// Every count and list read of the notification feed of one page, in start order. A test takes
// the reads after a mark, so it never uses an answer to a request that started earlier.
function recordFeed(page: Page) {
  const reads: { kind: "count" | "list"; request: Request }[] = [];
  page.on("request", (request) => {
    const path = new URL(request.url()).pathname;
    if (path === COUNT_PATH || path === LIST_PATH) {
      reads.push({ kind: path === COUNT_PATH ? "count" : "list", request });
    }
  });
  return reads;
}

// The answer of one feed read. It must be 200. Returns its JSON body.
async function okRead(read: { kind: string; request: Request }): Promise<Record<string, unknown>> {
  const response = await read.request.response();
  expect(response?.status(), `the status of the ${read.kind} read`).toBe(200);
  return (await response?.json()) as Record<string, unknown>;
}

// A creates the open and the restricted project and one task in the open project for each title.
async function setUpTasks(a: Page, titles: string[]): Promise<{ ids: string[]; restricted: string }> {
  await signIn(a, USERS.owner);
  const open = await write(a, "POST", "/api/v1/projects", {
    name: `${PROJECT} open`,
    priority: "medium",
    visibility: "organisation",
  });
  const restricted = await write(a, "POST", "/api/v1/projects", {
    name: `${PROJECT} restricted`,
    priority: "medium",
    visibility: "restricted",
  });
  const teams = await openJson<{ items: { id: string; name: string }[] }>(a, "/api/v1/teams?limit=200");
  const platform = teams.items.find((team) => team.name === "Platform");
  expect(platform, "the team Platform").toBeDefined();
  const ids: string[] = [];
  for (const title of titles) {
    const created = await write(a, "POST", "/api/v1/tasks", { title, team_id: platform?.id, project_id: open.id });
    ids.push(String(created.id));
  }
  return { ids, restricted: String(restricted.id) };
}

// The user ID of B, from a session of its own that closes before B opens the inbox.
async function contributorId(context: BrowserContext): Promise<string> {
  const page = await context.newPage();
  await signIn(page, USERS.contributor);
  return (await openJson<{ id: string }>(page, "/api/v1/me")).id;
}

test("the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)", async ({
  browser,
}) => {
  const contextA = await browser.newContext();
  const contextId = await browser.newContext();
  const contextB = await browser.newContext();
  const a = await contextA.newPage();
  const readable = `Purged readable ${RUN}`;
  const hidden = `Purged hidden ${RUN}`;

  const hiddenId = await test.step("A assigns B to two tasks and moves one to a project that B cannot read", async () => {
    const userId = await contributorId(contextId);
    await contextId.close();
    const { ids, restricted } = await setUpTasks(a, [readable, hidden]);
    for (const id of ids) {
      await write(a, "POST", `/api/v1/tasks/${id}/assignees`, { user_id: userId });
    }
    // Packet 082: the e2e stack runs comment deploy step 2, so the move sends the preview token
    // of the destination and the revision of the options snapshot (packet 077).
    const options = await openJson<{
      detail_revision: number;
      destinations: { project: { id: string }; preview_token: string }[];
    }>(a, `/api/v1/tasks/${ids[1]}/project-link-options`);
    const token = options.destinations.find((item) => item.project.id === restricted)?.preview_token;
    expect(token, "the preview token of the restricted project").toBeDefined();
    await write(
      a,
      "POST",
      `/api/v1/tasks/${ids[1]}/project-link`,
      { project_id: restricted, preview_token: token },
      options.detail_revision,
    );
    return ids[1];
  });

  // B signs in on a page of its own. The live watch starts on the inbox page after the setup, so
  // no assignment frame reaches it, and it sees the inbox document from its start.
  const start = await contextB.newPage();
  await signIn(start, USERS.contributor);
  expect(await readStatus(start, `/api/v1/tasks/${hiddenId}`), "B reads the hidden task").toBe(404);
  await start.close();
  const b = await contextB.newPage();
  // The index of the feed reads at the moment the server confirms the subscription of B.
  const confirmedAt = { reads: -1 };
  const live = await watchLive(b, () => {
    confirmedAt.reads = reads.length;
  });
  const reads = recordFeed(b);
  const invalidation = () => ({ type: "notifications.changed", sub: live.confirmedSub });
  const countsAfter = (mark: number) => reads.slice(mark).filter((read) => read.kind === "count");
  const listsAfter = (mark: number) => reads.slice(mark).filter((read) => read.kind === "list");

  const before = await test.step("B opens the inbox: the readable row shows, the hidden row does not", async () => {
    await b.goto("/inbox");
    await expect(b.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await expect(b.getByRole("link", { name: readable })).toBeVisible();
    await expect(b.getByRole("link", { name: hidden })).toHaveCount(0);
    await expect.poll(() => live.confirmed, { message: "the user subscription of the inbox page" }).toBe(1);
    // Review round 2: the plain "Inbox" label also shows while the count loads or after a failed
    // read. Review round 5: the client reloads the count and the list once after `subscribed`.
    // The baseline is the count of that reload, so this refresh is over before the purges.
    const refresh = confirmedAt.reads;
    await expect.poll(() => countsAfter(refresh).length, { message: "the count read after subscribed" }).toBeGreaterThan(0);
    await expect.poll(() => listsAfter(refresh).length, { message: "the list read after subscribed" }).toBeGreaterThan(0);
    const loads = await Promise.all(reads.map(okRead));
    const baseline = Number(loads[reads.indexOf(countsAfter(refresh)[0])].unread);
    expect(baseline, "the unread count after subscribed").toBeGreaterThan(0);
    await expect.poll(() => unread(b), { message: "the unread count in the user bar" }).toBe(baseline);
    await b.evaluate(() => {
      (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
    });
    return baseline;
  });

  await test.step("AT-64.10: the purge of the hidden row publishes no inbox event", async () => {
    expect(live.after, "server frames before the purges").toEqual([]);
    const answer = await ageAndPurge(hidden);
    expect(answer.aged, "aged rows of the hidden task").toBe(1);
    expect(answer.purge).toBe(purgeLine(0));
    expect(live.after, "server frames after the hidden purge").toEqual([]);
    await expect(b.getByRole("link", { name: readable })).toBeVisible();
    await expect(inboxLink(b, before)).toBeVisible();
  });

  await test.step("AT-64.8: the purge of the readable row removes it from the open inbox live", async () => {
    // Review round 3: only reads that start after this mark count. No read runs between the mark
    // and the purge: the socket is open, so no poll runs, and no frame came.
    const mark = reads.length;
    const answer = await ageAndPurge(readable);
    expect(answer.aged, "aged rows of the readable task").toBe(1);
    expect(answer.purge).toBe(purgeLine(1));
    await expect.poll(() => live.after.length, { message: "server frames on the inbox page" }).toBeGreaterThan(0);
    await expect.poll(() => countsAfter(mark).length, { message: "count reads after the purge" }).toBeGreaterThan(0);
    await expect.poll(() => listsAfter(mark).length, { message: "list reads after the purge" }).toBeGreaterThan(0);
    const counts = await Promise.all(countsAfter(mark).map(okRead));
    expect(Number(counts[counts.length - 1].unread), "the unread count after the purge").toBe(before - 1);
    await expect(b.getByRole("link", { name: readable })).toHaveCount(0);
    await expect(b.getByRole("alert")).toHaveCount(0);
    await expect(b.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await expect(b.getByText(/ shown$|^No notifications\.$/)).toBeVisible();
    await expect(inboxLink(b, before - 1)).toBeVisible();
    // Every list read of the refresh, also a later page of it, answered 200.
    await Promise.all(listsAfter(mark).map(okRead));
  });

  await test.step("AT-64.10: one socket, one subscription and one frame for the inbox document", async () => {
    // The outbox delivers events in commit order. A frame of the hidden purge, which committed
    // first, would therefore arrive before the frame of the readable purge. Review round 5: the
    // only frame after the confirmation, apart from heartbeats, is the invalidation for B.
    expect(live.after, "server frames for both purges").toEqual([invalidation()]);
    expect(live.sockets, "live sockets of the inbox document").toBe(1);
    expect(live.subscribes, "user subscribe requests of the inbox document").toBe(1);
    expect(live.confirmed, "confirmed user subscriptions of the inbox document").toBe(1);
    expect(await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive)).toBe(true);
  });

  await contextA.close();
  await contextB.close();
});
