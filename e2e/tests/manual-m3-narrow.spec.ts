// Packet 063, manual session M3 (AT-31.4, C, KX-09, DEC-47.8): the narrow phone view of
// docs/reviews/increment-2-manual-sessions.md at 375 CSS pixels, by keyboard. The test reaches each
// control with Tab (tabTo) and activates it with page.keyboard: Enter, Space, the arrow keys or
// typing. A control that is not in the Tab order fails. No pointer, no locator.press or focus. The "Column" selector shows
// the count of each column. At 1280 CSS pixels the board shows four columns again.
import { type Locator, type Page, expect, test } from "@playwright/test";

import { expectVisibleFocus, tabTo } from "./manual-input";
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

// Reach a control with Tab, then press a key on it.
async function activate(page: Page, target: string | Locator, key = "Enter"): Promise<void> {
  await tabTo(page, target);
  await page.keyboard.press(key);
}

// Choose a column with the keyboard: Tab to the selector, then the arrow keys. A closed native
// select changes its option on ArrowDown and ArrowUp. Type-ahead is not used here: its buffer
// joins two quick choices into one search text.
async function chooseColumn(page: Page, label: string): Promise<void> {
  const select = page.getByLabel("Column", { exact: true });
  const options = await columnOptions(page);
  const target = options.findIndex((text) => text.startsWith(`${label} (`));
  const current = await select.evaluate((element) => (element as HTMLSelectElement).selectedIndex);
  await tabTo(page, select);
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
  await activate(page, "Create task");
  expect((await expectVisibleFocus(page, "the create form opened")).name).toBe("Title");
  await page.keyboard.type(title);
  const form = page.getByRole("form", { name: "Create task" });
  await tabTo(page, form.getByLabel("Responsible team"));
  await page.keyboard.type("Platform");
  await expect(form.getByRole("button", { name: "Create", exact: true })).toBeEnabled();
  await activate(page, form.getByRole("button", { name: "Create", exact: true }));
  await expect(notice(page, /^Task T-\d+ created\.$/)).toBeVisible();
  // KX-09: Create task gets the focus back when the form closes, also in the narrow view.
  expect((await expectVisibleFocus(page, "the create form closed")).name).toBe("Create task");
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
    await activate(page, "Show filters");
    await activate(page, page.getByRole("group", { name: "Responsible team" }).getByRole("checkbox", { name: "Data" }), "Space");
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (1)", "In Progress (0)", "Blocked (0)", "Done (0)"]);
    await activate(page, page.getByRole("button", { name: "Clear filters" }));
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (4)", "In Progress (1)", "Blocked (1)", "Done (0)"]);
  });

  await test.step("steps 5 and 6: the task page from the title link, then Back to board shows To Do", async () => {
    await waitIdle(page);
    await activate(page, card(column(page, "To Do"), agree).getByRole("link", { name: agree }));
    await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(agree)} \\(T-\\d+\\)$`) })).toBeVisible();
    await activate(page, page.getByRole("link", { name: "Back to board" }));
    await expect(column(page, "To Do")).toBeVisible();
    await expect(columnRegions(page)).toHaveCount(1);
  });

  await test.step("step 7: Move to In Progress: To Do (3) and In Progress (2)", async () => {
    await write(async () => {
      await activate(page, moveButton(page, "To Do", narrowCard, "In Progress"));
      await expect.poll(() => columnOptions(page)).toEqual(["To Do (3)", "In Progress (2)", "Blocked (1)", "Done (0)"]);
    });
  });

  await test.step("step 8: back to To Do from In Progress: the card is at the bottom of To Do", async () => {
    await chooseColumn(page, "In Progress");
    await write(async () => {
      await activate(page, moveButton(page, "In Progress", narrowCard, "To Do"));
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
        await activate(page, button);
        await expect.poll(() => titlesOf(page, "To Do")).toEqual(order);
      });
      // Known loss: a keyboard reorder loses the focus in Chromium (spec 063, Questions for David).
      // manual-m4-reorder-focus.spec.ts holds that check as test.fixme.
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
