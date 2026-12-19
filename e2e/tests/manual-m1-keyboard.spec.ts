// Packet 063, manual session M1 (AT-31.1, C, DEC-11, SC-08): the journey of
// docs/reviews/increment-2-manual-sessions.md by keyboard only. After the sign-in, the test uses
// page.keyboard only: Tab, Shift+Tab, Enter and typing. Every element that gets the focus shows
// the focus indicator. A counter proves that no pointer press and no drag happened.
// M7 (AT-136.9): the same journey while user A changes the same board and the same task.
import { type Page, expect, test } from "@playwright/test";

import { countInput, expectVisibleFocus, inputOf, resetInput, tabTo } from "./manual-input";
import { type Live, liveChanges } from "./manual-live";
import { type Settle, WIDE, notice, settledPage, signedInPage, stamp } from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

// Choose an option of the focused native select by typing its label (type-ahead).
async function chooseByTyping(page: Page, label: string, option: string): Promise<void> {
  await tabTo(page, label);
  await page.keyboard.type(option);
  const select = page.getByLabel(label);
  await expect.poll(() => select.evaluate((element) => (element as HTMLSelectElement).selectedOptions[0]?.text)).toBe(option);
}

async function createProject(page: Page, name: string): Promise<void> {
  await tabTo(page, "Projects");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 2, name: "Projects" })).toBeVisible();
  await tabTo(page, "Create project");
  await page.keyboard.press("Enter");
  // Known loss: the open form does not take the focus (manual-m1-focus.spec.ts, test.fixme).
  await tabTo(page, "Name");
  await page.keyboard.type(name);
  await tabTo(page, "Create");
  await page.keyboard.press("Enter");
  await expect(notice(page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
  await expect(page.getByRole("link", { name, exact: true })).toBeVisible();
  // Known loss: after Create the focus is on the page (manual-m1-focus.spec.ts, test.fixme).
}

async function createTask(page: Page, name: string, title: string): Promise<void> {
  await tabTo(page, name);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(name)} \\(`) })).toBeVisible();
  await tabTo(page, "Create task");
  await page.keyboard.press("Enter");
  // KX-09: the create form gives the focus to its title field.
  expect((await expectVisibleFocus(page, "the create form opened")).name).toBe("Title");
  await page.keyboard.type(title);
  await expect(page.getByRole("form", { name: "Create task" }).getByRole("button", { name: "Create", exact: true })).toBeEnabled();
  await chooseByTyping(page, "Responsible team", "Platform");
  await tabTo(page, "Create");
  await page.keyboard.press("Enter");
  await expect(notice(page, /^Task T-\d+ created\.$/)).toBeVisible();
  await expect(card(column(page, "To Do"), title)).toBeVisible();
  // KX-09: Create task gets the focus back when the form closes.
  expect((await expectVisibleFocus(page, "the create form closed")).name).toBe("Create task");
}

async function moveByKeyboard(page: Page, title: string): Promise<void> {
  await tabTo(page, "In Progress");
  await page.keyboard.press("Enter");
  await expect(card(column(page, "In Progress"), title)).toBeVisible();
  await expect(notice(page, /^T-\d+ moved to In Progress\.$/)).toBeVisible();
  // Known loss: the moved card takes its button away (manual-m1-focus.spec.ts, test.fixme).
}

async function editByKeyboard(page: Page, title: string, edited: string, live?: Live): Promise<void> {
  await tabTo(page, title);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(T-\\d+\\)$`) })).toBeVisible();
  // The focus is on Edit when the change of A arrives, so M7 can check that it stays there.
  await tabTo(page, "Edit");
  await live?.task(page.url().split("/").pop() ?? "");
  await page.keyboard.press("Enter");
  await tabTo(page, "Title");
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.type(edited);
  await tabTo(page, "Save");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(edited)} \\(T-\\d+\\)$`) })).toBeVisible();
  // Known loss: after Save the focus is on the page (manual-m1-focus.spec.ts, test.fixme).
}

// The four steps of M1. `live` lets user A change the board and the task between the steps (M7).
async function keyboardJourney(page: Page, word: string, settle: Settle, live?: Live): Promise<void> {
  const name = `Keyboard check ${word}`;
  const title = `Keys card ${word}`;
  await test.step("step 1: Projects, Create project, type the name, Create", async () => {
    await createProject(page, name);
  });
  await test.step("step 2: open the board, Create task with the team Platform", async () => {
    const since = Date.now();
    await createTask(page, name, title);
    // The own create comes back as a live frame, and its background reload ignores key presses.
    await settle(since);
  });
  if (live !== undefined) {
    const since = Date.now();
    await live.board(page.url().split("/").pop() ?? "");
    await settle(since);
  }
  await test.step("step 3: Move to In Progress on the new card", async () => {
    await moveByKeyboard(page, title);
  });
  await test.step("step 4: the task page from the title link, Edit, a new title, Save", async () => {
    await editByKeyboard(page, title, `${title} edited`, live);
  });
}

async function expectKeyboardOnly(page: Page): Promise<void> {
  const input = await inputOf(page);
  expect(input, "the page never loaded again after the sign-in").toBeDefined();
  expect(input, "no pointer press and no drag").toEqual({ pointer: 0, drag: 0 });
}

test("M1 (AT-31.1): the journey completes by keyboard only, with a visible focus", async ({ browser }) => {
  const b = await settledPage(browser, USERS.contributor, WIDE, countInput);
  await resetInput(b.page);
  await keyboardJourney(b.page, stamp(), b.settle);
  await expectKeyboardOnly(b.page);
  await b.context.close();
});

test("M7 (AT-136.9): the M1 journey by keyboard while user A changes the same board and task", async ({ browser }) => {
  const a = await signedInPage(browser, USERS.owner);
  const b = await settledPage(browser, USERS.contributor, WIDE, countInput);
  await resetInput(b.page);
  await keyboardJourney(b.page, stamp(), b.settle, liveChanges(a.page, b.page));
  await expectKeyboardOnly(b.page);
  await a.context.close();
  await b.context.close();
});
