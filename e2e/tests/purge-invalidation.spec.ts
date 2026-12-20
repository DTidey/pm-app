// Packet 070 (AT-64.8, AT-64.10, DEC-45 build-plan condition 2, DEC-50.19): the 90-day
// notification purge on a connected inbox, in the browser. User A (owner) assigns user B
// (contributor) to two tasks and then moves one of them to a restricted project that B cannot
// read. B opens the inbox. The host ages one notification and runs the purge operator command
// through the purge channel (purge-channel.ts). The whole live path runs: the purge transaction,
// the outbox, the hub, Nginx, the WebSocket and the notification feed of the web client.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import { ageAndPurge, purgeLine } from "./purge-channel";
import { USERS, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
// The project names hold no task title: the AT-108 cases treat a task title as a leak.
const PROJECT = `Purge invalidation ${RUN}`;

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

// The live sockets of B pass through unchanged. The state numbers each socket and records the
// socket of each confirmed user subscription and of each `notifications.changed` frame.
async function watchLive(context: BrowserContext) {
  const state = { sockets: 0, confirmed: [] as number[], frames: [] as number[] };
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    state.sockets += 1;
    const socket = state.sockets;
    let userSub = "";
    const server = route.connectToServer();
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
        state.confirmed.push(socket);
      }
      if (frame.sub === userSub && frame.type === "notifications.changed") {
        state.frames.push(socket);
      }
      route.send(message);
    });
  });
  return state;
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
    await b.goto("/inbox");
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
    const answer = await ageAndPurge(readable);
    expect(answer.aged, "aged rows of the readable task").toBe(1);
    expect(answer.purge).toBe(purgeLine(1));
    await expect(b.getByRole("link", { name: readable })).toHaveCount(0);
    await expect(inboxLink(b, before - 1)).toBeVisible();
    await expect.poll(framesOnInbox, { message: "notifications.changed frames on the inbox socket" }).toBe(1);
  });

  await test.step("AT-64.10: B got exactly one frame for both purges, with no reconnect and no reload", async () => {
    // The outbox delivers events in commit order. A frame of the hidden purge, which committed
    // first, would therefore arrive before the frame of the readable purge.
    expect(framesOnInbox(), "notifications.changed frames for both purges").toBe(1);
    expect(live.sockets, "live sockets of B").toBe(socket);
    expect(live.confirmed.filter((found) => found === socket), "user subscriptions").toHaveLength(1);
    expect(await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive)).toBe(true);
  });

  await contextA.close();
  await contextB.close();
});
