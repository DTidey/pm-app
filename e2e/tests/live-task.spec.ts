// Packet 030 AC13 (AT-62.5, AT-62.19, AT-62.20, AT-63.1 to AT-63.3, AT-63.5, AT-63.6, AT-31.6,
// RT-01, RT-03): three users and one task. User A (owner) creates the task. B has the task open
// in the editor with unsaved text. Round 2: a third user W (admin) edits the task, adds an assignee
// and moves it, through the API, so the notice can only name W if the page reads the latest
// actor. The page of B shows each change with no reload: "Changed by admin", the new values, and
// the unsaved text and the focus kept. A save of B then gets the CON-01 conflict answer and keeps the text. The whole live path
// runs: the outbox, the hub, Nginx, the WebSocket and the task reload of the web client.
import { type Page, expect, test } from "@playwright/test";

import { USERS, openJson, signIn } from "./support";

// A new project of this run, so the case changes no data that another case reads.
const PROJECT = `Live task ${Date.now().toString(36)}`;
const DRAFT = "Unsaved title of B";
const CONFLICT =
  "This task changed while you edited it. The current values are shown. Your changes are kept. " +
  "Save again to replace the current values.";

interface Detail {
  id: string;
  detail_revision: number;
  workflow_revision: number;
  scope_revision: number;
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
      return { status: response.status, body: (await response.json()) as Record<string, unknown> };
    },
    { method, path, body, ifMatch },
  );
  expect(answer.status, `${method} ${path}`).toBeLessThan(300);
  return answer.body;
}

test("changes of user W reach the open editor of user B with no reload (AT-62, AT-63)", async ({ browser }) => {
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  const contextW = await browser.newContext();
  const a = await contextA.newPage();
  const w = await contextW.newPage();
  // The live socket of B passes through the test unchanged. The test only records when the
  // server confirmed the task subscription, so W writes after B listens.
  let taskSub = "";
  let confirmed = false;
  await contextB.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("task:")) {
        taskSub = String(sent.sub);
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      if (frame.type === "subscribed" && frame.sub === taskSub) {
        confirmed = true;
      }
      route.send(message);
    });
  });
  const b = await contextB.newPage();
  const form = b.getByRole("form", { name: "Edit task" });
  const title = form.getByLabel("Title");

  const taskId = await test.step("A creates a project with one task", async () => {
    await signIn(a, USERS.owner);
    const project = await write(a, "POST", "/api/v1/projects", {
      name: PROJECT,
      priority: "medium",
      visibility: "organisation",
    });
    // Packet 051 (DEC-48): every read carries the token of the session.
    const teams = await openJson<{ items: { id: string; name: string }[] }>(a, "/api/v1/teams?limit=200");
    const platform = teams.items.find((team) => team.name === "Platform");
    expect(platform, "the team Platform").toBeDefined();
    const created = await write(a, "POST", "/api/v1/tasks", {
      title: "Live task title",
      team_id: platform?.id,
      project_id: project.id,
    });
    return String(created.id);
  });

  const contributorId = await test.step("B opens the task and types in the editor", async () => {
    await signIn(b, USERS.contributor);
    await b.goto(`/tasks/${taskId}`);
    await expect(b.getByRole("heading", { level: 2, name: /^Live task title \(T-\d+\)$/ })).toBeVisible();
    await expect.poll(() => confirmed, { message: "the task subscription of B" }).toBe(true);
    // A marker in the page of B. A reload of the document would remove it.
    await b.evaluate(() => {
      (window as unknown as { pmE2eLive?: boolean }).pmE2eLive = true;
    });
    await b.getByRole("button", { name: "Edit" }).click();
    await title.fill(DRAFT);
    await expect(title).toBeFocused();
    return (await openJson<{ id: string }>(b, "/api/v1/me")).id;
  });

  await test.step("W edits the title: B sees Changed by admin, the new value and the draft", async () => {
    await signIn(w, USERS.admin);
    await write(w, "PATCH", `/api/v1/tasks/${taskId}`, { title: "Title of W" }, 1);
    await expect(form.getByRole("status").filter({ hasText: "Changed by" })).toHaveText("Changed by admin.");
    await expect(b.getByRole("heading", { level: 2, name: /^Title of W \(T-\d+\)$/ })).toBeVisible();
    await expect(form.getByLabel("Current values")).toContainText("Title of W");
    await expect(title).toHaveValue(DRAFT);
    await expect(title).toBeFocused();
  });

  await test.step("W adds B as an assignee: the page of B shows the new assignee", async () => {
    await write(w, "POST", `/api/v1/tasks/${taskId}/assignees`, { user_id: contributorId });
    // The list of assignees, not the options of the picker, which also name people. Each item
    // holds the name and its Remove button.
    const assignees = b.getByRole("region", { name: "Assignees" }).getByRole("list");
    await expect(assignees.getByRole("button", { name: "Remove contributor" })).toBeVisible();
    await expect(form.getByRole("status").filter({ hasText: "Changed by" })).toHaveText("Changed by admin.");
    await expect(title).toHaveValue(DRAFT);
  });

  await test.step("W moves the task: the page of B shows the new status", async () => {
    const detail = await openJson<Detail>(w, `/api/v1/tasks/${taskId}`);
    await write(w, "POST", `/api/v1/tasks/${taskId}/move`, {
      status: "in_progress",
      expected_workflow_revision: detail.workflow_revision,
      expected_scope_revision: detail.scope_revision,
    });
    await expect(b.getByRole("definition").filter({ hasText: /^In Progress$/ })).toBeVisible();
    await expect(title).toHaveValue(DRAFT);
  });

  await test.step("B saves with the old revision: the conflict answer keeps the draft", async () => {
    await form.getByRole("button", { name: "Save" }).click();
    await expect(form.getByRole("alert")).toHaveText(CONFLICT);
    await expect(title).toHaveValue(DRAFT);
    await expect(form.getByRole("status").filter({ hasText: "Changed by" })).toHaveCount(0);
  });

  await test.step("the page of B never reloaded", async () => {
    const marker = await b.evaluate(() => (window as unknown as { pmE2eLive?: boolean }).pmE2eLive);
    expect(marker, "the page marker of B").toBe(true);
  });

  await contextA.close();
  await contextB.close();
  await contextW.close();
});
