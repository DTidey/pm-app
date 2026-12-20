// Packet 070 (AT-64.8, AT-64.10, DEC-45 build-plan condition 2, DEC-50.19): the 90-day
// notification purge on a connected inbox, in the browser. User A (owner) assigns user B
// (contributor) to two tasks and then moves one of them to a restricted project that B cannot
// read. B opens the inbox. The host ages one notification and runs the purge operator command
// through the purge channel (purge-channel.ts). The whole live path runs: the purge transaction,
// the outbox, the hub, Nginx, the WebSocket and the notification feed of the web client.
import { type BrowserContext, type Page, type Response, expect, test } from "@playwright/test";

import { ageAndPurge, purgeLine } from "./purge-channel";
import { USERS, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
// The project names hold no task title: the AT-108 cases treat a task title as a leak.
const PROJECT = `Purge invalidation ${RUN}`;
const COUNT_PATH = "/api/v1/me/notifications/unread-count";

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

// The live sockets of B pass through unchanged. The state numbers each socket. For each socket it
// records every user subscribe request, every `subscribed` answer to any of these requests and
// every `notifications.changed` frame (review round 2: a second subscription is never missed).
async function watchLive(context: BrowserContext) {
  const state = { sockets: 0, subscribes: [] as number[], confirmed: [] as number[], frames: [] as number[] };
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    state.sockets += 1;
    const socket = state.sockets;
    const userSubs = new Set<string>();
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("user:")) {
        userSubs.add(String(sent.sub));
        state.subscribes.push(socket);
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      if (frame.type === "subscribed" && userSubs.has(String(frame.sub))) {
        state.confirmed.push(socket);
      }
      if (frame.type === "notifications.changed") {
        state.frames.push(socket);
      }
      route.send(message);
    });
  });
  return state;
}

// The next answer to an unread-count read of the page. Start it before the action that causes it.
function nextCount(page: Page): Promise<Response> {
  return page.waitForResponse((response) => new URL(response.url()).pathname === COUNT_PATH);
}

// A successful unread-count answer and its count.
async function countOf(response: Response): Promise<number> {
  expect(response.status(), "the status of the unread-count read").toBe(200);
  return ((await response.json()) as { unread: number }).unread;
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
    const detail = await openJson<{ detail_revision: number }>(a, `/api/v1/tasks/${ids[1]}`);
    await write(a, "POST", `/api/v1/tasks/${ids[1]}/project-link`, { project_id: restricted }, detail.detail_revision);
    return ids[1];
  });

  // The live watch starts after the setup, so no assignment frame reaches a socket of B.
  const live = await watchLive(contextB);
  const b = await contextB.newPage();
  const socket = await test.step("B opens the inbox: the readable row shows, the hidden row does not", async () => {
    await signIn(b, USERS.contributor);
    expect(await readStatus(b, `/api/v1/tasks/${hiddenId}`), "B reads the hidden task").toBe(404);
    const loaded = nextCount(b);
    await b.goto("/inbox");
    // Review round 2: the plain "Inbox" label also shows while the count loads or after a failed
    // read. The baseline is the count of a successful read, and it holds the readable row.
    expect(await countOf(await loaded), "the unread count of the inbox load").toBeGreaterThan(0);
    await expect(b.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await expect(b.getByRole("link", { name: readable })).toBeVisible();
    await expect(b.getByRole("link", { name: hidden })).toHaveCount(0);
    await expect
      .poll(() => live.sockets > 0 && live.confirmed.includes(live.sockets), {
        message: "the user subscription of the inbox page",
      })
      .toBe(true);
    await b.evaluate(() => {
      (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
    });
    return live.sockets;
  });
  const framesOnInbox = () => live.frames.filter((found) => found === socket).length;
  const onInbox = (list: number[]) => list.filter((found) => found === socket);
  await expect.poll(() => unread(b), { message: "the unread count in the user bar" }).toBeGreaterThan(0);
  const before = await unread(b);

  await test.step("AT-64.10: the purge of the hidden row publishes no inbox event", async () => {
    const answer = await ageAndPurge(hidden);
    expect(answer.aged, "aged rows of the hidden task").toBe(1);
    expect(answer.purge).toBe(purgeLine(0));
    expect(framesOnInbox(), "notifications.changed frames after the hidden purge").toBe(0);
    await expect(b.getByRole("link", { name: readable })).toBeVisible();
    await expect(inboxLink(b, before)).toBeVisible();
  });

  await test.step("AT-64.8: the purge of the readable row removes it from the open inbox live", async () => {
    const refreshed = nextCount(b);
    const answer = await ageAndPurge(readable);
    expect(answer.aged, "aged rows of the readable task").toBe(1);
    expect(answer.purge).toBe(purgeLine(1));
    // Review round 2: the live refresh reads the count successfully, and the label shows it.
    expect(await countOf(await refreshed), "the unread count after the purge").toBe(before - 1);
    await expect(b.getByRole("link", { name: readable })).toHaveCount(0);
    await expect(inboxLink(b, before - 1)).toBeVisible();
    await expect.poll(framesOnInbox, { message: "notifications.changed frames on the inbox socket" }).toBe(1);
  });

  await test.step("AT-64.10: B got exactly one frame for both purges, with no reconnect and no reload", async () => {
    // The outbox delivers events in commit order. A frame of the hidden purge, which committed
    // first, would therefore arrive before the frame of the readable purge.
    expect(framesOnInbox(), "notifications.changed frames for both purges").toBe(1);
    expect(live.sockets, "live sockets of B").toBe(socket);
    expect(onInbox(live.subscribes), "user subscribe requests on the inbox socket").toHaveLength(1);
    expect(onInbox(live.confirmed), "confirmed user subscriptions on the inbox socket").toHaveLength(1);
    expect(await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive)).toBe(true);
  });

  await contextA.close();
  await contextB.close();
});
