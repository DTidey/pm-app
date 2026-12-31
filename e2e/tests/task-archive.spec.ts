// Packet 157 (I4-12a, spec 147 section e): the archive and restore control of the task page. The
// owner archives a task, which leaves the board and shows "Archived", then restores it, which
// returns it to the bottom of its column (AT-95.14). A Portfolio viewer gets no control (AT-38).
// Each test builds its own project.
import { expect, test } from "@playwright/test";

import { api, seedProject, signedInPage, stamp, storedTitles } from "./manual-support";
import { USERS } from "./support";

// AT-27 (tasks), AT-95.14: archive and restore on the task page, each with a confirmation.
test("AT-27, AT-95.14: the owner archives and restores a task on the task page", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const [first, second] = [`Archive first ${word}`, `Archive second ${word}`];
  const project = await seedProject(page, `Archive project ${word}`, { todo: [first, second] });
  const task = project.tasks[first];
  await page.goto(`/tasks/${task.id}`);
  await expect(page.getByRole("heading", { level: 2, name: `${first} (${task.display_id})` })).toBeVisible();

  await test.step("Archive asks for a confirmation, then the task shows Archived", async () => {
    await page.getByRole("button", { name: "Archive task" }).click();
    const dialog = page.getByRole("dialog", { name: "Archive this task?" });
    await expect(dialog).toContainText("leaves its boards");
    await dialog.getByRole("button", { name: "Archive task" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("Task archived.")).toBeVisible();
    await expect(page.getByText("Archived", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Restore task" })).toBeVisible();
    expect(await storedTitles(page, project.id, "todo")).toEqual([second]);
  });

  await test.step("Restore returns the task to the bottom of To Do", async () => {
    await page.getByRole("button", { name: "Restore task" }).click();
    const dialog = page.getByRole("dialog", { name: "Restore this task?" });
    await expect(dialog).toContainText("bottom of its column");
    await dialog.getByRole("button", { name: "Restore task" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("Task restored.")).toBeVisible();
    await expect(page.getByText("Archived", { exact: true })).toHaveCount(0);
    expect(await storedTitles(page, project.id, "todo")).toEqual([second, first]);
  });

  await test.step("the activity lists both entries", async () => {
    await expect(page.getByText(/Archived the task\./)).toBeVisible();
    await expect(page.getByText(/Restored the task\./)).toBeVisible();
  });
  await context.close();
});

// AT-38 (AC-02, AT-38.36): a Portfolio viewer gets no archive control, and a direct request gets
// the answer for a missing task.
test("AT-38: a Portfolio viewer has no archive control", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const project = await seedProject(owner.page, `Viewer archive ${word}`, { todo: [`Kept ${word}`] });
  const task = project.tasks[`Kept ${word}`];
  await owner.context.close();

  const { context, page } = await signedInPage(browser, USERS.viewer);
  await page.goto(`/tasks/${task.id}`);
  await expect(page.getByRole("button", { name: "Archive task" })).toHaveCount(0);
  const answer = await page.evaluate(async (id) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const response = await fetch(`/api/v1/tasks/${id}/archive`, {
      method: "POST",
      headers: { "X-PM-CSRF-Token": me.csrf_token, "If-Match": '"1"' },
    });
    return response.status;
  }, task.id);
  expect(answer).toBe(404);
  await context.close();
  // The task is unchanged: the owner still reads it unarchived.
  const check = await signedInPage(browser, USERS.owner);
  const read = await api(check.page, "GET", `/api/v1/tasks/${task.id}`);
  expect(read.archived).toBe(false);
  await check.context.close();
});
