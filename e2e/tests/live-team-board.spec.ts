// Packet 081 (I3-05): the live team board. User A (owner) writes through the API. User B
// (contributor, a member of Platform) watches the Platform team board. The whole live path runs:
// the outbox, the hub and its team board screen, Nginx, the WebSocket and the column reload.
// AT-62 (team), AT-83 (team board subscription), AT-84 (create, edit and move), AT-100 (team run)
// and AT-86 (team board departure). Round 3: AT-107 (team board part) with two tabs of the
// contributor and an admin session.
import { type Page, expect, test } from "@playwright/test";

import { USERS, card, column, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
const SHOWN = `Live team shown ${RUN}`;
const HIDDEN = `Live team hidden ${RUN}`;
const RENAMED = `Live team renamed ${RUN}`;

interface Created {
  id: string;
}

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
      // A 204 answer (a membership removal) has no body.
      const raw = await response.text();
      return { status: response.status, body: (raw ? JSON.parse(raw) : {}) as Record<string, unknown> };
    },
    { method, path, body, ifMatch },
  );
  expect(answer.status, `${method} ${path}`).toBeLessThan(300);
  return answer.body;
}

// The count in the heading of a column of B, for example 70 for "To Do (70)".
async function total(page: Page, label: string): Promise<number> {
  const text = await column(page, label).getByRole("heading", { level: 3 }).innerText();
  return Number(/\((\d+)\)$/.exec(text)?.[1] ?? Number.NaN);
}

test("the team board of user B follows the writes of user A live (AT-62, AT-83, AT-84, AT-86, AT-100)", async ({
  browser,
}) => {
  const a = await (await browser.newContext()).newPage();
  const b = await (await browser.newContext()).newPage();

  const setup = await test.step("A creates a readable and a restricted project", async () => {
    await signIn(a, USERS.owner);
    const open = (await write(a, "POST", "/api/v1/projects", {
      name: `Live team open ${RUN}`,
      priority: "medium",
      visibility: "organisation",
    })) as unknown as Created;
    const closed = (await write(a, "POST", "/api/v1/projects", {
      name: `Live team closed ${RUN}`,
      priority: "medium",
      visibility: "restricted",
    })) as unknown as Created;
    const teams = await openJson<{ items: { id: string; name: string }[] }>(a, "/api/v1/teams?limit=200");
    const platform = teams.items.find((team) => team.name === "Platform");
    expect(platform, "the team Platform").toBeDefined();
    return { open: open.id, closed: closed.id, team: platform?.id ?? "" };
  });

  await test.step("B opens the Platform team board: it shows Live (AT-83)", async () => {
    await signIn(b, USERS.contributor);
    await b.goto(`/teams/${setup.team}`);
    await expect(b.getByText("Live", { exact: true })).toBeVisible();
    await b.evaluate(() => {
      (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
    });
  });

  const shown = await test.step("A creates a task: B's team board counts it, then shows it on top (AT-84, AT-62)", async () => {
    const before = await total(b, "To Do");
    const created = (await write(a, "POST", "/api/v1/tasks", {
      title: SHOWN,
      team_id: setup.team,
      project_id: setup.open,
    })) as unknown as Created;
    // The card enters at the bottom of the column, which can be past the first page of 50.
    await expect.poll(() => total(b, "To Do"), { message: "the To Do count of B" }).toBe(before + 1);
    await write(a, "POST", `/api/v1/tasks/${created.id}/reorder`, { board: "team", column: "todo", to: "top" });
    await expect(card(column(b, "To Do"), SHOWN)).toBeVisible();
    return created;
  });

  await test.step("A edits the title: B sees the new title (AT-84 edit)", async () => {
    const task = await openJson<Record<string, number>>(a, `/api/v1/tasks/${shown.id}`);
    await write(a, "PATCH", `/api/v1/tasks/${shown.id}`, { title: RENAMED }, task.detail_revision);
    await expect(card(column(b, "To Do"), RENAMED)).toBeVisible();
  });

  await test.step("A moves the task: B sees it in In Progress (AT-84 move)", async () => {
    const task = await openJson<Record<string, number>>(a, `/api/v1/tasks/${shown.id}`);
    await write(a, "POST", `/api/v1/tasks/${shown.id}/move`, {
      status: "in_progress",
      expected_workflow_revision: task.workflow_revision,
      expected_scope_revision: task.scope_revision,
    });
    await expect(card(column(b, "To Do"), RENAMED)).toHaveCount(0);
    await write(a, "POST", `/api/v1/tasks/${shown.id}/reorder`, { board: "team", column: "in_progress", to: "top" });
    await expect(card(column(b, "In Progress"), RENAMED)).toBeVisible();
  });

  await test.step("A changes tasks of the restricted project: B sees nothing of them (AT-100)", async () => {
    const before = await total(b, "To Do");
    const progress = await total(b, "In Progress");
    for (let n = 0; n < 5; n += 1) {
      await write(a, "POST", "/api/v1/tasks", {
        title: `${HIDDEN} ${n}`,
        team_id: setup.team,
        project_id: setup.closed,
      });
    }
    // A readable change after the hidden ones: when its count shows, the hidden ones were handled.
    await write(a, "POST", "/api/v1/tasks", { title: `${SHOWN} after`, team_id: setup.team, project_id: setup.open });
    await expect.poll(() => total(b, "To Do"), { message: "the To Do count of B" }).toBe(before + 1);
    await expect(b.getByText(HIDDEN, { exact: false })).toHaveCount(0);
    expect(await total(b, "In Progress")).toBe(progress);
  });

  await test.step("A links the task to the restricted project: it leaves B's board (AT-86)", async () => {
    const progress = await total(b, "In Progress");
    // Packet 090: the e2e stack runs comment deploy step 2 (packet 082), so the link sends the
    // preview token of the destination and the detail revision of the same options read (packet
    // 077). The token digests the detail and discussion revisions, the scope and its audience.
    const options = await openJson<{
      detail_revision: number;
      destinations: { project: { id: string }; preview_token: string }[];
    }>(a, `/api/v1/tasks/${shown.id}/project-link-options`);
    const token = options.destinations.find((item) => item.project.id === setup.closed)?.preview_token;
    expect(token, "the preview token of the restricted project").toBeDefined();
    const path = `/api/v1/tasks/${shown.id}/project-link`;
    await write(a, "POST", path, { project_id: setup.closed, preview_token: token }, options.detail_revision);
    await expect(card(column(b, "In Progress"), RENAMED)).toHaveCount(0);
    await expect.poll(() => total(b, "In Progress"), { message: "the In Progress count of B" }).toBe(progress - 1);
    expect(await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive)).toBe(true);
  });
});

// Packet 081 round 3: AT-107 (team board part, AC-29 rules 2 and 3). The contributor has two tabs.
// Tab one shows the Data team board with a drag in progress on a Research pipeline card. Tab two
// shows the editor of another Research pipeline task. The admin removes the contributor from
// Platform, the team with the grant to Research pipeline. The contributor keeps the Data board.
// Both tabs drop every Research pipeline card and value, the drag moves nothing, and the board
// stays open. The test then restores the memberships for the later projects.
test("AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag", async ({
  browser,
}) => {
  const admin = await (await browser.newContext()).newPage();
  const contributorContext = await browser.newContext();
  const board = await contributorContext.newPage();
  const editor = await contributorContext.newPage();
  const titles = { dragged: `AT-107 dragged ${RUN}`, edited: `AT-107 edited ${RUN}`, kept: `AT-107 kept ${RUN}` };

  await signIn(admin, USERS.admin);
  await signIn(board, USERS.contributor);
  const me = await openJson<{ id: string }>(board, "/api/v1/me");
  const teams = await openJson<{ items: { id: string; name: string }[] }>(admin, "/api/v1/teams?limit=200");
  const teamId = (name: string) => teams.items.find((item) => item.name === name)?.id ?? "";
  const projects = await openJson<{ items: { id: string; name: string }[] }>(admin, "/api/v1/projects?limit=200");
  const projectId = (name: string) => projects.items.find((item) => item.name === name)?.id ?? "";
  const [platform, data] = [teamId("Platform"), teamId("Data")];
  const [research, intranet] = [projectId("Research pipeline"), projectId("Intranet refresh")];
  expect([platform, data, research, intranet].every(Boolean), "the fixture teams and projects").toBe(true);
  const membership = `/api/v1/teams/${platform}/memberships/${me.id}`;

  await write(admin, "POST", `/api/v1/teams/${data}/memberships`, { user_id: me.id });
  try {
    const task = async (title: string, project: string) =>
      (await write(admin, "POST", "/api/v1/tasks", { title, team_id: data, project_id: project })) as unknown as Created;
    const dragged = await task(titles.dragged, research);
    const edited = await task(titles.edited, research);
    await task(titles.kept, intranet);

    await test.step("tab two opens the editor of a Research pipeline task", async () => {
      await editor.goto(`/tasks/${edited.id}`);
      await expect(editor.getByRole("heading", { level: 2, name: new RegExp(`^${titles.edited} \\(`) })).toBeVisible();
      await editor.getByRole("button", { name: "Edit", exact: true }).click();
      await expect(editor.getByRole("form", { name: "Edit task" })).toBeVisible();
    });

    const moves: string[] = [];
    board.on("request", (sent) => {
      if (sent.method() === "POST" && sent.url().endsWith(`/api/v1/tasks/${dragged.id}/move`)) moves.push(sent.url());
    });

    await test.step("tab one opens the Data team board and starts a drag of a Research card", async () => {
      await board.goto(`/teams/${data}`);
      await expect(board.getByText("Live", { exact: true })).toBeVisible();
      await expect(card(column(board, "To Do"), titles.dragged)).toBeVisible();
      const source = card(column(board, "To Do"), titles.dragged);
      await source.getByText(/^T-\d+$/).hover();
      await board.mouse.down();
      await source.hover({ position: { x: 12, y: 12 } });
      await column(board, "In Progress").hover();
    });

    await test.step("the admin removes the contributor from Platform: both tabs purge (AT-107)", async () => {
      await write(admin, "DELETE", membership, undefined);
      await expect(card(column(board, "To Do"), titles.dragged)).toHaveCount(0);
      await expect(board.getByText(titles.edited)).toHaveCount(0);
      await expect(editor.getByText(titles.edited)).toHaveCount(0);
      await expect(editor.getByRole("form", { name: "Edit task" })).toHaveCount(0);
    });

    await test.step("the drag is cancelled: the drop moves nothing", async () => {
      await column(board, "In Progress").hover({ position: { x: 20, y: 20 } });
      await board.mouse.up();
      await expect(card(column(board, "In Progress"), titles.dragged)).toHaveCount(0);
      expect(moves, "move requests of the dragged card").toEqual([]);
      // The contributor keeps the Data board: it reloads and shows the readable card only.
      await expect(card(column(board, "To Do"), titles.kept)).toBeVisible();
      await expect(board.getByText(titles.dragged)).toHaveCount(0);
      const after = await openJson<{ status: string }>(admin, `/api/v1/tasks/${dragged.id}`);
      expect(after.status).toBe("todo");
    });
  } finally {
    // Restore the fixture memberships: the later projects sign in as contributor on Platform.
    await write(admin, "POST", `/api/v1/teams/${platform}/memberships`, { user_id: me.id });
    await write(admin, "DELETE", `/api/v1/teams/${data}/memberships/${me.id}`, undefined);
    await contributorContext.close();
  }
});
