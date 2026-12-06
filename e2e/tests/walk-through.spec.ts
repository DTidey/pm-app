// Packet 015 AC8: the README "Demo walk-through" (DEC-36 slice) in a real browser.
import { expect, test } from "@playwright/test";

import {
  CREATE_PROJECT,
  CREATE_TASK,
  type Named,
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

  await test.step("sign in as contributor: the project list", async () => {
    await signIn(page, USERS.contributor);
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

  await test.step("reload: the board shows the same state", async () => {
    await page.reload();
    await expect(page.getByRole("region", { name: "Blocked (1)" })).toBeVisible();
    await expect(card(column(page, "Blocked"), taskTitle)).toContainText("Team: Platform");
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
    await expect(page.getByRole("link", { name: "Website relaunch" })).toHaveCount(0);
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
