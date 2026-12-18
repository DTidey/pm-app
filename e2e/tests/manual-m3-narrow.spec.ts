// Packet 063, manual session M3 (AT-31.4, C, KX-09, DEC-47.8): the narrow phone view of
// docs/reviews/increment-2-manual-sessions.md at 375 CSS pixels, by keyboard. Each control gets a
// key press (Enter, Space or typing) on the control, with no pointer. The "Column" selector shows
// the count of each column. At 1280 CSS pixels the board shows four columns again.
import { type Page, expect, test } from "@playwright/test";

import { expectVisibleFocus, focusAfterAction } from "./manual-input";
import {
  PHONE,
  WIDE,
  moveButton,
  notice,
  openBoard,
  reorderButton,
  seedProject,
  settledPage,
  stamp,
  titlesOf,
  waitIdle,
} from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

function columnOptions(page: Page): Promise<string[]> {
  return page.getByLabel("Column", { exact: true }).evaluate((element) => Array.from((element as HTMLSelectElement).options, (option) => option.text));
}

// Choose a column with the keyboard: the focus on the selector, then the arrow keys. A closed
// native select changes its option on ArrowDown and ArrowUp. Type-ahead is not used here: its
// buffer joins two quick choices into one search text.
async function chooseColumn(page: Page, label: string): Promise<void> {
  const select = page.getByLabel("Column", { exact: true });
  const options = await columnOptions(page);
  const target = options.findIndex((text) => text.startsWith(`${label} (`));
  const current = await select.evaluate((element) => (element as HTMLSelectElement).selectedIndex);
  await select.focus();
  for (let step = 0; step < Math.abs(target - current); step += 1) {
    await page.keyboard.press(target > current ? "ArrowDown" : "ArrowUp");
  }
  await expect(column(page, label)).toBeVisible();
}

function columnRegions(page: Page) {
  return page.getByRole("region", { name: /^(To Do|In Progress|Blocked|Done) \(\d+\)$/ });
}

async function createByKeyboard(page: Page, title: string): Promise<void> {
  await waitIdle(page);
  await page.getByRole("button", { name: "Create task" }).press("Enter");
  expect((await expectVisibleFocus(page, "the create form opened")).name).toBe("Title");
  await page.keyboard.type(title);
  const form = page.getByRole("form", { name: "Create task" });
  await form.getByLabel("Responsible team").focus();
  await page.keyboard.type("Platform");
  await expect(form.getByRole("button", { name: "Create", exact: true })).toBeEnabled();
  await form.getByRole("button", { name: "Create", exact: true }).press("Enter");
  await expect(notice(page, /^Task T-\d+ created\.$/)).toBeVisible();
}

test("M3 (AT-31.4): the 375 px view with the Column selector works by keyboard, and 1280 px shows four columns", async ({
  browser,
}) => {
  const word = stamp();
  const [agree, style, manual, narrowCard] = [`Agree list ${word}`, `Style guide ${word}`, `Manual phone ${word}`, `Narrow card ${word}`];
  const b = await settledPage(browser, USERS.contributor, PHONE);
  const project = await seedProject(b.page, `Phone check ${word}`, {
    todo: [agree, style, manual],
    in_progress: [`Templates ${word}`],
    blocked: [`Archive ${word}`],
    data: [style],
  });
  const page = b.page;
  // One write of the board by key press, then the wait for its own live reload.
  const write = async (action: () => Promise<void>) => {
    const since = Date.now();
    await waitIdle(page);
    await action();
    await b.settle(since);
  };

  await test.step("step 1: one column shows, and the selector shows the counts", async () => {
    await openBoard(page, project);
    await expect(columnRegions(page)).toHaveCount(1);
    expect(await columnOptions(page)).toEqual(["To Do (3)", "In Progress (1)", "Blocked (1)", "Done (0)"]);
  });

  await test.step("step 2: each column by the selector, with its count of cards", async () => {
    for (const [label, count] of [["In Progress", 1], ["Blocked", 1], ["Done", 0], ["To Do", 3]] as const) {
      await chooseColumn(page, label);
      await expect(columnRegions(page)).toHaveCount(1);
      await expect(column(page, label).getByRole("listitem")).toHaveCount(count);
    }
  });

  await test.step("step 3: Create task in To Do: To Do (4)", async () => {
    await write(() => createByKeyboard(page, narrowCard));
    await expect.poll(() => columnOptions(page)).toContain("To Do (4)");
  });

  await test.step("step 4: the counts follow the team filter Data, and Clear filters gives To Do (4)", async () => {
    await page.getByRole("button", { name: "Show filters" }).press("Enter");
    await page.getByRole("group", { name: "Responsible team" }).getByRole("checkbox", { name: "Data" }).press("Space");
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (1)", "In Progress (0)", "Blocked (0)", "Done (0)"]);
    await page.getByRole("button", { name: "Clear filters" }).press("Enter");
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (4)", "In Progress (1)", "Blocked (1)", "Done (0)"]);
  });

  await test.step("steps 5 and 6: the task page from the title link, then Back to board shows To Do", async () => {
    await card(column(page, "To Do"), agree).getByRole("link", { name: agree }).press("Enter");
    await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(agree)} \\(T-\\d+\\)$`) })).toBeVisible();
    await page.getByRole("link", { name: "Back to board" }).press("Enter");
    await expect(column(page, "To Do")).toBeVisible();
    await expect(columnRegions(page)).toHaveCount(1);
  });

  await test.step("step 7: Move to In Progress: To Do (3) and In Progress (2)", async () => {
    await write(async () => {
      await moveButton(page, "To Do", narrowCard, "In Progress").press("Enter");
      await expect.poll(() => columnOptions(page)).toEqual(["To Do (3)", "In Progress (2)", "Blocked (1)", "Done (0)"]);
    });
  });

  await test.step("step 8: back to To Do from In Progress: the card is at the bottom of To Do", async () => {
    await chooseColumn(page, "In Progress");
    await write(async () => {
      await moveButton(page, "In Progress", narrowCard, "To Do").press("Enter");
      await expect.poll(() => columnOptions(page)).toContain("To Do (4)");
    });
    await chooseColumn(page, "To Do");
    await expect.poll(() => titlesOf(page, "To Do")).toEqual([agree, style, manual, narrowCard]);
  });

  await test.step("step 9: Up, Down, Top and Bottom by keyboard: the card ends at the bottom", async () => {
    const expected: [string, string[]][] = [
      ["up", [agree, style, narrowCard, manual]],
      ["down", [agree, style, manual, narrowCard]],
      ["to top", [narrowCard, agree, style, manual]],
      ["to bottom", [agree, style, manual, narrowCard]],
    ];
    for (const [action, order] of expected) {
      const button = reorderButton(page, "To Do", narrowCard, action as "up");
      await write(async () => {
        await button.press("Enter");
        await expect.poll(() => titlesOf(page, "To Do")).toEqual(order);
      });
      // A keyboard reorder loses the focus in Chromium (spec 063, Questions for David, and the
      // test.fixme case of manual-m4-reorder-focus.spec.ts). The run records where it went.
      await focusAfterAction(page, `after ${action}`);
    }
  });

  await test.step("step 10: 1280 px shows four columns, with To Do in the same order", async () => {
    await page.setViewportSize(WIDE);
    await expect(columnRegions(page)).toHaveCount(4);
    await expect(page.getByLabel("Column", { exact: true })).toHaveCount(0);
    await expect.poll(() => titlesOf(page, "To Do")).toEqual([agree, style, manual, narrowCard]);
  });

  await b.context.close();
});
