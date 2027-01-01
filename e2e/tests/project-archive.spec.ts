// Packet 166 (I4-12b, spec 147 section e): the archive and restore control of the project page.
// The owner archives a project with one individually archived task. The board then shows no task.
// The restore returns only the tasks whose own flag is clear (AT-25, AT-26), in their old order.
// The axe-core scan covers the control and the open Dialog. A Portfolio viewer gets no control,
// and a direct request gets 403 (AT-38). Each test builds its own project.
import { expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp, storedTitles } from "./manual-support";
import { USERS } from "./support";

// AT-27 (projects), AT-25, AT-26: archive and restore on the project page, each with a confirmation.
test("AT-25, AT-26, AT-27: the owner archives and restores a project on the project page", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const [first, flagged, last] = [`First ${word}`, `Flagged ${word}`, `Last ${word}`];
  const project = await seedProject(page, `Project archive ${word}`, { todo: [first, flagged, last] });
  await api(page, "POST", `/api/v1/tasks/${project.tasks[flagged].id}/archive`, undefined, 1);
  await page.goto(`/projects/${project.id}/overview`);
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(`Project archive ${word}`) })).toBeVisible();

  await test.step("axe: the control and the open Dialog", async () => {
    await expect(page.getByRole("button", { name: "Archive project" })).toBeVisible();
    await scan(page, "project archive control");
    await page.getByRole("button", { name: "Archive project" }).click();
    const dialog = page.getByRole("dialog", { name: "Archive this project?" });
    await expect(dialog).toContainText("leaves the active lists and boards");
    await scan(page, "project archive dialog");
    await dialog.getByRole("button", { name: "Cancel" }).click();
    await expect(dialog).toHaveCount(0);
  });

  await test.step("AT-25: Archive asks for a confirmation, then the board shows no task", async () => {
    await page.getByRole("button", { name: "Archive project" }).click();
    const dialog = page.getByRole("dialog", { name: "Archive this project?" });
    await dialog.getByRole("button", { name: "Archive project" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("Project archived.")).toBeVisible();
    await expect(page.getByText("Project archived", { exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Edit project" })).toHaveCount(0);
    expect(await storedTitles(page, project.id, "todo")).toEqual([]);
    const task = await api(page, "GET", `/api/v1/tasks/${project.tasks[first].id}`);
    expect(task.archived).toBe(false); // D-04: no task flag changes
  });

  await test.step("AT-26: Restore returns only the tasks whose own flag is clear", async () => {
    await page.getByRole("button", { name: "Restore project" }).click();
    const dialog = page.getByRole("dialog", { name: "Restore this project?" });
    await expect(dialog).toContainText("bottom of their board columns");
    await scan(page, "project restore dialog");
    await dialog.getByRole("button", { name: "Restore project" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("Project restored.")).toBeVisible();
    await expect(page.getByText("Project archived", { exact: true })).toHaveCount(0);
    expect(await storedTitles(page, project.id, "todo")).toEqual([first, last]);
  });

  await test.step("the project history lists both entries", async () => {
    const history = page.getByRole("list", { name: "Project history entries" });
    await expect(history.getByText(/archived the project\./)).toBeVisible();
    await expect(history.getByText(/restored the project\./)).toBeVisible();
  });
  await context.close();
});

// AT-38 (AC-13, viewer denial on archive and restore): a Portfolio viewer reads the project page
// with no archive control. Direct requests get 403, and the project stays unarchived.
test("AT-38: a Portfolio viewer has no project archive control", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const project = await seedProject(owner.page, `Viewer project archive ${word}`, { todo: [`Kept ${word}`] });
  await owner.context.close();

  const { context, page } = await signedInPage(browser, USERS.viewer);
  await page.goto(`/projects/${project.id}/overview`);
  await expect(page.getByRole("heading", { level: 3, name: "RAG rating" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Archive project" })).toHaveCount(0);
  const answers = await page.evaluate(async (id) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const statuses: number[] = [];
    for (const verb of ["archive", "restore"]) {
      const response = await fetch(`/api/v1/projects/${id}/${verb}`, {
        method: "POST",
        headers: { "X-PM-CSRF-Token": me.csrf_token, "If-Match": '"1"' },
      });
      statuses.push(response.status);
    }
    return statuses;
  }, project.id);
  expect(answers).toEqual([403, 403]);
  await context.close();
  const check = await signedInPage(browser, USERS.owner);
  const read = await api(check.page, "GET", `/api/v1/projects/${project.id}`);
  expect(read.archived).toBe(false);
  await check.context.close();
});
