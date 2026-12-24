// Packet 063: the focus after a keyboard reorder (AT-31.4 step 9 and AT-31.7 step 4 of
// docs/reviews/increment-2-manual-sessions.md). The manual script expects the focus to stay on
// a reorder control of the card. In Chromium, every keyboard reorder (Up, Down, Top and Bottom, at
// 1280 and at 375 CSS pixels) loses the focus to the page in the packet 063 runs. Likely cause:
// during its own write the board sets `disabled` on every card button (ReorderControls.tsx,
// BoardColumn.tsx), also on the focused one, and Chromium takes the focus away from an element that
// becomes disabled. Background work uses aria-disabled instead and keeps the focus (packet 029).
// Packet 105 makes the buttons inactive (aria-disabled) during the write, gives the focus back to
// the moved button, and removed the test.fixme (spec 063, Questions for David, item 1).
import { expect, test } from "@playwright/test";

import { note, tabTo } from "./manual-input";
import { PHONE, WIDE, openBoard, reorderButton, seedProject, settledPage, stamp, titlesOf, waitIdle } from "./manual-support";
import { USERS } from "./support";

for (const [label, viewport] of [["1280", WIDE], ["375", PHONE]] as const) {
  test(`Up, Down, Top and Bottom by keyboard keep the focus on the reorder control at ${label} CSS pixels (AT-31.4, AT-31.7)`, async ({ browser }) => {
    const word = stamp();
    const [first, second, third] = [`First focus ${word}`, `Second focus ${word}`, `Third focus ${word}`];
    // Packet 105: the focus now stays on the card, so the next press comes at once. The own board
    // frame of each reorder starts a background reload, and a press during it does nothing (packet
    // 029). So each step waits for that reload, as the M1 to M4 journeys do (settleAfterWrite).
    const b = await settledPage(browser, USERS.contributor, viewport);
    const project = await seedProject(b.page, `Focus check ${word}`, { todo: [first, second, third] });
    await openBoard(b.page, project);
    const steps = [
      ["down", [first, third, second]],
      ["up", [first, second, third]],
      ["to top", [second, first, third]],
      ["to bottom", [first, third, second]],
    ] as const;
    for (const [action, order] of steps) {
      const button = reorderButton(b.page, "To Do", second, action);
      await waitIdle(b.page);
      await tabTo(b.page, button, { boundary: "page load, or the reorder focus gap of this case" });
      const since = Date.now();
      await b.page.keyboard.press("Enter");
      await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(order);
      const focused = await button.evaluate((element) => element === document.activeElement);
      note(`${label} px, after ${action}: ${focused ? "the focus stays on the button" : "the focus is lost"}`);
      expect.soft(focused, `the focus after ${action}`).toBe(true);
      await b.settle(since);
    }
    await b.context.close();
  });
}
