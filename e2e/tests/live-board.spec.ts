// Packet 029 AC14 (AT-62 and AT-96 project board parts, RT-01, RT-02): two users view the same
// project board. User A moves and reorders cards through the API. The board of user B shows each
// change with no reload and no Refresh, and its connection indicator shows Live. The whole live
// path runs: the outbox, the hub, Nginx, the WebSocket and the column reload of the web client.
// Packet 033 measures the time (AT-130).
import { type Page, type WebSocketRoute, expect, test } from "@playwright/test";

import { USERS, card, column, signIn } from "./support";

// A new project of this run, so the case changes no data that another case reads.
const PROJECT = `Live board ${Date.now().toString(36)}`;
const TITLES = ["Live first", "Live second", "Live third"];

interface Created {
  id: string;
}

// One API write in the page of A, with the CSRF token of the session and no user-action marker.
async function write(page: Page, path: string, body: unknown): Promise<Record<string, unknown>> {
  const answer = await page.evaluate(
    async ({ path: target, body: payload }) => {
      const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
      const response = await fetch(target, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
        body: JSON.stringify(payload),
      });
      return { status: response.status, body: (await response.json()) as Record<string, unknown> };
    },
    { path, body },
  );
  expect(answer.status, `POST ${path}`).toBeLessThan(300);
  return answer.body;
}

function titlesOf(page: Page, label: string): Promise<string[]> {
  // The title of each card is its only link.
  return column(page, label).getByRole("link").allInnerTexts();
}

test("a move and a reorder of user A reach the board of user B with no reload (AT-62, AT-96)", async ({
  browser,
}) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const a = await contextA.newPage();
  // Packet 029 round 3 (finding 8): the live socket of B passes through the test, so the test can
  // add one control frame. Every frame of the page and the server passes through unchanged.
  let pageSocket: WebSocketRoute | null = null;
  let boardSub = "";
  await contextB.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("project-board:")) {
        boardSub = String(sent.sub);
      }
      server.send(message);
    });
    pageSocket = route;
  });
  const b = await contextB.newPage();

  const { projectId, tasks } = await test.step("A creates a project with three tasks", async () => {
    await signIn(a, USERS.owner);
    const project = (await write(a, "/api/v1/projects", {
      name: PROJECT,
      priority: "medium",
      visibility: "organisation",
    })) as unknown as Created;
    const teams = await a.evaluate(async () => (await (await fetch("/api/v1/teams?limit=200")).json()) as {
      items: { id: string; name: string }[];
    });
    const platform = teams.items.find((team) => team.name === "Platform");
    expect(platform, "the team Platform").toBeDefined();
    const created: Created[] = [];
    for (const title of TITLES) {
      created.push(
        (await write(a, "/api/v1/tasks", {
          title,
          team_id: platform?.id,
          project_id: project.id,
        })) as unknown as Created,
      );
    }
    return { projectId: project.id, tasks: created };
  });

  await test.step("B opens the board: it shows Live", async () => {
    await signIn(b, USERS.contributor);
    await b.goto(`/projects/${projectId}`);
    await expect(card(column(b, "To Do"), TITLES[2])).toBeVisible();
    await expect(b.getByText("Live", { exact: true })).toBeVisible();
    expect(await titlesOf(b, "To Do")).toEqual(TITLES);
    // A marker in the page of B. A reload of the document would remove it.
    await b.evaluate(() => {
      (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
    });
  });

  await test.step("A moves a card: B sees it in In Progress with no reload", async () => {
    const [first] = tasks;
    const task = await a.evaluate(
      async (id) => (await (await fetch(`/api/v1/tasks/${id}`)).json()) as Record<string, number>,
      first.id,
    );
    await write(a, `/api/v1/tasks/${first.id}/move`, {
      status: "in_progress",
      expected_workflow_revision: task.workflow_revision,
      expected_scope_revision: task.scope_revision,
    });
    await expect(card(column(b, "In Progress"), TITLES[0])).toBeVisible();
    await expect(b.getByRole("heading", { name: "To Do (2)" })).toBeVisible();
    await expect(b.getByRole("heading", { name: "In Progress (1)" })).toBeVisible();
  });

  await test.step("A moves the last card to the top: B sees the new order, and B's focus stays", async () => {
    // Packet 029 round 2 (finding 7, AT-31): B's focus is on Move to of a card that stays. The
    // test holds the column reload of B. During the read and after it, the button keeps the focus.
    const button = card(column(b, "To Do"), TITLES[1]).getByRole("button", { name: "Blocked", exact: true });
    await button.focus();
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let held = 0;
    const isReload = (url: URL) => url.pathname.endsWith("/board/columns/todo");
    await b.route(isReload, async (route) => {
      held += 1;
      await gate;
      await route.continue();
    });
    await write(a, `/api/v1/tasks/${tasks[2].id}/reorder`, {
      board: "project",
      column: "todo",
      to: "top",
    });
    await expect.poll(() => held, { message: "the held column reload of B" }).toBeGreaterThan(0);
    const during = await button.evaluate((element) => ({
      focused: element === document.activeElement,
      disabled: (element as HTMLButtonElement).disabled,
      inactive: element.getAttribute("aria-disabled"),
    }));
    expect(during, "the focused button during the reload").toEqual({
      focused: true,
      disabled: false,
      inactive: "true",
    });
    release();
    await expect.poll(() => titlesOf(b, "To Do")).toEqual([TITLES[2], TITLES[1]]);
    await expect(button).toBeFocused();
    await expect(button).not.toHaveAttribute("aria-disabled");
    await b.unroute(isReload);
  });

  await test.step("A moves the focused card of B to the top: its Up button keeps the focus", async () => {
    // Packet 029 round 3 (finding 8): the card becomes first, so Up is a position that it cannot
    // take. The button stays focusable and inactive, and the focus stays on it.
    const up = card(column(b, "To Do"), TITLES[1]).getByRole("button", { name: /^Move T-\d+ up$/ });
    await up.focus();
    await write(a, `/api/v1/tasks/${tasks[1].id}/reorder`, { board: "project", column: "todo", to: "top" });
    await expect.poll(() => titlesOf(b, "To Do")).toEqual([TITLES[1], TITLES[2]]);
    await expect(up).toBeFocused();
    await expect(up).toHaveAttribute("aria-disabled", "true");
    // toBeEnabled() reads aria-disabled too, so the test reads the native property
    expect(await up.evaluate((element) => (element as HTMLButtonElement).disabled), "native disabled").toBe(false);
  });

  await test.step("a live purge closes the focused create form of B with no focus move", async () => {
    // Packet 029 round 3 (finding 8): the test adds a view.refetch frame. The purge closes the
    // form, and no control takes the focus: not Create task, not Refresh, not the heading.
    await b.getByRole("button", { name: "Create task" }).click();
    await expect(b.getByRole("textbox", { name: "Title" })).toBeFocused();
    expect(boardSub, "the board subscription of B").not.toBe("");
    (pageSocket as WebSocketRoute | null)?.send(JSON.stringify({ type: "view.refetch", sub: boardSub }));
    await expect(b.getByRole("textbox", { name: "Title" })).toHaveCount(0);
    await expect(b.getByRole("button", { name: "Create task" })).toBeVisible();
    const focused = await b.evaluate(() => document.activeElement === document.body);
    expect(focused, "the focus after the purge").toBe(true);
  });

  await test.step("B's page never reloaded, and the board still shows Live", async () => {
    const marker = await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive);
    expect(marker, "the page marker of B").toBe(true);
    await expect(b.getByText("Live", { exact: true })).toBeVisible();
  });

  await contextA.close();
  await contextB.close();
});
