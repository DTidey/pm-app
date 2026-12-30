// Packet 154 (spec 147 section g, PR-05, AC-10): the RAG rating on the project page. The owner sets
// a first rating and changes it, and reads the project history. A Portfolio viewer reads the current
// rating and its reason with no RAG control and no history. Each test builds its own project.
import { type Page, expect, test } from "@playwright/test";

import { seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

async function setRating(page: Page, rating: string, reason: string) {
  await page.getByRole("button", { name: "Change rating" }).click();
  const dialog = page.getByRole("dialog", { name: "Change RAG rating" });
  await dialog.getByLabel("Rating").selectOption(rating);
  await dialog.getByLabel("Reason").fill(reason);
  await dialog.getByRole("button", { name: "Save rating" }).click();
  await expect(dialog).toHaveCount(0);
}

// AT-91.7, AT-93.2 to AT-93.5, AT-93.12, AT-93.31: the owner sets Amber, then changes it to Red.
// The section shows the rating text, the reason and who set it. The history holds both entries.
test("AT-91.7, AT-93.2: the owner sets and changes the RAG rating and reads the history", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const name = `Rated ${stamp()}`;
  const project = await seedProject(page, name, {});
  await page.goto(`/projects/${project.id}/overview`);
  const facts = page.getByLabel("Current RAG rating");

  await test.step("a new project is Not rated", async () => {
    await expect(facts).toContainText("Not rated");
  });

  await test.step("the owner sets Amber with a reason", async () => {
    await setRating(page, "amber", "Supplier delay");
    await expect(facts).toContainText("Amber");
    await expect(facts).toContainText("Supplier delay");
    await expect(facts).toContainText("by owner");
  });

  await test.step("the owner changes the rating to Red, and the history lists both entries", async () => {
    await setRating(page, "red", "Budget cut");
    await expect(facts).toContainText("Red");
    const history = page.getByRole("list", { name: "Project history entries" });
    await expect(history.getByRole("listitem")).toHaveCount(2);
    await expect(history.getByRole("listitem").first()).toContainText("Budget cut");
  });

  await test.step("a blank reason shows an error and sends nothing", async () => {
    await page.getByRole("button", { name: "Change rating" }).click();
    const dialog = page.getByRole("dialog", { name: "Change RAG rating" });
    await dialog.getByRole("button", { name: "Save rating" }).click();
    await expect(dialog.getByText("Enter a reason.")).toBeVisible();
    await dialog.getByRole("button", { name: "Cancel" }).click();
    await expect(facts).toContainText("Red");
  });
  await context.close();
});

// AT-91.5, AT-91.15, AT-91.16 (AC-02, AC-10 note 6): a Portfolio viewer reads the current rating and
// its reason, with no RAG control and no history section.
test("AT-91.5, AT-91.15: a Portfolio viewer reads the rating with no control and no history", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const name = `Viewer rating ${stamp()}`;
  const project = await seedProject(owner.page, name, {});
  await owner.page.goto(`/projects/${project.id}/overview`);
  await setRating(owner.page, "green", "On track");
  await owner.context.close();

  const { context, page } = await signedInPage(browser, USERS.viewer);
  await page.goto(`/projects/${project.id}/overview`);
  const facts = page.getByLabel("Current RAG rating");
  await expect(facts).toContainText("Green");
  await expect(facts).toContainText("On track");
  await expect(page.getByRole("button", { name: "Change rating" })).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Project history" })).toHaveCount(0);
  await context.close();
});
