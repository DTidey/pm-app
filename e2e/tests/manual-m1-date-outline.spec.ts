// Packet 105 (spec 063, Questions for David, item 2, AT-31.1): Chromium moves the focus of a native
// date field to a segment in its own shadow tree, so the field does not match :focus-visible. The
// rule `input[type="date"]:focus-within` of web/src/styles/index.css gives it the page outline:
// 3 pixels, solid, in the ring colour, as every other control has.
import { expect, test } from "@playwright/test";

import { focusOf, tabTo } from "./manual-input";
import { signedInPage } from "./manual-support";
import { USERS } from "./support";

test("the date fields of the project form show the page outline on keyboard focus (AT-31.1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  await tabTo(b.page, "Projects", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Create project", { boundary: "navigation to Projects" });
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("form", { name: "Create project" })).toBeVisible();
  const outlineOf = (label: string) =>
    b.page.getByLabel(label).evaluate((element) => {
      const style = getComputedStyle(element);
      return { focused: element.matches(":focus-within"), style: style.outlineStyle, width: style.outlineWidth };
    });
  for (const label of ["Start date (optional)", "Target date (optional)"]) {
    const focus = await tabTo(b.page, label);
    expect(focus.dateField, `${label} is a native date field`).toBe(true);
    expect(await outlineOf(label), `the outline of ${label}`).toEqual({ focused: true, style: "solid", width: "3px" });
  }
  expect((await focusOf(b.page)).body).toBe(false);
  await b.context.close();
});
