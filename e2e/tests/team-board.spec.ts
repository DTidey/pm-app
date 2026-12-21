// Packet 076 AC12: the team board screen in a real browser (spec 065, build packet I3-02).
// AT-04 and AT-06: project and operational work together on the team board of Platform.
// AT-09 (status part): Move to on the team board, and one task record on both boards.
// AT-10 (team board part): a team change takes the card from the old team board to the new one,
// with the same task ID and project. KX-06: create from the team board.
// AT-41: a Portfolio viewer gets the answer of a missing team board.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import {
  CREATE_PROJECT,
  CREATE_TASK,
  type Named,
  PROJECTS,
  TEAM_BOARDS,
  USERS,
  card,
  column,
  escapeRegExp,
  openJson,
  signIn,
} from "./support";

async function teamId(page: Page, name: string): Promise<string> {
  const teams = await openJson<{ items: Named[] }>(page, "/api/v1/teams?limit=200");
  const team = teams.items.find((item) => item.name === name);
  expect(team, name).toBeDefined();
  return team?.id ?? "";
}

async function createTask(page: Page, title: string, origin: string): Promise<void> {
  await page.getByRole("button", { name: CREATE_TASK }).click();
  const form = page.getByRole("form", { name: CREATE_TASK });
  await form.getByLabel("Title").fill(title);
  // KX-06: the team of the board is preselected.
  await expect(form.getByLabel("Responsible team")).toHaveValue(await teamId(page, "Platform"));
  await form.getByLabel("Project or Operational").selectOption(origin);
  await expect(form.getByRole("heading", { name: "Before you save" })).toBeVisible();
  await form.getByRole("button", { name: "Create", exact: true }).click();
  await expect(page.getByRole("status").filter({ hasText: "created." })).toBeVisible();
}

function cardTitles(page: Page, label: string) {
  return column(page, label).getByRole("listitem").getByRole("link");
}

test("AT-04, AT-06, AT-09, AT-10: contributor works on the Platform and Data team boards", async ({
  page,
  browser,
}) => {
  const stamp = Date.now();
  // The project name holds no task title, so the AT-108 leak checks stay exact.
  const projectName = `Squad project ${stamp}`;
  const operationalTitle = `Team op ${stamp}`;
  const projectTitle = `Team proj ${stamp}`;
  let projectId = "";

  await test.step("sign in as contributor and create an organisation project", async () => {
    await signIn(page, USERS.contributor);
    await page.getByRole("link", { name: PROJECTS, exact: true }).click();
    await page.getByRole("button", { name: CREATE_PROJECT }).click();
    const form = page.getByRole("form", { name: CREATE_PROJECT });
    await form.getByLabel("Name").fill(projectName);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(page.getByRole("link", { name: projectName })).toBeVisible();
    const projects = await openJson<{ items: Named[] }>(page, "/api/v1/projects?limit=200");
    projectId = projects.items.find((item) => item.name === projectName)?.id ?? "";
    expect(projectId).not.toBe("");
  });

  await test.step("the Team boards link lists Platform, and Platform opens its team board", async () => {
    await page.getByRole("link", { name: TEAM_BOARDS, exact: true }).click();
    await expect(page.getByRole("heading", { name: "Team boards" })).toBeVisible();
    await page.getByRole("link", { name: "Platform", exact: true }).click();
    await expect(page).toHaveURL(/\/teams\/[0-9a-f-]{36}$/);
    await expect(page.getByRole("heading", { level: 2, name: "Platform team board" })).toBeVisible();
    await scan(page, "team board 1280 px");
  });

  await test.step("a text filter keeps the cards of this run in view", async () => {
    await page.getByRole("button", { name: "Show filters" }).click();
    await page.getByLabel("Title or ID").fill(String(stamp));
    await page.getByRole("button", { name: "Apply" }).click();
    await expect(page.getByText(`Filters: title or ID contains "${stamp}".`)).toBeVisible();
    expect(new URL(page.url()).search).toBe("");
  });

  await test.step("KX-06: create an operational task and a project task from the team board", async () => {
    await createTask(page, operationalTitle, "operational");
    await expect(card(column(page, "To Do"), operationalTitle)).toContainText("Operational");
    await createTask(page, projectTitle, projectId);
    await expect(card(column(page, "To Do"), projectTitle)).toContainText(`Project: ${projectName}`);
  });

  await test.step("AT-04, AT-06: both cards are on the team board with the team name", async () => {
    await expect(card(column(page, "To Do"), operationalTitle)).toContainText("Team: Platform");
    await expect(card(column(page, "To Do"), projectTitle)).toContainText("Team: Platform");
  });

  await test.step("KX-03: the project filter excludes operational work and says so", async () => {
    await page.getByRole("checkbox", { name: new RegExp(`^${escapeRegExp(projectName)} \\(P-\\d+\\)$`) }).check();
    await expect(page).toHaveURL(new RegExp(`\\?project=${projectId}$`));
    await expect(page.getByText(/A project filter shows project work only\./)).toBeVisible();
    await expect(card(column(page, "To Do"), projectTitle)).toBeVisible();
    await expect(card(column(page, "To Do"), operationalTitle)).toHaveCount(0);
    await page.getByRole("checkbox", { name: new RegExp(`^${escapeRegExp(projectName)} `) }).uncheck();
    await page.getByLabel("Origin").selectOption({ label: "Operational work" });
    await expect(page).toHaveURL(/\?origin=operational$/);
    await expect(card(column(page, "To Do"), operationalTitle)).toBeVisible();
    await expect(card(column(page, "To Do"), projectTitle)).toHaveCount(0);
    await page.getByLabel("Origin").selectOption({ label: "Project and operational work" });
    await expect(card(column(page, "To Do"), projectTitle)).toBeVisible();
  });

  await test.step("KX-11: Sort by title, both directions, in the page address", async () => {
    await page.getByLabel("Sort by").selectOption({ label: "Title" });
    await expect(page).toHaveURL(/\?sort=title&dir=asc$/);
    await expect(cardTitles(page, "To Do")).toHaveText([operationalTitle, projectTitle]);
    await page.getByLabel("Direction").selectOption({ label: "Descending" });
    await expect(page).toHaveURL(/\?sort=title&dir=desc$/);
    await expect(cardTitles(page, "To Do")).toHaveText([projectTitle, operationalTitle]);
  });

  await test.step("AT-09: Move to changes the status of the task on the team board", async () => {
    const moveTo = card(column(page, "To Do"), operationalTitle).getByRole("group", { name: /^Move .+ to$/ });
    await moveTo.getByRole("button", { name: "In Progress" }).click();
    await expect(page.getByRole("status").filter({ hasText: "moved to In Progress." })).toBeVisible();
    await expect(card(column(page, "In Progress"), operationalTitle)).toBeVisible();
  });

  await test.step("KX-07: Back to board returns to the team board with its sort and text", async () => {
    await card(column(page, "In Progress"), operationalTitle).getByRole("link", { name: operationalTitle }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    await expect(page.getByText("Operational", { exact: true })).toBeVisible();
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(page).toHaveURL(/\/teams\/[0-9a-f-]{36}\?sort=title&dir=desc$/);
    await expect(page.getByText(`Filters: title or ID contains "${stamp}".`)).toBeVisible();
    await expect(card(column(page, "In Progress"), operationalTitle)).toBeVisible();
  });

  await test.step("AT-09: a status change on the project board shows on the team board", async () => {
    await page.goto(`/projects/${projectId}`);
    // The project board is live. Its load after "subscribed" holds the controls, and a click then
    // does nothing (packet 029). So the step waits for Live, and it clicks again while the card
    // has not moved.
    await expect(page.getByText("Live", { exact: true })).toBeVisible();
    const moveTo = card(column(page, "To Do"), projectTitle).getByRole("group", { name: /^Move .+ to$/ });
    const blocked = moveTo.getByRole("button", { name: "Blocked" });
    await expect(async () => {
      if ((await card(column(page, "Blocked"), projectTitle).count()) === 0) {
        await blocked.click({ timeout: 2_000 });
      }
      await expect(card(column(page, "Blocked"), projectTitle)).toBeVisible({ timeout: 3_000 });
    }).toPass();
    await page.goBack();
    await expect(page).toHaveURL(/\/teams\/[0-9a-f-]{36}\?sort=title&dir=desc$/);
    await page.getByRole("button", { name: "Show filters" }).click();
    await page.getByLabel("Title or ID").fill(String(stamp));
    await page.getByRole("button", { name: "Apply" }).click();
    await expect(card(column(page, "Blocked"), projectTitle)).toContainText(`Project: ${projectName}`);
  });

  await test.step("AT-10: a team change moves the card from the Platform board to the Data board", async () => {
    await card(column(page, "Blocked"), projectTitle).getByRole("link", { name: projectTitle }).click();
    const heading = page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(projectTitle)} \\(T-\\d+\\)$`) });
    await expect(heading).toBeVisible();
    const displayId = /\((T-\d+)\)$/.exec((await heading.textContent()) ?? "")?.[1] ?? "";
    expect(displayId).not.toBe("");
    await page.getByRole("button", { name: "Edit" }).click();
    const form = page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Responsible team").selectOption({ label: "Data" });
    await form.getByRole("button", { name: "Save" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Saved." })).toBeVisible();
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Platform team board" })).toBeVisible();
    await expect(page.getByText(`Filters: title or ID contains "${stamp}".`)).toBeVisible();
    await expect(card(column(page, "In Progress"), operationalTitle)).toBeVisible();
    // Round 2: the moved task is absent from the whole Platform board, not only from Blocked.
    await expect(page.getByRole("link", { name: projectTitle })).toHaveCount(0);
    // contributor is no member of Data. An administrator opens every team board (AC-18).
    const context = await browser.newContext();
    const admin = await context.newPage();
    await signIn(admin, USERS.admin);
    await admin.getByRole("link", { name: TEAM_BOARDS, exact: true }).click();
    await admin.getByRole("link", { name: "Data", exact: true }).click();
    await expect(admin.getByRole("heading", { level: 2, name: "Data team board" })).toBeVisible();
    await admin.getByRole("button", { name: "Show filters" }).click();
    await admin.getByLabel("Title or ID").fill(String(stamp));
    await admin.getByRole("button", { name: "Apply" }).click();
    const moved = card(column(admin, "Blocked"), projectTitle);
    await expect(moved).toContainText(displayId);
    await expect(moved).toContainText(`Project: ${projectName}`);
    await expect(moved).toContainText("Team: Data");
    // AT-04: the Data board holds no work of Platform. The operational Platform task is absent.
    await expect(admin.getByRole("link", { name: operationalTitle })).toHaveCount(0);
    await context.close();
  });

  await test.step("KX-09: a phone shows the column selector and one column", async () => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.getByLabel("Column", { exact: true }).selectOption({ label: "In Progress (1)" });
    await expect(card(column(page, "In Progress"), operationalTitle)).toBeVisible();
    await expect(column(page, "Blocked")).toHaveCount(0);
    await scan(page, "team board 375 px");
  });
});

// AT-41 (AC-04, DEC-32.1): contributor is a member of the retired team Legacy. That membership
// opens no board, so the address gives the same message as for a viewer.
test("AT-41: a member of a retired team gets the missing-board message", async ({ page }) => {
  await signIn(page, USERS.contributor);
  await page.getByRole("link", { name: TEAM_BOARDS, exact: true }).click();
  await expect(page.getByRole("link", { name: "Platform", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Legacy" })).toHaveCount(0);
  // The fixture team ID of Legacy (api/src/pm/operator/access_fixture.py). contributor cannot list it.
  await page.goto("/teams/019ae4c0-0000-7000-8000-000000000103");
  await expect(page.getByRole("alert")).toHaveText("This team board was not found.");
  await expect(page.getByRole("button", { name: CREATE_TASK })).toHaveCount(0);
});

test("AT-41: a Portfolio viewer gets no Team boards link and a missing-board message", async ({ page }) => {
  await signIn(page, USERS.viewer);
  await expect(page.getByRole("link", { name: TEAM_BOARDS })).toHaveCount(0);
  const platform = await teamId(page, "Platform");
  await page.goto(`/teams/${platform}`);
  await expect(page.getByRole("alert")).toHaveText("This team board was not found.");
  await expect(page.getByRole("button", { name: CREATE_TASK })).toHaveCount(0);
  await expect(page.getByRole("region", { name: /^To Do / })).toHaveCount(0);
});
