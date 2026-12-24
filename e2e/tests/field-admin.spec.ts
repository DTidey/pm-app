// Packet 099 AC8 (I3-14, spec 065 section f): the field administration screens in a real browser,
// under the production CSP (CSP-01: option colours are palette names, never inline styles).
// - AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field.
// - AT-54, AT-61: the project owner creates a project field on the board, and an administrator
//   promotes it after the preview of AC-24 rule 10.
import { type Page, expect, test } from "@playwright/test";

import { ADMINISTRATION, USERS, signIn, signOut } from "./support";

function watchCsp(page: Page): string[] {
  const violations: string[] = [];
  page.on("console", (message) => {
    if (/Content Security Policy|Refused to apply inline style/i.test(message.text())) {
      violations.push(message.text());
    }
  });
  return violations;
}

// The project of the promotion journey, created by the signed-in owner with the API of the page.
async function newProject(page: Page, name: string): Promise<string> {
  const answer = await page.evaluate(async (projectName) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const response = await fetch("/api/v1/projects", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
      body: JSON.stringify({ name: projectName, priority: "medium", visibility: "organisation" }),
    });
    return { status: response.status, text: await response.text() };
  }, name);
  expect(answer.status, answer.text).toBe(201);
  return (JSON.parse(answer.text) as { id: string }).id;
}

async function addOptions(page: Page, labels: [string, string][]): Promise<void> {
  const form = page.getByRole("form", { name: "Create field" });
  for (const [index, [label, colour]] of labels.entries()) {
    await form.getByRole("button", { name: "Add option" }).click();
    await form.getByLabel(`Option ${index + 1} label`).fill(label);
    await form.getByLabel(`Option ${index + 1} colour`).selectOption(colour);
  }
}

test("AT-54, AT-57: an administrator creates, edits, retires and restores an organisation field", async ({ page }) => {
  const label = `Severity ${Date.now().toString(36)}`;
  const violations = watchCsp(page);
  await signIn(page, USERS.admin);
  await page.getByRole("link", { name: ADMINISTRATION }).click();
  await page.getByRole("navigation", { name: ADMINISTRATION }).getByRole("link", { name: "Fields" }).click();
  await expect(page).toHaveURL(/\/admin\/fields$/);
  await page.getByRole("button", { name: "Create field" }).click();
  const form = page.getByRole("form", { name: "Create field" });
  await form.getByLabel("Label", { exact: true }).fill(label);
  await form.getByLabel("Type").selectOption("single_select");
  await addOptions(page, [["Low", "green"], ["High", "red"]]);
  await form.getByRole("button", { name: "Create" }).click();
  await expect(page.getByText(`Field ${label} saved.`)).toBeVisible();
  const active = page.getByRole("table", { name: "Active organisation fields" });
  await expect(active.getByRole("row", { name: new RegExp(label) })).toContainText("Single select (2 options)");

  await page.getByRole("button", { name: `Edit ${label}` }).click();
  const edit = page.getByRole("form", { name: `Edit field ${label}` });
  await expect(edit.getByLabel("Type")).toBeDisabled();
  await edit.getByLabel("Option 2 label").fill("Critical");
  await edit.getByLabel("Contributors only").check();
  await edit.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText(`Field ${label} saved.`)).toBeVisible();
  await expect(active.getByRole("row", { name: new RegExp(label) })).toContainText("Contributors only");

  await page.getByRole("button", { name: `Retire ${label}` }).click();
  const retire = page.getByRole("dialog", { name: "Retire field" });
  await expect(retire).toContainText("Its stored values stay");
  await retire.getByRole("button", { name: "Retire field" }).click();
  await expect(page.getByText(`Field ${label} is retired.`)).toBeVisible();
  const retired = page.getByRole("table", { name: "Retired organisation fields" });
  await expect(retired.getByRole("row", { name: new RegExp(label) })).toContainText("Retired");

  await page.getByRole("button", { name: `Restore ${label}` }).click();
  await page.getByRole("dialog", { name: "Restore field" }).getByRole("button", { name: "Restore field" }).click();
  await expect(page.getByText(`Field ${label} is restored.`)).toBeVisible();
  await expect(active.getByRole("row", { name: new RegExp(label) })).toContainText("Active");
  expect(violations).toEqual([]);
});

test("AT-54, AT-61: the owner creates a project field and an administrator promotes it", async ({ page }) => {
  const stamp = Date.now().toString(36);
  const label = `Stage ${stamp}`;
  const violations = watchCsp(page);
  await signIn(page, USERS.owner);
  const projectId = await newProject(page, `Fields ${stamp}`);
  await page.goto(`/projects/${projectId}`);
  await page.getByRole("button", { name: "Project fields" }).click();
  const section = page.getByRole("region", { name: "Project fields on tasks" });
  await section.getByRole("button", { name: "Create field" }).click();
  const form = section.getByRole("form", { name: "Create field" });
  await form.getByLabel("Label", { exact: true }).fill(label);
  await form.getByLabel("Type").selectOption("single_select");
  await addOptions(page, [["Draft", "blue"]]);
  await form.getByRole("button", { name: "Create" }).click();
  await expect(section.getByText(`Field ${label} saved.`)).toBeVisible();
  // AC-23 rule 4: the owner has no Promote control.
  await expect(section.getByRole("button", { name: `Promote ${label}` })).toHaveCount(0);
  await signOut(page);

  await signIn(page, USERS.admin);
  await page.goto(`/projects/${projectId}`);
  await page.getByRole("button", { name: "Project fields" }).click();
  const admin = page.getByRole("region", { name: "Project fields on tasks" });
  await admin.getByRole("button", { name: `Promote ${label}` }).click();
  const dialog = page.getByRole("dialog", { name: "Promote to an organisation field" });
  await expect(dialog).toContainText("visible across the organisation");
  await expect(dialog.getByRole("list", { name: "Options" })).toContainText("Draft");
  await dialog.getByRole("button", { name: "Promote field" }).click();
  await expect(admin.getByText(`Field ${label} is now an organisation field.`)).toBeVisible();
  await expect(admin.getByRole("row", { name: new RegExp(label) })).toHaveCount(0);

  await page.goto("/admin/fields");
  const active = page.getByRole("table", { name: "Active organisation fields" });
  await expect(active.getByRole("row", { name: new RegExp(label) })).toContainText("Single select (1 option)");
  expect(violations).toEqual([]);
});
