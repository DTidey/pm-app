// Packet 063, round 4: the focus after "Clear filters" in manual session M3 (AT-31.4 step 4, by
// keyboard only). The button shows only while a filter is active, so the clear removes it, and
// the focus goes to the page. The next Tab starts at the start of the page. A fix needs
// application code, which packet 063 does not change (spec 063, Questions for David). The case
// stays test.fixme until a packet fixes it. Remove the fixme to run the check.
import { expect, test } from "@playwright/test";

import { expectVisibleFocus, tabTo } from "./manual-input";
import { PHONE, openBoard, seedProject, signedInPage, stamp, waitIdle } from "./manual-support";
import { USERS } from "./support";

test.fixme("Clear filters keeps a visible focus (AT-31.4 step 4)", async ({ browser }) => {
  const word = stamp();
  const b = await signedInPage(browser, USERS.contributor, PHONE);
  const project = await seedProject(b.page, `Focus filter ${word}`, { todo: [`Agree list ${word}`, `Style guide ${word}`], data: [`Style guide ${word}`] });
  await openBoard(b.page, project);
  await waitIdle(b.page);
  await tabTo(b.page, "Show filters", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, b.page.getByRole("group", { name: "Responsible team" }).getByRole("checkbox", { name: "Data" }));
  await b.page.keyboard.press("Space");
  const clear = b.page.getByRole("button", { name: "Clear filters" });
  await expect(clear).toBeVisible();
  await tabTo(b.page, clear);
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByText("No filters.")).toBeVisible();
  await expectVisibleFocus(b.page, "after Clear filters");
  await b.context.close();
});
