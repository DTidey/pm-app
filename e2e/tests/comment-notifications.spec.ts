// Packet 088 (I3-08, spec 065 section c): status and comment notifications on the throwaway stack.
// AT-64 (comment part, RT-04, NT-01): user A (owner) assigns user B (contributor), comments and
// moves the task. B's open inbox shows each row and the unread count live, with no reload.
// AT-84 (comment case, AC-27 rules 7 and 10): B watches the Platform team board without a grant to
// a restricted project of A. A comments on a task of that project and on a readable task. B gets
// no event about the restricted comment. A gets an invalidation on the team board and on the
// project board. No frame holds comment text. The e2e stack runs deploy step 2 of packet 077.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import { USERS, card, column, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
const NOTIFIED = `Notified task ${RUN}`;
const OPEN_TASK = `Open comment task ${RUN}`;
const CLOSED_TASK = `Closed comment task ${RUN}`;
const SECRET = `Comment words ${RUN}`;

interface Created {
  id: string;
}

// One API write in the page, with the CSRF token of the session and no user-action marker.
async function write(page: Page, path: string, body: unknown, ifMatch?: number): Promise<Record<string, unknown>> {
  const answer = await page.evaluate(
    async ({ path: target, body: payload, ifMatch: revision }) => {
      const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
      const headers: Record<string, string> = { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token };
      if (revision !== undefined) {
        headers["If-Match"] = `"${revision}"`;
      }
      const response = await fetch(target, { method: "POST", headers, body: JSON.stringify(payload) });
      return { status: response.status, body: (await response.json()) as Record<string, unknown> };
    },
    { path, body, ifMatch },
  );
  expect(answer.status, `POST ${path}`).toBeLessThan(300);
  return answer.body;
}

async function platformId(page: Page): Promise<string> {
  const teams = await openJson<{ items: { id: string; name: string }[] }>(page, "/api/v1/teams?limit=200");
  const platform = teams.items.find((team) => team.name === "Platform");
  expect(platform, "the team Platform").toBeDefined();
  return platform?.id ?? "";
}

async function project(page: Page, name: string, visibility: "organisation" | "restricted"): Promise<string> {
  const created = (await write(page, "/api/v1/projects", { name, priority: "medium", visibility })) as unknown as Created;
  return created.id;
}

async function task(page: Page, title: string, team: string, projectId: string): Promise<string> {
  const created = (await write(page, "/api/v1/tasks", { title, team_id: team, project_id: projectId })) as unknown as Created;
  return created.id;
}

async function comment(page: Page, taskId: string, body: string): Promise<void> {
  await write(page, `/api/v1/tasks/${taskId}/comments`, { body });
}

async function moveTo(page: Page, taskId: string, status: string): Promise<void> {
  const current = await openJson<Record<string, number>>(page, `/api/v1/tasks/${taskId}`);
  await write(page, `/api/v1/tasks/${taskId}/move`, {
    status,
    expected_workflow_revision: current.workflow_revision,
    expected_scope_revision: current.scope_revision,
  });
}

// Every server frame of the context, with the topic of its subscription.
interface Frame {
  topic: string;
  type: string;
  change?: string;
  raw: string;
}

async function watchFrames(context: BrowserContext): Promise<Frame[]> {
  const frames: Frame[] = [];
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const topics = new Map<string, string>();
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe") {
        topics.set(String(sent.sub), String(sent.topic));
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string; change?: string };
      frames.push({
        topic: topics.get(String(frame.sub)) ?? "",
        type: String(frame.type),
        change: frame.change,
        raw: String(message),
      });
      route.send(message);
    });
  });
  return frames;
}

function commentFrames(frames: Frame[], topic: string): Frame[] {
  return frames.filter((frame) => frame.topic === topic && frame.type === "column.changed" && frame.change === "comments");
}

async function markPage(page: Page): Promise<void> {
  await page.evaluate(() => {
    (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
  });
}

async function stillMarked(page: Page): Promise<boolean | undefined> {
  return page.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive);
}

function inboxRow(page: Page, title: string) {
  return page.getByRole("listitem").filter({ has: page.getByRole("link", { name: title, exact: true }) });
}

test("comment and status notifications reach the open inbox of B live (AT-64 comment part, NT-01)", async ({
  browser,
}) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const a = await contextA.newPage();
  const b = await contextB.newPage();
  await signIn(a, USERS.owner);
  const team = await platformId(a);
  const open = await project(a, `Notification project ${RUN}`, "organisation");
  const taskId = await task(a, NOTIFIED, team, open);
  const { display_id: displayId } = await openJson<{ display_id: string }>(a, `/api/v1/tasks/${taskId}`);

  const contributorId = await test.step("B opens the inbox", async () => {
    await signIn(b, USERS.contributor);
    await b.goto("/inbox");
    await expect(b.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    await markPage(b);
    return (await openJson<{ id: string }>(b, "/api/v1/me")).id;
  });

  await test.step("A assigns B, then comments: B sees the comment row with no text", async () => {
    await write(a, `/api/v1/tasks/${taskId}/assignees`, { user_id: contributorId });
    await expect(inboxRow(b, NOTIFIED)).toHaveCount(1);
    const assigned = await openJson<{ unread: number }>(b, "/api/v1/me/notifications/unread-count");
    await expect(b.getByRole("link", { name: `Inbox (${assigned.unread} unread)`, exact: true })).toBeVisible();
    await comment(a, taskId, SECRET);
    // Packet 122 (AT-64.15): the unread count of B updates right after the comment, before any
    // other event, with no reload
    await expect(b.getByRole("link", { name: `Inbox (${assigned.unread + 1} unread)`, exact: true })).toBeVisible();
    expect(await stillMarked(b), "the inbox page of B did not reload for the count").toBe(true);
    await expect(inboxRow(b, NOTIFIED)).toHaveCount(2);
    await expect(inboxRow(b, NOTIFIED).first()).toContainText(`${USERS.owner.username} commented on ${displayId} ${NOTIFIED}`);
    await expect(b.getByText(SECRET)).toHaveCount(0);
  });

  await test.step("A moves the task to Blocked: B sees the status row", async () => {
    await moveTo(a, taskId, "blocked");
    await expect(inboxRow(b, NOTIFIED)).toHaveCount(3);
    await expect(inboxRow(b, NOTIFIED).first()).toContainText(
      `${USERS.owner.username} moved ${displayId} to Blocked: ${NOTIFIED}`,
    );
    const count = await openJson<{ unread: number }>(b, "/api/v1/me/notifications/unread-count");
    await expect(b.getByRole("link", { name: `Inbox (${count.unread} unread)`, exact: true })).toBeVisible();
    expect(await stillMarked(b), "the inbox page of B never reloaded").toBe(true);
  });

  await test.step("B comments, then A moves the task: B gets a row for the move only (NT-01 omits the actor)", async () => {
    const before = (await openJson<{ total: number }>(a, "/api/v1/me/notifications")).total;
    await comment(b, taskId, "A reply of B");
    await moveTo(a, taskId, "in_progress");
    await expect(inboxRow(b, NOTIFIED)).toHaveCount(4);
    await expect(inboxRow(b, NOTIFIED).first()).toContainText(`moved ${displayId} to In Progress`);
    const kinds = await openJson<{ items: { kind: string; task: { id: string } }[] }>(b, "/api/v1/me/notifications");
    const own = kinds.items.filter((item) => item.task.id === taskId).map((item) => item.kind);
    expect(own).toEqual(["status", "status", "comment", "assignment"]);
    const after = (await openJson<{ total: number }>(a, "/api/v1/me/notifications")).total;
    expect(after, "A is not an assignee, so A gets no row").toBe(before);
  });

  await contextA.close();
  await contextB.close();
});

test("a comment on a restricted task reaches only granted board watchers (AT-84 comment case)", async ({ browser }) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const framesA = await watchFrames(contextA);
  const framesB = await watchFrames(contextB);
  const aTeam = await contextA.newPage();
  const aProject = await contextA.newPage();
  const b = await contextB.newPage();
  await signIn(aTeam, USERS.owner);
  const team = await platformId(aTeam);
  const open = await project(aTeam, `Board comments open ${RUN}`, "organisation");
  const closed = await project(aTeam, `Board comments closed ${RUN}`, "restricted");
  const openTask = await task(aTeam, OPEN_TASK, team, open);
  const closedTask = await task(aTeam, CLOSED_TASK, team, closed);
  const teamTopic = `team-board:${team}`;
  const projectTopic = `project-board:${closed}`;

  await test.step("A watches the team board and the restricted project board. B watches the team board", async () => {
    await aTeam.goto(`/teams/${team}`);
    await expect(aTeam.getByText("Live", { exact: true })).toBeVisible();
    await aProject.goto(`/projects/${closed}`);
    await expect(card(column(aProject, "To Do"), CLOSED_TASK)).toBeVisible();
    await signIn(b, USERS.contributor);
    await b.goto(`/teams/${team}`);
    await expect(b.getByText("Live", { exact: true })).toBeVisible();
    await markPage(b);
  });

  await test.step("A comments on the restricted task: A's boards get the invalidation, B gets nothing", async () => {
    await comment(aTeam, closedTask, SECRET);
    await expect.poll(() => commentFrames(framesA, teamTopic).length, { message: "A team board" }).toBe(1);
    await expect.poll(() => commentFrames(framesA, projectTopic).length, { message: "A project board" }).toBe(1);
  });

  await test.step("A comments on the readable task: B gets exactly that one invalidation", async () => {
    await comment(aTeam, openTask, SECRET);
    // The hub handles the events in order, so a frame of the first comment would come first.
    await expect.poll(() => commentFrames(framesB, teamTopic).length, { message: "B team board" }).toBe(1);
    expect(commentFrames(framesB, teamTopic)).toHaveLength(1);
    await expect.poll(() => commentFrames(framesA, teamTopic).length).toBe(2);
    for (const frame of [...framesA, ...framesB]) {
      expect(frame.raw, "no frame holds comment text or a title").not.toContain(SECRET);
      expect(frame.raw).not.toContain(CLOSED_TASK);
    }
  });

  await test.step("B reconnects: the refetch shows no restricted task", async () => {
    await b.reload();
    await expect(b.getByText("Live", { exact: true })).toBeVisible();
    await expect(b.getByText(CLOSED_TASK)).toHaveCount(0);
    const before = commentFrames(framesB, teamTopic).length;
    await comment(aTeam, closedTask, `${SECRET} again`);
    await comment(aTeam, openTask, `${SECRET} again`);
    await expect.poll(() => commentFrames(framesB, teamTopic).length).toBe(before + 1);
    await expect(b.getByText(CLOSED_TASK)).toHaveCount(0);
  });

  await contextA.close();
  await contextB.close();
});
