// Packet 063, manual session M3 (AT-31.4, C, KX-09, DEC-47.8): the narrow phone view of
// docs/reviews/increment-2-manual-sessions.md at 375 CSS pixels, by keyboard. The test reaches each
// control with Tab (tabTo) and activates it with page.keyboard: Enter, Space, the arrow keys or
// typing. A control that is not in the Tab order fails. No pointer, no locator.press or focus. The "Column" selector shows
// the count of each column. At 1280 CSS pixels the board shows four columns again.
import { type Locator, type Page, expect, test } from "@playwright/test";

import { expectVisibleFocus, press, pressAcross, tabTo } from "./manual-input";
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

// The boundaries where the focus can be on the page before the next Tab (round 4).
const PAGE_LOAD = "the page load of the board";
const TO_TASK = "navigation to the task page";
const TO_BOARD = "navigation back to the board";
const GAP_MOVED = "known gap: the moved card takes its focused button away";
const GAP_REORDER = "known gap: a keyboard reorder loses the focus (manual-m4-reorder-focus.spec.ts)";
const GAP_CREATE_PENDING = "known gap: the pending create disables the focused Create button";
const GAP_CLEARED = "known gap: Clear filters removes its own button (manual-m3-focus.spec.ts)";

interface Activation {
  key?: string;
  // The boundary before the Tab, when the focus can be on the page.
  from?: string;
  // The boundary after the key: a navigation or a known gap. Without it, the focus must stay visible.
  across?: string;
}

// Reach a control with Tab, then press a key on it. Round 4: after the key, an element must have
// a visible focus, unless the call names a boundary.
async function activate(page: Page, target: string | Locator, activation: Activation = {}): Promise<void> {
  const key = activation.key ?? "Enter";
  await tabTo(page, target, { boundary: activation.from });
  if (activation.across === undefined) {
    await press(page, key);
  } else {
    await pressAcross(page, key, activation.across);
  }
}

// Choose a column with the keyboard: Tab to the selector, then the arrow keys. A closed native
// select changes its option on ArrowDown and ArrowUp. Type-ahead is not used here: its buffer
// joins two quick choices into one search text.
async function chooseColumn(page: Page, label: string, from?: string): Promise<void> {
  const select = page.getByLabel("Column", { exact: true });
  const options = await columnOptions(page);
  const target = options.findIndex((text) => text.startsWith(`${label} (`));
  const current = await select.evaluate((element) => (element as HTMLSelectElement).selectedIndex);
  await tabTo(page, select, { boundary: from });
  for (let step = 0; step < Math.abs(target - current); step += 1) {
    await press(page, target > current ? "ArrowDown" : "ArrowUp");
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
  // Round 4: the Platform option exists before the typing, and the select holds its value after it.
  const team = form.getByLabel("Responsible team");
  const platform = team.getByRole("option", { name: "Platform", exact: true });
  await expect(platform).toHaveCount(1);
  const value = await platform.evaluate((element) => (element as HTMLOptionElement).value);
  await tabTo(page, team);
  await page.keyboard.type("Platform");
  await expect(team).toHaveValue(value);
  await expect(form.getByRole("button", { name: "Create", exact: true })).toBeEnabled();
  await activate(page, form.getByRole("button", { name: "Create", exact: true }), { across: GAP_CREATE_PENDING });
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
  // Round 4: the set-up of the manual script. Style guide and Archive have the team Data, and
  // Done holds one recent card.
  const project = await seedProject(b.page, `Phone check ${word}`, {
    todo: [agree, style, manual],
    in_progress: [`Templates ${word}`],
    blocked: [`Archive ${word}`],
    done: [`Hosting ${word}`],
    data: [style, `Archive ${word}`],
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
    expect(await columnOptions(page)).toEqual(["To Do (3)", "In Progress (1)", "Blocked (1)", "Done (1)"]);
  });

  await test.step("step 2: each column by the selector, with its count of cards", async () => {
    for (const [index, [label, count]] of ([["In Progress", 1], ["Blocked", 1], ["Done", 1], ["To Do", 3]] as const).entries()) {
      await chooseColumn(page, label, index === 0 ? PAGE_LOAD : undefined);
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
    await activate(page, page.getByRole("group", { name: "Responsible team" }).getByRole("checkbox", { name: "Data" }), { key: "Space" });
    // The Data cards: Style guide in To Do and Archive in Blocked.
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (1)", "In Progress (0)", "Blocked (1)", "Done (0)"]);
    await activate(page, page.getByRole("button", { name: "Clear filters" }), { across: GAP_CLEARED });
    await expect.poll(() => columnOptions(page)).toEqual(["To Do (4)", "In Progress (1)", "Blocked (1)", "Done (1)"]);
  });

  await test.step("steps 5 and 6: the task page from the title link, then Back to board shows To Do", async () => {
    await waitIdle(page);
    await activate(page, card(column(page, "To Do"), agree).getByRole("link", { name: agree }), { from: GAP_CLEARED, across: TO_TASK });
    await expect(page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(agree)} \\(T-\\d+\\)$`) })).toBeVisible();
    await activate(page, page.getByRole("link", { name: "Back to board" }), { from: TO_TASK, across: TO_BOARD });
    await expect(column(page, "To Do")).toBeVisible();
    await expect(columnRegions(page)).toHaveCount(1);
  });

  await test.step("step 7: Move to In Progress: To Do (3) and In Progress (2)", async () => {
    await write(async () => {
      await activate(page, moveButton(page, "To Do", narrowCard, "In Progress"), { from: TO_BOARD, across: GAP_MOVED });
      await expect.poll(() => columnOptions(page)).toEqual(["To Do (3)", "In Progress (2)", "Blocked (1)", "Done (1)"]);
    });
  });

  await test.step("step 8: back to To Do from In Progress: the card is at the bottom of To Do", async () => {
    await chooseColumn(page, "In Progress", GAP_MOVED);
    await write(async () => {
      await activate(page, moveButton(page, "In Progress", narrowCard, "To Do"), { across: GAP_MOVED });
      await expect.poll(() => columnOptions(page)).toContain("To Do (4)");
    });
    await chooseColumn(page, "To Do", GAP_MOVED);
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
        // The first reorder starts from the select, which kept a visible focus. Each reorder then
        // loses the focus (the known gap), so the next one starts at that boundary.
        await activate(page, button, { from: action === "up" ? undefined : GAP_REORDER, across: GAP_REORDER });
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
