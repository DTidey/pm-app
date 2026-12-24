// Packet 100 AC9 (I3-15, spec 065 section f): the custom fields of the task page and the board
// cards in a real browser, under the production CSP.
// - AT-55: a contributor edits a text field on the task page and saves it with If-Match.
// - AT-122 (picker screen): the contributor picks a person for a person field.
// - AT-56 (display, CF-06): the board card shows the field that is marked "show on cards".
import { type Page, expect, test } from "@playwright/test";

import { CREATE_TASK, USERS, card, column, signIn, signOut } from "./support";

// One API write of the signed-in user, with the CSRF token of /me.
async function post(page: Page, path: string, body: unknown): Promise<{ status: number; text: string }> {
  return page.evaluate(
    async ({ target, payload }) => {
      const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
      const response = await fetch(target, {
        method: "POST",
        cache: "no-store",
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
        body: JSON.stringify(payload),
      });
      return { status: response.status, text: await response.text() };
    },
    { target: path, payload: body },
  );
}

test("AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field", async ({ page }) => {
  const stamp = Date.now().toString(36);
  const code = `Code ${stamp}`;
  const reviewers = `Reviewers ${stamp}`;
  const value = `B-${stamp}`;
  const violations: string[] = [];
  page.on("console", (message) => {
    if (/Content Security Policy/i.test(message.text())) {
      violations.push(message.text());
    }
  });

  await test.step("an administrator adds a card field and a person field", async () => {
    await signIn(page, USERS.admin);
    const text = { record_type: "task", label: code, type: "text", settings: {}, show_on_cards: true };
    const created = await post(page, "/api/v1/fields", text);
    expect(created.status, created.text).toBe(201);
    const person = { record_type: "task", label: reviewers, type: "person", settings: { cardinality: "multiple" } };
    const picked = await post(page, "/api/v1/fields", person);
    expect(picked.status, picked.text).toBe(201);
    await signOut(page);
  });

  const taskTitle = `Field task ${stamp}`;
  await test.step("a contributor creates a project and a task", async () => {
    await signIn(page, USERS.contributor);
    const body = { name: `Fields ${stamp}`, priority: "medium", visibility: "organisation" };
    const project = await post(page, "/api/v1/projects", body);
    expect(project.status, project.text).toBe(201);
    await page.goto(`/projects/${(JSON.parse(project.text) as { id: string }).id}`);
    await page.getByRole("button", { name: CREATE_TASK }).click();
    const form = page.getByRole("form", { name: CREATE_TASK });
    await form.getByLabel("Title").fill(taskTitle);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    await expect(form.getByRole("button", { name: "More fields" })).toHaveAttribute("aria-expanded", "false");
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(page.getByRole("status").first()).toContainText("created.");
  });

  await test.step("AT-55: the task page edits the text field", async () => {
    await card(column(page, "To Do"), taskTitle).getByRole("link", { name: taskTitle }).click();
    const fields = page.getByRole("region", { name: "Fields" });
    await fields.getByRole("button", { name: `Set ${code}` }).click();
    const editor = page.getByRole("form", { name: `Set ${code}` });
    await editor.getByLabel(code).fill(value);
    await editor.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("Saved.", { exact: true })).toBeVisible();
    await expect(fields).toContainText(value);
  });

  await test.step("AT-122: the picker adds a person", async () => {
    const fields = page.getByRole("region", { name: "Fields" });
    await fields.getByRole("button", { name: `Set ${reviewers}` }).click();
    const editor = page.getByRole("form", { name: `Set ${reviewers}` });
    await editor.getByRole("button", { name: "Search" }).click();
    const choice = editor.getByRole("button", { name: /^Choose / }).first();
    const name = ((await choice.textContent()) ?? "").replace(/^Choose /, "").replace(/ \(.*\)$/, "");
    await choice.click();
    await expect(editor.getByRole("list", { name: `Chosen people for ${reviewers}` })).toContainText(name);
    await editor.getByRole("button", { name: "Save" }).click();
    await expect(page.getByText("Saved.", { exact: true })).toBeVisible();
    await expect(fields).toContainText(name);
  });

  await test.step("AT-56: the board card shows the card field", async () => {
    await page.getByRole("link", { name: "Back to board" }).click();
    const shown = card(column(page, "To Do"), taskTitle);
    await expect(shown).toContainText(code);
    await expect(shown).toContainText(value);
    await expect(shown).not.toContainText(reviewers);
  });
  expect(violations).toEqual([]);
});
