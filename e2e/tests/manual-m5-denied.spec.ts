// Packet 063, manual session M5 (AT-136.1), "Denied writes (403)": page.route answers each write
// with a stubbed 403, and the test checks the message of each action. This is a stubbed answer in
// the browser, in the style of option D of docs/reviews/increment-2-acceptance.md, section 8,
// item 15. It is not a real denial of the server: the demo stack reaches no 403 for these writes
// while the read access stays. Every matching write gets the 403, so no write reaches the server.
// Each test checks that the page tried exactly one write and that the stored state did not change.
import { type Page, expect, test } from "@playwright/test";

import {
  type Held,
  type Project,
  forbidden,
  holdRequest,
  moveButton,
  openBoard,
  reorderButton,
  request,
  seedProject,
  signedInPage,
  stamp,
  storedProjectNames,
  storedTitles,
  titlesOf,
} from "./manual-support";
import { USERS, card, column, openJson } from "./support";

async function boardSetUp(page: Page, word: string): Promise<{ project: Project; titles: string[] }> {
  const titles = [`Agree list ${word}`, `Style guide ${word}`, `Manual denied ${word}`];
  const project = await seedProject(page, `Denied check ${word}`, { todo: titles, in_progress: [`Templates ${word}`] });
  await openBoard(page, project);
  return { project, titles };
}

// Every matching write of the page gets the stubbed 403 at once, also a second one.
async function deny(page: Page, method: string, path: RegExp): Promise<Held> {
  const held = await holdRequest(page, request(method, path), forbidden);
  held.release();
  return held;
}

function expectOneWrite(held: Held): void {
  expect(held.count(), "the page tried exactly one write").toBe(1);
}

async function statusOf(page: Page, taskId: string): Promise<string> {
  return (await openJson<{ status: string }>(page, `/api/v1/tasks/${taskId}`)).status;
}

test.describe("M5 denied writes with a stubbed 403 (AT-136.1)", () => {
  test("task page Save: You cannot edit this task.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const { project } = await boardSetUp(b.page, word);
    const task = project.tasks[`Templates ${word}`];
    const before = await openJson<{ title: string; detail_revision: number }>(b.page, `/api/v1/tasks/${task.id}`);
    await b.page.goto(`/tasks/${task.id}`);
    await b.page.getByRole("button", { name: "Edit" }).click();
    const form = b.page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Title").fill(`Denied save ${word}`);
    const held = await deny(b.page, "PATCH", new RegExp(`/tasks/${task.id}$`));
    await form.getByRole("button", { name: "Save" }).click();
    await expect(form.getByRole("alert")).toHaveText("You cannot edit this task.");
    await expect(form.getByLabel("Title")).toHaveValue(`Denied save ${word}`);
    expectOneWrite(held);
    const after = await openJson<{ title: string; detail_revision: number }>(b.page, `/api/v1/tasks/${task.id}`);
    expect(after, "the stored task").toEqual(expect.objectContaining({ title: before.title, detail_revision: before.detail_revision }));
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });

  test("Move to: You cannot move this task. The board is reloaded.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    const held = await deny(b.page, "POST", /\/move$/);
    await moveButton(b.page, "To Do", titles[2], "Blocked").click();
    await expect(b.page.getByRole("alert")).toHaveText("You cannot move this task. The board is reloaded.");
    await expect(card(column(b.page, "To Do"), titles[2])).toBeVisible();
    expectOneWrite(held);
    expect(await statusOf(b.page, project.tasks[titles[2]].id), "the stored status").toBe("todo");
    expect(await storedTitles(b.page, project.id, "todo"), "the stored order of To Do").toEqual(titles);
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });

  test("drag to another column: You cannot move this task. The board is reloaded.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    const held = await deny(b.page, "POST", /\/move$/);
    await card(column(b.page, "To Do"), titles[2]).dragTo(column(b.page, "In Progress"));
    await expect(b.page.getByRole("alert")).toHaveText("You cannot move this task. The board is reloaded.");
    await expect(card(column(b.page, "To Do"), titles[2])).toBeVisible();
    expectOneWrite(held);
    expect(await statusOf(b.page, project.tasks[titles[2]].id), "the stored status").toBe("todo");
    expect(await storedTitles(b.page, project.id, "todo"), "the stored order of To Do").toEqual(titles);
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });

  test("reorder (Top): You cannot reorder this task. The column is reloaded.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    const held = await deny(b.page, "POST", /\/reorder$/);
    await reorderButton(b.page, "To Do", titles[2], "to top").click();
    await expect(b.page.getByRole("alert")).toHaveText("You cannot reorder this task. The column is reloaded.");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(titles);
    expectOneWrite(held);
    expect(await storedTitles(b.page, project.id, "todo"), "the stored order of To Do").toEqual(titles);
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });

  test("Create task: You cannot create a task in this project.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    await b.page.getByRole("button", { name: "Create task" }).click();
    const form = b.page.getByRole("form", { name: "Create task" });
    const title = `Denied create ${stamp()}`;
    await form.getByLabel("Title").fill(title);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    const held = await deny(b.page, "POST", /^\/api\/v1\/tasks$/);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(form.getByText("You cannot create a task in this project.")).toBeVisible();
    await expect(form.getByLabel("Title")).toHaveValue(title);
    await expect(b.page.getByRole("link", { name: title })).toHaveCount(0);
    expectOneWrite(held);
    // A new task goes to To Do, so the stored To Do column shows whether one was created.
    expect(await storedTitles(b.page, project.id, "todo"), "the stored order of To Do").toEqual(titles);
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });

  test("Create project: You cannot create a project.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const name = `Denied project ${word}`;
    // Round 4: a project of this test, so the list check reads its own data.
    const seeded = await seedProject(b.page, `Denied seed ${word}`, { todo: [`Agree list ${word}`] });
    await b.page.getByRole("link", { name: "Projects", exact: true }).click();
    await b.page.getByRole("button", { name: "Create project" }).click();
    const form = b.page.getByRole("form", { name: "Create project" });
    await form.getByLabel("Name").fill(name);
    const held = await deny(b.page, "POST", /^\/api\/v1\/projects$/);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(form.getByText("You cannot create a project.")).toBeVisible();
    expectOneWrite(held);
    const names = await storedProjectNames(b.page);
    expect(names, "the stored project list holds the project of this test").toContain(seeded.name);
    expect(names, "the stored projects").not.toContain(name);
    // Round 4: the count again after the stored-state read, so a late write still fails.
    expectOneWrite(held);
    await b.context.close();
  });
});
