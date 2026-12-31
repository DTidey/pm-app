// Packet 161 AC8 (I4-14, spec 147 section e): the bulk archive of Done tasks in a real browser.
// AT-141 (bulk archive part, BK-01, BK-02): a selection with a task that is not Done stops the
// preview and names it. A selection of Done tasks is archived, and the cards leave the board.
// Each test builds its own project.
import { expect, test } from "@playwright/test";

import { openBoard, seedProject, signedInPage, stamp, storedTitles, waitIdle } from "./manual-support";
import { USERS, card, column } from "./support";

test("AT-141, BK-01, BK-02: the owner archives the selected Done tasks", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const word = stamp();
  const [first, second, open] = [`Done one ${word}`, `Done two ${word}`, `Open ${word}`];
  const project = await seedProject(page, `Bulk archive ${word}`, { todo: [open], done: [first, second] });
  await openBoard(page, project);
  await expect(card(column(page, "Done"), second)).toBeVisible();
  await waitIdle(page);
  await page.getByRole("button", { name: "Select", exact: true }).click();
  const bar = page.getByRole("region", { name: "Selection" });
  for (const title of [open, first, second]) {
    const box = page.getByRole("checkbox", { name: `Select ${project.tasks[title].display_id}` });
    await box.check();
  }
  await expect(bar.getByText("3 selected", { exact: true })).toBeVisible();
  await bar.getByLabel("Action").selectOption({ label: "Archive Done tasks" });

  await test.step("a task that is not Done stops the preview", async () => {
    await bar.getByRole("button", { name: "Preview" }).click();
    await expect(bar.getByRole("alert")).toHaveText(
      `Not Done, so it cannot be archived: ${project.tasks[open].display_id}. Nothing changed.`,
    );
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  await test.step("the Done tasks are archived and leave the board", async () => {
    await page.getByRole("checkbox", { name: `Select ${project.tasks[open].display_id}` }).uncheck();
    await expect(bar.getByText("2 selected", { exact: true })).toBeVisible();
    await bar.getByRole("button", { name: "Preview" }).click();
    const dialog = page.getByRole("dialog", { name: "Archive Done tasks" });
    await expect(dialog.getByText("2 selected. 2 will change.")).toBeVisible();
    await expect(dialog.getByText(`${project.tasks[first].display_id}: becomes archived`)).toBeVisible();
    const written = page.waitForResponse((r) => r.url().endsWith("/api/v1/tasks/bulk"));
    await dialog.getByRole("button", { name: "Confirm" }).click();
    expect((await written).status()).toBe(200);
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("2 of 2 selected tasks changed.")).toBeVisible();
    await expect(card(column(page, "Done"), first)).toHaveCount(0);
    await expect(card(column(page, "Done"), second)).toHaveCount(0);
    await expect(card(column(page, "To Do"), open)).toBeVisible();
    expect(await storedTitles(page, project.id, "done")).toEqual([]);
  });
  await context.close();
});
