// Packet 162 (spec 147 section b, I4-08): the risks and issues register of the project page. The
// owner creates a risk/issue with a responsible person, closes it with a managed edit, corrects its
// text and withdraws it. A Portfolio viewer reads the register with no write control. The axe-core
// scans cover the register, the open detail and the create and correction Dialogs. Each test
// builds its own project.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

function register(page: Page) {
  return page.getByRole("table", { name: "Risks and issues register" });
}

async function openDetail(page: Page, id: string) {
  await page.getByRole("button", { name: `Open ${id}`, exact: true }).click();
  const detail = page.getByRole("region", { name: new RegExp(`^${id}: `) });
  await expect(detail).toBeVisible();
  return detail;
}

// AT-02.23, AT-12.42, AT-12.43 (AC-11, DEC-10, PUB-01): the owner creates, edits, corrects and
// withdraws a risk/issue. The task counts on the page do not change
test("AT-02.23, AT-12.42, AT-12.43: the owner creates, edits, corrects and withdraws a risk/issue", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Risks ${stamp()}`, { todo: ["Plan the launch"] });
  await page.goto(`/projects/${project.id}/overview`);
  const section = page.getByRole("region", { name: "Risks and issues" });
  const counts = page.getByLabel("Unresolved risks and issues");
  const tasks = page.getByRole("table", { name: "Task counts" });
  await expect(section.getByText("No risk or issue matches the filters.")).toBeVisible();
  const taskCounts = await tasks.textContent();
  let id = "";

  await test.step("AT-02.23: the owner creates a risk with a responsible person", async () => {
    await section.getByRole("button", { name: "New risk or issue" }).click();
    const dialog = page.getByRole("dialog", { name: "New risk or issue" });
    await dialog.getByLabel("Title").fill("Vendor delay");
    await dialog.getByLabel("Find a person").fill("owner");
    await dialog.getByRole("button", { name: "Search people" }).click();
    await dialog.getByRole("button", { name: /^Choose / }).first().click();
    await scan(page, "risk create dialog");
    await dialog.getByRole("button", { name: "Create" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText(/^RI-\d+ created\.$/)).toBeVisible();
    const row = register(page).getByRole("row").filter({ hasText: "Vendor delay" });
    await expect(row).toContainText("Open");
    id = (await row.getByRole("rowheader").textContent()) ?? "";
    expect(id).toMatch(/^RI-\d+$/);
    await expect(counts).toContainText("Unresolved risks1");
    await scan(page, "risks and issues register");
  });

  await test.step("AT-12.42: the owner closes it, and the task counts do not change", async () => {
    const detail = await openDetail(page, id);
    await scan(page, "risk detail");
    await detail.getByRole("button", { name: `Edit ${id}` }).click();
    const dialog = page.getByRole("dialog", { name: "Edit risk or issue" });
    await dialog.getByLabel("Status").selectOption("closed");
    await dialog.getByRole("button", { name: "Save changes" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText(`${id} saved.`)).toBeVisible();
    await expect(detail.getByText("Closed", { exact: true })).toBeVisible();
    await expect(counts).toContainText("Unresolved risks0");
    await expect(register(page)).toHaveCount(0);
    expect(await tasks.textContent()).toBe(taskCounts);
  });

  await test.step("AC4: the owner corrects the title with a reason", async () => {
    const detail = page.getByRole("region", { name: new RegExp(`^${id}: `) });
    await detail.getByRole("button", { name: `Correct text ${id}` }).click();
    const dialog = page.getByRole("dialog", { name: "Correct risk or issue" });
    await dialog.getByLabel("Title").fill("Vendor delay in March");
    await scan(page, "risk correction dialog");
    await dialog.getByRole("button", { name: "Save correction" }).click();
    await expect(dialog.getByText("Enter a reason.")).toBeVisible();
    await dialog.getByLabel("Reason").fill("Named the month");
    await dialog.getByRole("button", { name: "Save correction" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByRole("heading", { name: `${id}: Vendor delay in March` })).toBeVisible();
    await expect(page.getByRole("region", { name: new RegExp(`^${id}: `) }).getByText("Edited", { exact: true })).toBeVisible();
  });

  await test.step("AT-12.43: the owner withdraws it, and the register no longer shows it", async () => {
    await page.getByLabel("Filter by status").selectOption("all");
    await expect(register(page).getByRole("row").filter({ hasText: "Vendor delay in March" })).toBeVisible();
    const detail = page.getByRole("region", { name: new RegExp(`^${id}: `) });
    await detail.getByRole("button", { name: `Withdraw ${id}` }).click();
    const dialog = page.getByRole("dialog", { name: "Withdraw risk or issue" });
    await dialog.getByLabel("Reason").fill("Raised twice");
    await dialog.getByRole("button", { name: "Withdraw" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText(`${id} withdrawn.`)).toBeVisible();
    await expect(section.getByText("No risk or issue matches the filters.")).toBeVisible();
    await expect(page.getByText("Vendor delay in March")).toHaveCount(0);
  });
  await context.close();
});

// AT-38.48 (AC-02), AT-98.20, AT-98.21: a Portfolio viewer reads the register and the detail with
// the RI- ID and gets no create, edit or withdraw control
test("AT-38.48, AT-98.20: a viewer reads the register with no write control", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const project = await seedProject(owner.page, `Viewer risks ${stamp()}`, {});
  const created = await api(owner.page, "POST", `/api/v1/projects/${project.id}/risks-issues`, {
    kind: "issue",
    title: "Server outage",
    description: "The test server is down.",
  });
  const viewer = await signedInPage(browser, USERS.viewer);
  const page = viewer.page;
  await page.goto(`/projects/${project.id}/overview`);
  const id = String(created.display_id);
  const row = register(page).getByRole("row").filter({ hasText: "Server outage" });
  await expect(row.getByRole("rowheader")).toHaveText(id);
  await expect(row).toContainText("Issue");
  await expect(page.getByLabel("Unresolved risks and issues")).toContainText("Unresolved issues1");
  const section = page.getByRole("region", { name: "Risks and issues" });
  await expect(section.getByRole("button", { name: "New risk or issue" })).toHaveCount(0);
  const detail = await openDetail(page, id);
  await expect(detail.getByText("The test server is down.")).toBeVisible();
  await expect(detail.getByRole("button")).toHaveText(["Close details"]);
  await expect(page.getByRole("button", { name: "Show withdrawn risks and issues" })).toHaveCount(0);
  await scan(page, "risks and issues register, viewer");
  await viewer.context.close();
  await owner.context.close();
});
