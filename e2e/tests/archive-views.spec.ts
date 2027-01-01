// Packet 167 (I4-13, spec 147 section e): the archived task list with its restore control, the
// board of an archived project, the project page counts by scope, and the "Include archived"
// switch of search and My tasks, in a real browser with the axe scan of each screen. AT-121
// (archived view, My tasks, search), AT-25.9, AT-25.10, DEC-62.5, DEC-62.6, DEC-62.7. Each test
// builds its own project.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

async function archiveTask(page: Page, taskId: string): Promise<void> {
  const task = await api(page, "GET", `/api/v1/tasks/${taskId}`);
  await api(page, "POST", `/api/v1/tasks/${taskId}/archive`, undefined, Number(task.scope_revision));
}

async function archiveProject(page: Page, projectId: string): Promise<void> {
  const project = await api(page, "GET", `/api/v1/projects/${projectId}`);
  await api(page, "POST", `/api/v1/projects/${projectId}/archive`, undefined, Number(project.revision));
}

// AT-121.12, AT-121.13, AT-121.65, AT-25.9, AT-25.10: the archived view and the archived project
test("AT-121: the archived task list, its restore control and the archived project", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const [kept, gone, open] = [`Kept archived ${word}`, `Restored ${word}`, `Open ${word}`];
  const project = await seedProject(page, `Archive views ${word}`, { todo: [open, gone], done: [kept] });
  await archiveTask(page, project.tasks[kept].id);
  await archiveTask(page, project.tasks[gone].id);

  await test.step("the project list shows the archived tasks with labels and Restore", async () => {
    await page.goto(`/projects/${project.id}/overview`);
    await page.getByRole("link", { name: "Archived tasks" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Archived tasks" })).toBeVisible();
    const row = page.getByRole("row").filter({ hasText: gone });
    await expect(row.getByText("Archived", { exact: true })).toBeVisible();
    await expect(page.getByRole("row").filter({ hasText: open })).toHaveCount(0);
    await scan(page, "archived task list");
    await row.getByRole("button", { name: `Restore ${project.tasks[gone].display_id}` }).click();
    await expect(page.getByText(`${project.tasks[gone].display_id} restored.`)).toBeVisible();
    await expect(page.getByRole("row").filter({ hasText: gone })).toHaveCount(0);
    await expect(page.getByRole("row").filter({ hasText: kept })).toBeVisible();
  });

  await archiveProject(page, project.id);

  await test.step("the board of the archived project shows the notice and no card", async () => {
    await page.goto(`/projects/${project.id}`);
    await expect(page.getByText("Project archived. Its tasks are not on the board.")).toBeVisible();
    await expect(page.getByRole("link", { name: open })).toHaveCount(0);
    await scan(page, "archived project board");
    await page.getByRole("link", { name: "Open the project page" }).click();
    await expect(page).toHaveURL(new RegExp(`/projects/${project.id}/overview$`));
  });

  await test.step("the project page counts follow the scope choice", async () => {
    await expect(page.getByText("Project archived", { exact: true })).toBeVisible();
    const counts = page.getByRole("table", { name: "Task counts" });
    await expect(counts.getByRole("cell")).toHaveText(["0", "0", "0", "0"]);
    await page.getByLabel("Archive scope").selectOption("include_archived");
    await expect(counts.getByRole("cell")).toHaveText(["2", "0", "0", "1"]);
    await scan(page, "project page counts by scope");
  });

  await test.step("the archived list now labels the project", async () => {
    await page.goto(`/projects/${project.id}/archived`);
    const row = page.getByRole("row").filter({ hasText: open });
    await expect(row.getByText("Project archived", { exact: true })).toBeVisible();
    await expect(row.getByText("Restore the project")).toBeVisible();
  });
  await context.close();
});

// AT-121.28, AT-121.40 (DEC-62.5, AC-29 rule 10): the switch of search and My tasks
test("AT-121: Include archived in search and My tasks", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const title = `Switch ${word}`;
  const project = await seedProject(page, `Switch project ${word}`, {});
  const me = await api(page, "GET", "/api/v1/me");
  const teams = (await api(page, "GET", "/api/v1/teams?limit=200")) as { items?: { id: string; name: string }[] };
  const platform = (teams.items ?? []).find((team) => team.name === "Platform");
  const created = await api(page, "POST", "/api/v1/tasks", {
    title,
    team_id: platform?.id,
    project_id: project.id,
    assignee_ids: [me.id],
  });
  await archiveTask(page, String(created.id));

  await test.step("search finds the task only with Include archived", async () => {
    await page.goto("/projects");
    await page.getByRole("searchbox", { name: "Search projects and tasks" }).fill(title);
    await page.getByRole("searchbox", { name: "Search projects and tasks" }).press("Enter");
    await expect(page.getByText("No projects or tasks match.")).toBeVisible();
    await page.getByRole("checkbox", { name: "Include archived" }).check();
    await expect(page.getByRole("link", { name: title })).toBeVisible();
    expect(new URL(page.url()).search).toBe("?archive_scope=include_archived");
    expect(page.url()).not.toContain(word);
    await scan(page, "search with Include archived");
  });

  await test.step("My tasks shows the task only with Include archived", async () => {
    await page.goto("/my-tasks");
    await expect(page.getByRole("heading", { level: 2, name: "My tasks" })).toBeVisible();
    await expect(page.getByRole("link", { name: title })).toHaveCount(0);
    await page.getByRole("checkbox", { name: "Include archived" }).check();
    await expect(page.getByRole("link", { name: title })).toBeVisible();
    expect(new URL(page.url()).search).toBe("?archive_scope=include_archived");
    await scan(page, "My tasks with Include archived");
  });
  await context.close();
});
