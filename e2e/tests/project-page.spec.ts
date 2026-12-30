// Packet 152 (spec 147 section a, DEC-62.1): the project page at /projects/{id}/overview. The owner
// opens it from the board and edits it. A Portfolio viewer opens it from the project list and reads
// it with no edit control. Each test builds its own project with unique names.
import { expect, test } from "@playwright/test";

import { moveTask, openBoard, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS, escapeRegExp } from "./support";

const heading = (name: string) => new RegExp(`^${escapeRegExp(name)} \\(P-\\d+\\)$`);

// AC4, AC5 and AC7: the board link, the owner edit, the status after Done and the date order error.
test("AT-02, AT-03: the owner opens the page from the board, edits it, and gets the date order error", async ({
  browser,
}) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const name = `Overview ${stamp()}`;
  const project = await seedProject(page, name, { todo: ["Write brief"], done: ["Book room"] });

  await test.step("the board header links to the project page", async () => {
    await openBoard(page, project);
    await page.getByRole("link", { name: "Project overview" }).click();
    await expect(page).toHaveURL(new RegExp(`/projects/${project.id}/overview$`));
    await expect(page.getByRole("heading", { level: 2, name: heading(name) })).toBeVisible();
    const facts = page.getByLabel("Project information");
    await expect(facts).toContainText("Planned");
    await expect(facts).toContainText("owner");
    const counts = page.getByRole("table", { name: "Task counts" });
    await expect(counts.getByRole("cell")).toHaveText(["1", "0", "0", "1"]);
  });

  const renamed = `${name} renamed`;
  await test.step("the owner changes the name and the status", async () => {
    await page.getByRole("button", { name: "Edit project" }).click();
    await page.getByLabel("Name", { exact: true }).fill(renamed);
    await page.getByLabel("Status", { exact: true }).selectOption("active");
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("Saved.", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: heading(renamed) })).toBeVisible();
    await expect(page.getByLabel("Project information")).toContainText("Active");
  });

  await test.step("AT-03: every task in Done leaves the status as it is", async () => {
    await moveTask(page, project.tasks["Write brief"].id, "done");
    await page.getByRole("button", { name: "Refresh" }).click();
    await expect(page.getByRole("table", { name: "Task counts" }).getByRole("cell")).toHaveText(["0", "0", "0", "2"]);
    await expect(page.getByLabel("Project information")).toContainText("Active");
  });

  await test.step("a target date before the start date shows the date order error", async () => {
    await page.getByRole("button", { name: "Edit project" }).click();
    await page.getByLabel("Start date (optional)").fill("2027-03-01");
    await page.getByLabel("Target date (optional)").fill("2027-02-01");
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("The target date cannot be before the start date.")).toBeVisible();
    await expect(page.getByLabel("Target date (optional)")).toHaveAttribute("aria-invalid", "true");
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(page.getByLabel("Project information")).toContainText("Not set");
  });
  await context.close();
});

// AC2 and AC7: the list link of a viewer and the read-only page.
test("AT-38: a Portfolio viewer opens the page from the project list and reads it with no edit control", async ({
  browser,
}) => {
  const owner = await signedInPage(browser, USERS.owner);
  const name = `Readable ${stamp()}`;
  const project = await seedProject(owner.page, name, { blocked: ["Await sign-off"] });
  await owner.context.close();

  const { context, page } = await signedInPage(browser, USERS.viewer);
  await test.step("the list links the viewer to the project page, not to the board", async () => {
    const link = page.getByRole("link", { name, exact: true });
    await expect(link).toHaveAttribute("href", `/projects/${project.id}/overview`);
    await link.click();
    await expect(page.getByRole("heading", { level: 2, name: heading(name) })).toBeVisible();
  });

  await test.step("the viewer reads the fields and the counts, with no edit control and no board link", async () => {
    await expect(page.getByLabel("Project information")).toContainText("Planned");
    await expect(page.getByRole("table", { name: "Task counts" }).getByRole("cell")).toHaveText(["0", "0", "1", "0"]);
    await expect(page.getByRole("button", { name: "Edit project" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Open board" })).toHaveCount(0);
  });
  await context.close();
});
