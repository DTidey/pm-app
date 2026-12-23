// Packet 096 AC12 (I3-10, spec 065 section e): the bulk select mode on both boards and the team
// retirement checklist in a real browser, under the production CSP (DEC-52.12).
// - BK-01, BK-02, DEC-52.6: on the project board, remove a person from the selected cards. The
//   cards then show the ON-03 flag (DEC-52.9).
// - BK-01, DEC-52.8: on the team board, change the team of the selected cards. They leave it.
// - DEC-41.1: the checklist moves the outstanding tasks of a new team, then retires the team.
import { type Page, expect, test } from "@playwright/test";

import { TEAM_BOARDS, USERS, card, column, signIn } from "./support";

interface Created {
  id: string;
  display_id: string;
  title: string;
  name: string;
}

// One protected API call in the page, with the token of GET /api/v1/me, as the client does.
async function api(page: Page, method: string, path: string, body?: unknown): Promise<Created> {
  const answer = await page.evaluate(
    async ({ method: verb, path: target, body: payload }) => {
      const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as {
        id: string;
        csrf_token: string;
      };
      const init: RequestInit = {
        method: verb,
        cache: "no-store",
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
      };
      if (payload !== undefined) {
        init.body = JSON.stringify(payload).replace('"<me>"', JSON.stringify(me.id));
      }
      const response = await fetch(target, init);
      return { status: response.status, text: await response.text() };
    },
    { method, path, body },
  );
  expect(answer.status, `${method} ${path}: ${answer.text}`).toBeLessThan(300);
  return JSON.parse(answer.text) as Created;
}

async function teamId(page: Page, name: string): Promise<string> {
  const teams = (await api(page, "GET", "/api/v1/teams?limit=200")) as unknown as {
    items: { id: string; name: string }[];
  };
  const found = teams.items.find((team) => team.name === name);
  expect(found, `the team ${name}`).toBeDefined();
  return found?.id ?? "";
}

async function newProject(page: Page, name: string): Promise<Created> {
  return api(page, "POST", "/api/v1/projects", { name, priority: "medium", visibility: "organisation" });
}

async function newTasks(page: Page, project: string, team: string, titles: string[], mine = false) {
  const created: Created[] = [];
  for (const title of titles) {
    const body = { title, team_id: team, project_id: project, ...(mine && { assignee_ids: ["<me>"] }) };
    created.push(await api(page, "POST", "/api/v1/tasks", body));
  }
  return created;
}

async function waitIdle(page: Page): Promise<void> {
  const refresh = page.getByRole("button", { name: "Refresh" });
  await expect(refresh).toBeEnabled();
  await expect(refresh).not.toHaveAttribute("aria-disabled", "true");
}

// Select mode, then one checkbox for each task, by keyboard: Tab focus and Space.
async function selectTasks(page: Page, tasks: Created[]): Promise<void> {
  await waitIdle(page);
  await page.getByRole("button", { name: "Select", exact: true }).click();
  await expect(page.getByRole("button", { name: "Select", exact: true })).toHaveAttribute("aria-pressed", "true");
  for (const task of tasks) {
    const box = page.getByRole("checkbox", { name: `Select ${task.display_id}` });
    await box.focus();
    await page.keyboard.press("Space");
    await expect(box).toBeChecked();
  }
  const bar = page.getByRole("region", { name: "Selection" });
  await expect(bar.getByText(`${tasks.length} selected`, { exact: true })).toBeVisible();
}

async function previewAndConfirm(page: Page, count: number): Promise<void> {
  const bar = page.getByRole("region", { name: "Selection" });
  const previewed = page.waitForResponse((r) => r.url().endsWith("/api/v1/tasks/bulk/preview"));
  await bar.getByRole("button", { name: "Preview" }).click();
  expect((await previewed).status()).toBe(200);
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText(`${count} selected. ${count} will change.`)).toBeVisible();
  const written = page.waitForResponse((r) => r.url().endsWith("/api/v1/tasks/bulk"));
  await dialog.getByRole("button", { name: "Confirm" }).click();
  expect((await written).status()).toBe(200);
  await expect(dialog).toBeHidden();
  await expect(page.getByText(`${count} of ${count} selected tasks changed.`)).toBeVisible();
}

// DEC-52.12: the production CSP refuses inline <style>. The page reports no violation.
function watchCsp(page: Page): string[] {
  const violations: string[] = [];
  page.on("console", (message) => {
    if (/Content Security Policy|Refused to apply inline style/i.test(message.text())) {
      violations.push(message.text());
    }
  });
  return violations;
}

test("BK-01, BK-02, DEC-52.6, ON-03: select mode on the project board removes a person", async ({ page }) => {
  const stamp = `Bulk ${Date.now().toString(36)}`;
  const violations = watchCsp(page);
  await signIn(page, USERS.contributor);
  const project = await newProject(page, `${stamp} project`);
  const platform = await teamId(page, "Platform");
  const tasks = await newTasks(page, project.id, platform, [`${stamp} one`, `${stamp} two`], true);
  await page.goto(`/projects/${project.id}`);
  for (const task of tasks) {
    await expect(card(column(page, "To Do"), task.title)).toContainText("Assignees: contributor");
  }
  await selectTasks(page, tasks);
  const bar = page.getByRole("region", { name: "Selection" });
  await bar.getByLabel("Person to remove").selectOption({ label: "contributor" });
  await expect(bar.getByLabel("Person to add")).toHaveValue("");
  await previewAndConfirm(page, 2);
  for (const task of tasks) {
    const shown = card(column(page, "To Do"), task.title);
    await expect(shown).toContainText("Unassigned");
    await expect(shown.getByText("Needs an active assignee")).toBeVisible();
  }
  await expect(bar.getByText("0 selected", { exact: true })).toBeVisible();
  expect(violations).toEqual([]);
});

test("BK-01, DEC-52.8: select mode on the team board changes the team", async ({ page }) => {
  const stamp = `Bulk ${Date.now().toString(36)}`;
  const violations = watchCsp(page);
  await signIn(page, USERS.contributor);
  const project = await newProject(page, `${stamp} project`);
  const platform = await teamId(page, "Platform");
  const tasks = await newTasks(page, project.id, platform, [`${stamp} red`, `${stamp} blue`]);
  await page.getByRole("link", { name: TEAM_BOARDS, exact: true }).click();
  await page.getByRole("link", { name: "Platform", exact: true }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Platform team board" })).toBeVisible();
  await page.getByRole("button", { name: "Show filters" }).click();
  await page.getByLabel("Title or ID").fill(stamp);
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(card(column(page, "To Do"), tasks[1].title)).toBeVisible();
  await selectTasks(page, tasks);
  const bar = page.getByRole("region", { name: "Selection" });
  await bar.getByLabel("Action").selectOption({ label: "Change team" });
  await bar.getByLabel("New team").selectOption({ label: "Data" });
  await previewAndConfirm(page, 2);
  for (const task of tasks) {
    await expect(card(column(page, "To Do"), task.title)).toHaveCount(0);
  }
  await page.goto(`/projects/${project.id}`);
  for (const task of tasks) {
    await expect(card(column(page, "To Do"), task.title)).toContainText("Team: Data");
  }
  expect(violations).toEqual([]);
});

test("DEC-41.1, BK-02: the retirement checklist moves the outstanding tasks and retires the team", async ({ page }) => {
  const stamp = `Retire ${Date.now().toString(36)}`;
  const violations = watchCsp(page);
  await signIn(page, USERS.admin);
  const team = await api(page, "POST", "/api/v1/teams", { name: stamp });
  const project = await newProject(page, `${stamp} project`);
  const tasks = await newTasks(page, project.id, team.id, [`${stamp} a`, `${stamp} b`, `${stamp} c`]);
  await page.goto(`/admin/teams/${team.id}`);
  await expect(page.getByRole("heading", { name: `Team ${stamp}` })).toBeVisible();
  await page.getByRole("button", { name: "Open the retirement checklist" }).click();
  await expect(page.getByText("3 outstanding tasks. 0 selected.")).toBeVisible();

  await test.step("a retirement with outstanding work shows the conflict", async () => {
    await page.getByRole("button", { name: "Retire team" }).click();
    await expect(page.getByRole("alert")).toHaveText(
      "The team has open tasks. Finish them before you retire the team.",
    );
  });

  await test.step("move two, then the last one", async () => {
    for (const task of tasks.slice(0, 2)) {
      await page.getByRole("checkbox", { name: `Select ${task.display_id}` }).check();
    }
    await page.getByLabel("Move to team").selectOption({ label: "Data" });
    await page.getByRole("button", { name: "Preview move" }).click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByText("2 selected. 2 will change.")).toBeVisible();
    await dialog.getByRole("button", { name: "Confirm" }).click();
    await expect(page.getByText("2 of 2 tasks moved.")).toBeVisible();
    await expect(page.getByText("1 outstanding task. 0 selected.")).toBeVisible();
    await page.getByRole("checkbox", { name: `Select ${tasks[2].display_id}` }).check();
    await page.getByLabel("Move to team").selectOption({ label: "Data" });
    await page.getByRole("button", { name: "Preview move" }).click();
    await page.getByRole("dialog").getByRole("button", { name: "Confirm" }).click();
    await expect(page.getByText("No outstanding tasks.")).toBeVisible();
  });

  await test.step("retire the team", async () => {
    await page.getByRole("button", { name: "Retire team" }).click();
    await expect(page.getByText(`Team ${stamp} is retired.`)).toBeVisible();
    await expect(page.getByRole("heading", { name: `Team ${stamp} (retired)` })).toBeVisible();
  });
  expect(violations).toEqual([]);
});
