// Packet 082: the comment journey of the task page on the throwaway stack (spec 065 section b).
// AT-08 (add, own edit, no edit of another person's comment, hide with the record kept), AT-29
// (the placeholder for ordinary readers, the retained body and the moderation actor and time for
// administrators), AT-09 comment part (one discussion through the project board and the team
// board), AT-31 comment journey (DEC-47.7: keyboard, simple pointer and the narrow screen) and
// CO-01 (a Portfolio viewer reads no discussion). A second reader sees the hide and the unhide
// live, with no reload. The e2e stack runs deploy step 2 (`PM_COMMENTS_ENABLED=true`).
import { type Browser, type Page, expect, test } from "@playwright/test";

import { USERS, type SyntheticUser, card, column, openJson, signIn } from "./support";

// A new project of this run, so the case changes no data that another case reads.
const RUN = Date.now().toString(36);
const PROJECT = `Comments ${RUN}`;
const TASK = `Discussed task ${RUN}`;
const FIRST = "First words of the contributor";
const EDITED = "Better words of the contributor";
const PLACEHOLDER = "An administrator hid this comment.";

interface Created {
  id: string;
  team_id?: string;
}

// One API write in the page, with the CSRF token of the session and no user-action marker.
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

// The status of one API read in the page, with the token of the session.
async function readStatus(page: Page, path: string): Promise<number> {
  return page.evaluate(async (target) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const response = await fetch(target, { cache: "no-store", headers: { "X-PM-CSRF-Token": me.csrf_token } });
    return response.status;
  }, path);
}

async function signedIn(browser: Browser, person: SyntheticUser, narrow = false): Promise<Page> {
  const context = await browser.newContext(narrow ? { viewport: { width: 375, height: 800 } } : {});
  const page = await context.newPage();
  await signIn(page, person);
  return page;
}

function discussion(page: Page) {
  return page.getByRole("region", { name: "Discussion" });
}

// The task page with its discussion loaded (after the `subscribed` of the task).
async function openTask(page: Page, taskId: string): Promise<void> {
  await page.goto(`/tasks/${taskId}`);
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${TASK} \\(T-\\d+\\)$`) })).toBeVisible();
  await expect(discussion(page).getByText("Loading the discussion.")).toHaveCount(0);
}

test.describe.configure({ mode: "serial" });

let taskId = "";
let projectId = "";
let teamId = "";

test("AT-08, AT-09, AT-29, AT-31: the comment journey of each role", async ({ browser }) => {
  const owner = await signedIn(browser, USERS.owner);
  const contributor = await signedIn(browser, USERS.contributor);
  const admin = await signedIn(browser, USERS.admin);
  const viewer = await signedIn(browser, USERS.viewer);

  await test.step("the owner creates an organisation project with one task", async () => {
    const project = await write(owner, "/api/v1/projects", { name: PROJECT, priority: "medium", visibility: "organisation" });
    projectId = String(project.id);
    const teams = await openJson<{ items: { id: string; name: string }[] }>(owner, "/api/v1/teams?limit=200");
    teamId = teams.items.find((team) => team.name === "Platform")?.id ?? "";
    expect(teamId, "the team Platform").not.toBe("");
    const created = (await write(owner, "/api/v1/tasks", { title: TASK, team_id: teamId, project_id: projectId })) as unknown as Created;
    taskId = created.id;
  });

  const section = discussion(contributor);
  await test.step("AT-08, AT-31: the contributor adds a comment with the keyboard from the project board", async () => {
    await contributor.goto(`/projects/${projectId}`);
    await card(column(contributor, "To Do"), TASK).getByRole("link", { name: TASK }).click();
    await expect(section.getByText("No comments yet.")).toBeVisible();
    const box = section.getByRole("textbox", { name: "Add a comment" });
    await box.focus();
    await contributor.keyboard.type(FIRST);
    await expect(section.getByText(`${FIRST.length} of 10,000 characters`)).toBeVisible();
    await contributor.keyboard.press("Tab");
    await expect(section.getByRole("button", { name: "Add comment" })).toBeFocused();
    await contributor.keyboard.press("Enter");
    await expect(section.getByRole("status").filter({ hasText: "Comment added." })).toBeVisible();
    await expect(section.getByRole("listitem").filter({ hasText: FIRST })).toBeVisible();
    await expect(box).toHaveValue("");
    await expect(box).toBeFocused();
  });

  await test.step("AT-09: the owner opens the task from the team board and reads the same discussion", async () => {
    await owner.goto(`/teams/${teamId}`);
    await card(column(owner, "To Do"), TASK).getByRole("link", { name: TASK }).click();
    const item = discussion(owner).getByRole("listitem").filter({ hasText: FIRST });
    await expect(item).toBeVisible();
    await expect(item).toContainText("contributor");
    // AT-08: another ordinary user cannot edit the comment
    await expect(discussion(owner).getByRole("button", { name: /^Edit the comment/ })).toHaveCount(0);
  });

  await test.step("AT-08, AT-31: the author edits the comment with the keyboard", async () => {
    const edit = section.getByRole("button", { name: /^Edit the comment of contributor/ });
    await edit.focus();
    await contributor.keyboard.press("Enter");
    const box = section.getByRole("textbox", { name: "Edit comment" });
    await expect(box).toBeFocused();
    await box.fill(EDITED);
    await section.getByRole("button", { name: "Save comment" }).click();
    await expect(section.getByRole("status").filter({ hasText: "Comment saved." })).toBeVisible();
    const item = section.getByRole("listitem").filter({ hasText: EDITED });
    await expect(item.getByText("Edited", { exact: true })).toBeVisible();
    await expect(section.getByRole("button", { name: /^Edit the comment of contributor/ })).toBeFocused();
    // The open page of the owner refetches the comment with no reload
    await expect(discussion(owner).getByText(EDITED)).toBeVisible();
  });

  await test.step("AT-08, AT-29: the administrator hides the comment, and the record stays", async () => {
    await openTask(admin, taskId);
    const hide = discussion(admin).getByRole("button", { name: /^Hide the comment of contributor/ });
    await hide.click();
    await expect(discussion(admin).getByRole("status").filter({ hasText: "Comment hidden." })).toBeVisible();
    const item = discussion(admin).getByRole("listitem").filter({ hasText: EDITED });
    await expect(item.getByText("Hidden", { exact: true })).toBeVisible();
    await expect(item.getByText(/^Hidden by admin, /)).toBeVisible();
    await expect(discussion(admin).getByRole("button", { name: /^Unhide the comment of contributor/ })).toBeFocused();
  });

  await test.step("AT-29: both ordinary readers get the placeholder with no reload", async () => {
    for (const page of [contributor, owner]) {
      await expect(discussion(page).getByText(PLACEHOLDER)).toBeVisible();
      await expect(discussion(page)).not.toContainText(EDITED);
    }
    // The author cannot edit a hidden comment
    await expect(section.getByRole("button", { name: /^Edit the comment/ })).toHaveCount(0);
    const page = await openJson<{ items: { hidden: boolean; body: string | null; moderation: unknown }[] }>(
      contributor,
      `/api/v1/tasks/${taskId}/comments?limit=50`,
    );
    expect(page.items[0]).toMatchObject({ hidden: true, body: null, moderation: null });
    await contributor.reload();
    await expect(discussion(contributor).getByText(PLACEHOLDER)).toBeVisible();
    await expect(discussion(contributor)).not.toContainText(EDITED);
  });

  await test.step("the administrator unhides the comment, and the readers see it again", async () => {
    await discussion(admin).getByRole("button", { name: /^Unhide the comment of contributor/ }).click();
    await expect(discussion(admin).getByRole("status").filter({ hasText: "Comment unhidden." })).toBeVisible();
    await expect(discussion(admin).getByText(/^Last hidden by admin, /)).toBeVisible();
    for (const page of [contributor, owner]) {
      await expect(discussion(page).getByText(EDITED)).toBeVisible();
    }
  });

  await test.step("CO-01: a Portfolio viewer reads no discussion", async () => {
    await viewer.goto(`/tasks/${taskId}`);
    await expect(viewer.getByText("This task was not found.")).toBeVisible();
    await expect(viewer.getByRole("region", { name: "Discussion" })).toHaveCount(0);
    expect(await readStatus(viewer, `/api/v1/tasks/${taskId}/comments?limit=50`)).toBe(404);
  });

  for (const page of [owner, contributor, admin, viewer]) {
    await page.context().close();
  }
});

test("AT-31: the comment journey on a narrow screen", async ({ browser }) => {
  test.skip(taskId === "", "needs the task of the first case");
  const phone = await signedIn(browser, USERS.contributor, true);
  await openTask(phone, taskId);
  const section = discussion(phone);
  const box = section.getByRole("textbox", { name: "Add a comment" });
  await box.scrollIntoViewIfNeeded();
  await box.click();
  await phone.keyboard.type("Typed on a phone");
  await section.getByRole("button", { name: "Add comment" }).click();
  await expect(section.getByRole("status").filter({ hasText: "Comment added." })).toBeVisible();
  await expect(section.getByRole("listitem").filter({ hasText: "Typed on a phone" })).toBeVisible();
  // WCAG 1.4.10: the page does not scroll sideways at 375 px
  const wide = await phone.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  expect(wide, "the page scrolls sideways").toBe(false);
  await phone.context().close();
});

// Packet 123 (D-01, CO-01): the other direction of AT-09.7. The contributor adds a comment to a
// task opened from the Platform team board. The owner opens the same task from the project board
// and reads the same comment. Its own project and task, so it needs no data of the first case.
test("AT-09.8: a comment added from the team board shows on the task opened from the project board", async ({ browser }) => {
  const words = `Words from the team board ${RUN}`;
  const title = `Team board comment ${RUN}`;
  const owner = await signedIn(browser, USERS.owner);
  const contributor = await signedIn(browser, USERS.contributor);
  let ownProject = "";
  let platform = "";

  await test.step("the owner creates an organisation project with one Platform task", async () => {
    const project = await write(owner, "/api/v1/projects", { name: `Team comments ${RUN}`, priority: "medium", visibility: "organisation" });
    ownProject = String(project.id);
    const teams = await openJson<{ items: { id: string; name: string }[] }>(owner, "/api/v1/teams?limit=200");
    platform = teams.items.find((team) => team.name === "Platform")?.id ?? "";
    expect(platform, "the team Platform").not.toBe("");
    await write(owner, "/api/v1/tasks", { title, team_id: platform, project_id: ownProject });
  });

  await test.step("AT-09.8: the contributor adds a comment to the task opened from the team board", async () => {
    await contributor.goto(`/teams/${platform}`);
    await card(column(contributor, "To Do"), title).getByRole("link", { name: title }).click();
    const section = discussion(contributor);
    await expect(section.getByText("No comments yet.")).toBeVisible();
    await section.getByRole("textbox", { name: "Add a comment" }).fill(words);
    await section.getByRole("button", { name: "Add comment" }).click();
    await expect(section.getByRole("status").filter({ hasText: "Comment added." })).toBeVisible();
    await expect(section.getByRole("listitem").filter({ hasText: words })).toBeVisible();
  });

  await test.step("AT-09.8: the owner opens the task from the project board and reads the same comment", async () => {
    await owner.goto(`/projects/${ownProject}`);
    await card(column(owner, "To Do"), title).getByRole("link", { name: title }).click();
    await expect(owner.getByRole("heading", { level: 2, name: new RegExp(`^${title} \\(T-\\d+\\)$`) })).toBeVisible();
    const item = discussion(owner).getByRole("listitem").filter({ hasText: words });
    await expect(item).toBeVisible();
    await expect(item).toContainText("contributor");
    await expect(discussion(owner).getByRole("listitem")).toHaveCount(1);
  });

  for (const page of [owner, contributor]) {
    await page.context().close();
  }
});
