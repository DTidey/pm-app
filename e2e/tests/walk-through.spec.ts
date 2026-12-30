// Packet 015 AC8: the README "Demo walk-through" (DEC-36 slice) in a real browser.
// Packet 019 AC20: the README "Task detail" steps: the task page, an edit and an assignee.
// Packet 024 AC16: the landing page is My tasks, and the board filters work in a real browser.
import { expect, test } from "@playwright/test";

import {
  CREATE_PROJECT,
  CREATE_TASK,
  MY_TASKS,
  type Named,
  PROJECTS,
  USERS,
  card,
  column,
  escapeRegExp,
  openJson,
  signIn,
} from "./support";

test("contributor creates a project and a task, moves the task, and a reload keeps the state", async ({
  page,
}) => {
  const stamp = Date.now();
  const projectName = `Smoke project ${stamp}`;
  const taskTitle = `Smoke task ${stamp}`;
  const editedTitle = `Smoke task ${stamp} edited`;

  await test.step("sign in as contributor: My tasks, then the project list", async () => {
    await signIn(page, USERS.contributor);
    await expect(page.getByRole("heading", { name: MY_TASKS })).toBeVisible();
    await page.getByRole("link", { name: PROJECTS, exact: true }).click();
    await expect(page.getByRole("heading", { name: "Projects" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Website relaunch" })).toBeVisible();
  });

  await test.step("Create project: the new project is in the list", async () => {
    await page.getByRole("button", { name: CREATE_PROJECT }).click();
    const form = page.getByRole("form", { name: CREATE_PROJECT });
    await form.getByLabel("Name").fill(projectName);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(page.getByRole("status")).toContainText(`created: ${projectName}`);
    await expect(page.getByRole("link", { name: projectName })).toBeVisible();
  });

  await test.step("open the board of the new project", async () => {
    await page.getByRole("link", { name: projectName }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]{36}$/);
    const heading = new RegExp(`^${escapeRegExp(projectName)} \\(`);
    await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
    await expect(column(page, "To Do")).toContainText("No tasks.");
  });

  await test.step("Create task with the responsible team Platform: the card is in To Do", async () => {
    await page.getByRole("button", { name: CREATE_TASK }).click();
    const form = page.getByRole("form", { name: CREATE_TASK });
    await form.getByLabel("Title").fill(taskTitle);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(page.getByRole("status")).toContainText("created.");
    await expect(card(column(page, "To Do"), taskTitle)).toContainText("Team: Platform");
  });

  await test.step("Move to Blocked: the card moves to Blocked", async () => {
    const moveTo = card(column(page, "To Do"), taskTitle).getByRole("group", {
      name: /^Move .+ to$/,
    });
    await moveTo.getByRole("button", { name: "Blocked" }).click();
    await expect(card(column(page, "Blocked"), taskTitle)).toBeVisible();
    await expect(column(page, "To Do")).toContainText("No tasks.");
  });

  await test.step("packet 019: the card is unassigned, and its title opens the task page", async () => {
    const blocked = card(column(page, "Blocked"), taskTitle);
    await expect(blocked).toContainText("Unassigned");
    await blocked.getByRole("link", { name: taskTitle }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    const heading = new RegExp(`^${escapeRegExp(taskTitle)} \\(T-\\d+\\)$`);
    await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Activity" })).toBeVisible();
    await expect(page.getByText(/Moved the task from To Do to Blocked\./)).toBeVisible();
  });

  await test.step("packet 019: Edit and Save change the title, and the activity shows the edit", async () => {
    await page.getByRole("button", { name: "Edit" }).click();
    const form = page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Title").fill(editedTitle);
    await form.getByRole("button", { name: "Save" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Saved." })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(editedTitle)} `) })).toBeVisible();
    await expect(page.getByText(/Changed the title\./)).toBeVisible();
  });

  await test.step("packet 019: Add assignee, then Back to board shows the assignee on the card", async () => {
    await page.getByLabel("Add assignee").selectOption({ label: USERS.contributor.username });
    await page.getByRole("button", { name: "Add", exact: true }).click();
    await expect(page.getByRole("status").filter({ hasText: "added." })).toBeVisible();
    await expect(page.getByText(/Added contributor as an assignee\./)).toBeVisible();
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]{36}$/);
    await expect(card(column(page, "Blocked"), editedTitle)).toContainText(
      `Assignees: ${USERS.contributor.username}`,
    );
  });

  await test.step("packet 024: the filters Me and Unassigned, and the address keeps the mode", async () => {
    await page.getByRole("button", { name: "Show filters" }).click();
    await page.getByLabel("Assigned to").selectOption({ label: "Me" });
    await expect(page).toHaveURL(/\?assignment=me$/);
    await expect(card(column(page, "Blocked"), editedTitle)).toBeVisible();
    await page.getByLabel("Assigned to").selectOption({ label: "Unassigned" });
    await expect(column(page, "Blocked")).toContainText("No tasks match the filters.");
    await expect(page.getByText("Filters: unassigned.")).toBeVisible();
  });

  await test.step("packet 024: a text filter comes back after the task page, never in the address", async () => {
    await page.getByLabel("Assigned to").selectOption({ label: "Anyone" });
    await page.getByLabel("Title or ID").fill("edited");
    await page.getByRole("button", { name: "Apply" }).click();
    await expect(page.getByText('Filters: title or ID contains "edited".')).toBeVisible();
    await expect(card(column(page, "Blocked"), editedTitle)).toBeVisible();
    expect(new URL(page.url()).search).toBe("");
    await card(column(page, "Blocked"), editedTitle).getByRole("link", { name: editedTitle }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    await page.goBack();
    await expect(page.getByText('Filters: title or ID contains "edited".')).toBeVisible();
    await page.getByRole("button", { name: "Clear filters" }).click();
    await expect(page.getByText("No filters.")).toBeVisible();
  });

  await test.step("packet 024: My tasks lists the assigned task with a link", async () => {
    await page.getByRole("link", { name: MY_TASKS, exact: true }).click();
    await expect(page.getByRole("heading", { name: MY_TASKS })).toBeVisible();
    await expect(page.getByRole("link", { name: editedTitle })).toBeVisible();
    await page.getByRole("link", { name: editedTitle }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]{36}$/);
  });

  await test.step("reload: the board shows the same state", async () => {
    await page.reload();
    await expect(page.getByRole("region", { name: "Blocked (1)" })).toBeVisible();
    await expect(card(column(page, "Blocked"), editedTitle)).toContainText("Team: Platform");
    await expect(page.getByRole("region", { name: "To Do (0)" })).toContainText("No tasks.");
  });
});

test("viewer gets no Create project, no board link and no Move to, and a board address shows the access message", async ({
  page,
}) => {
  await test.step("sign in as viewer: the list without Create project and board links", async () => {
    await signIn(page, USERS.viewer);
    await expect(page.getByRole("row", { name: /Website relaunch/ })).toBeVisible();
    await expect(page.getByRole("button", { name: CREATE_PROJECT })).toHaveCount(0);
    // Packet 152 (spec 147 section a, AT-38): the name links a viewer to the project page only.
    await expect(page.getByRole("link", { name: "Website relaunch" })).toHaveAttribute("href", /\/overview$/);
  });

  await test.step("a board address shows the access message, with no Create task and no Move to", async () => {
    const projects = await openJson<{ items: Named[] }>(page, "/api/v1/projects");
    const project = projects.items.find((item) => item.name === "Website relaunch");
    expect(project).toBeDefined();
    await page.goto(`/projects/${project?.id}`);
    await expect(page.getByRole("alert")).toHaveText("You do not have access to this board.");
    await expect(page.getByRole("button", { name: CREATE_TASK })).toHaveCount(0);
    await expect(page.getByRole("group", { name: /^Move / })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Blocked" })).toHaveCount(0);
  });
});
