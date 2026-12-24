// Packet 078, AT-96.1 (C, KX-10): in a real browser, with the keyboard only, Move up, Move down,
// Move to top and Move to bottom each move the card. The test reaches each button with Tab and
// activates it with Enter or Space. A counter proves that no pointer press and no drag happened.
// After each reorder, the board shows the new order and the server stores it.
// The focus after a keyboard reorder was a known gap until packet 105. manual-m4-reorder-focus.spec.ts
// checks it. Each Tab walk still names the boundary, which only allows the page focus. This test does
// not check the focus.
import { expect, test } from "@playwright/test";

import { countInput, inputOf, resetInput, tabTo } from "./manual-input";
import { WIDE, openBoard, reorderButton, seedProject, signedInPage, stamp, storedTitles, titlesOf, waitIdle } from "./manual-support";
import { USERS } from "./support";

const PAGE_LOAD = "the page load of the board";
const GAP_REORDERED = "known gap: a keyboard reorder takes the focus away (manual-m4-reorder-focus)";

test("AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card", async ({ browser }) => {
  const word = stamp();
  const [first, second, third] = [`First key ${word}`, `Second key ${word}`, `Third key ${word}`];
  const b = await signedInPage(browser, USERS.contributor, WIDE, countInput);
  const project = await seedProject(b.page, `Keyboard reorder ${word}`, { todo: [first, second, third] });
  await openBoard(b.page, project);
  await resetInput(b.page);
  const steps = [
    ["down", "Enter", [first, third, second]],
    ["up", "Space", [first, second, third]],
    ["to top", "Enter", [second, first, third]],
    ["to bottom", "Space", [first, third, second]],
  ] as const;
  let boundary = PAGE_LOAD;
  for (const [action, key, order] of steps) {
    await waitIdle(b.page);
    await tabTo(b.page, reorderButton(b.page, "To Do", second, action), { boundary });
    await b.page.keyboard.press(key);
    await expect.poll(() => titlesOf(b.page, "To Do"), { message: `the board after ${action}` }).toEqual([...order]);
    await expect.poll(() => storedTitles(b.page, project.id, "todo"), { message: `the stored order after ${action}` }).toEqual([...order]);
    boundary = GAP_REORDERED;
  }
  expect(await inputOf(b.page), "no pointer press and no drag, and no page load").toEqual({ pointer: 0, drag: 0 });
  await b.context.close();
});
