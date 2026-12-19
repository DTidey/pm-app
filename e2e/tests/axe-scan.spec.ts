// Packet 063: axe-core scans of the Increment 2 screens (WCAG 2.2 A and AA), as the Contributor
// user: the project list, the project form, the board at 1280 and at 375 CSS pixels, the task
// page, My tasks, search and the inbox. Each test builds its own project, so a screen has data.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { PHONE, type Project, WIDE, api, openBoard, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS, card, column, escapeRegExp, openJson } from "./support";

async function setUp(page: Page): Promise<{ project: Project; word: string }> {
  const word = stamp();
  const project = await seedProject(page, `Scan check ${word}`, {
    todo: [`Agree list ${word}`, `Style guide ${word}`],
    in_progress: [`Templates ${word}`],
    blocked: [`Archive ${word}`],
  });
  // The contributor is an assignee of one task, so My tasks has a row.
  const me = await openJson<{ id: string }>(page, "/api/v1/me");
  await api(page, "POST", `/api/v1/tasks/${project.tasks[`Agree list ${word}`].id}/assignees`, { user_id: me.id });
  return { project, word };
}

test.describe("axe-core scans, WCAG 2.2 A and AA (packet 063)", () => {
  test("the project list and the project form", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project } = await setUp(b.page);
    await b.page.goto("/projects");
    await expect(b.page.getByRole("link", { name: project.name, exact: true })).toBeVisible();
    await scan(b.page, "project list");
    await b.page.getByRole("button", { name: "Create project" }).click();
    await expect(b.page.getByRole("form", { name: "Create project" })).toBeVisible();
    await scan(b.page, "project form");
    await b.context.close();
  });

  test("the board at 1280 and at 375 CSS pixels", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor, WIDE);
    const { project, word } = await setUp(b.page);
    await openBoard(b.page, project);
    await expect(card(column(b.page, "Blocked"), `Archive ${word}`)).toBeVisible();
    await scan(b.page, "board 1280 px");
    await b.page.setViewportSize(PHONE);
    await expect(b.page.getByLabel("Column", { exact: true })).toBeVisible();
    await scan(b.page, "board 375 px");
    await b.context.close();
  });

  test("the task page", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, word } = await setUp(b.page);
    await b.page.goto(`/tasks/${project.tasks[`Agree list ${word}`].id}`);
    await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(`Agree list ${word}`)} \\(`) })).toBeVisible();
    await expect(b.page.getByRole("heading", { name: "Activity" })).toBeVisible();
    await scan(b.page, "task page");
    await b.context.close();
  });

  test("My tasks", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { word } = await setUp(b.page);
    await b.page.goto("/my-tasks");
    await expect(b.page.getByRole("link", { name: `Agree list ${word}` })).toBeVisible();
    await scan(b.page, "My tasks");
    await b.context.close();
  });

  test("search", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { word } = await setUp(b.page);
    await b.page.getByRole("searchbox", { name: "Search projects and tasks" }).fill(word);
    await b.page.getByRole("button", { name: "Search", exact: true }).click();
    await expect(b.page.getByRole("link", { name: `Agree list ${word}` })).toBeVisible();
    await scan(b.page, "search");
    await b.context.close();
  });

  test("the inbox, with a new assignment notification", async ({ browser }) => {
    // A notification needs another actor: the owner assigns a new task to the Contributor user.
    const a = await signedInPage(browser, USERS.owner);
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const title = `Inbox scan ${word}`;
    const project = await seedProject(a.page, `Inbox check ${word}`, { todo: [title] });
    const contributor = await openJson<{ id: string }>(b.page, "/api/v1/me");
    await api(a.page, "POST", `/api/v1/tasks/${project.tasks[title].id}/assignees`, { user_id: contributor.id });
    await b.page.goto("/inbox");
    await expect(b.page.getByRole("heading", { level: 2, name: "Inbox" })).toBeVisible();
    const item = b.page.getByRole("listitem").filter({ hasText: title });
    await expect(item).toContainText(`${USERS.owner.username} assigned you to ${project.tasks[title].display_id}`);
    await expect(item.getByRole("link", { name: title })).toBeVisible();
    await scan(b.page, "inbox");
    await a.context.close();
    await b.context.close();
  });
});
