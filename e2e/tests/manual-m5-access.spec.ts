// Packet 063, manual session M5 (AT-136.1), "Access loss": a real role change. The service
// administrator sets the role of the Contributor user to Portfolio viewer. The open board of that
// user closes at once with the access message, and no write control stays. The role always goes
// back to Contributor, also when a check fails, so later tests keep the synthetic roles.
import { type Page, expect, test } from "@playwright/test";

import { moveButton, openBoard, reorderButton, seedProject, signedInPage, stamp, waitIdle } from "./manual-support";
import { USERS, card, column } from "./support";

function columnRegions(page: Page) {
  return page.getByRole("region", { name: /^(To Do|In Progress|Blocked|Done) \(\d+\)$/ });
}

async function setRole(admin: Page, role: string): Promise<void> {
  await admin.goto("/admin/users");
  const select = admin.getByLabel("Role for contributor", { exact: true });
  await expect(select).toBeVisible();
  if ((await select.evaluate((element) => (element as HTMLSelectElement).selectedOptions[0]?.text)) === role) {
    return;
  }
  await select.selectOption({ label: role });
  await admin.getByRole("button", { name: "Save role for contributor", exact: true }).click();
  await expect(admin.getByRole("status").filter({ hasText: `contributor is now ${role}.` })).toBeVisible();
}

test("M5 access loss (AT-136.1): a role change to Portfolio viewer closes the open board of the user", async ({ browser }) => {
  const word = stamp();
  const a = await signedInPage(browser, USERS.owner);
  const title = `Agree list ${word}`;
  // Round 7: a second card in the same column, so a reorder control can be on.
  const second = `Style guide ${word}`;
  const project = await seedProject(a.page, `Access check ${word}`, { todo: [title, second] });
  // The write controls are on: a Move to button of the first card and the Up button of the second
  // card are visible and enabled (toBeEnabled() also fails on aria-disabled).
  const expectWriteControls = async () => {
    await waitIdle(b.page);
    const moveTo = moveButton(b.page, "To Do", title, "In Progress");
    const up = reorderButton(b.page, "To Do", second, "up");
    for (const control of [moveTo, up]) {
      await expect(control).toBeVisible();
      await expect(control).toBeEnabled();
    }
  };
  const b = await signedInPage(browser, USERS.contributor);
  const c = await signedInPage(browser, USERS.admin);
  await openBoard(b.page, project);
  // Before the change: the board of B is live, with the four columns, the card and its controls.
  await expect(b.page.getByText("Live", { exact: true })).toBeVisible();
  await expect(columnRegions(b.page)).toHaveCount(4);
  await expect(card(column(b.page, "To Do"), title)).toBeVisible();
  await expectWriteControls();
  try {
    await test.step("step 1: the administrator sets the role to Portfolio viewer", async () => {
      await setRole(c.page, "Portfolio viewer");
    });
    await test.step("step 2: the board of the user closes with the access message and no write control", async () => {
      // No reload: the open board itself must close. The alert is the positive check, and the card,
      // the columns and the write controls that showed before are gone.
      await expect(b.page.getByRole("alert")).toHaveText("You do not have access to this board.");
      await expect(b.page.getByText(title)).toHaveCount(0);
      await expect(columnRegions(b.page)).toHaveCount(0);
      await expect(b.page.getByRole("group", { name: /^Move T-\d+ to$/ })).toHaveCount(0);
      await expect(b.page.getByRole("group", { name: /^Reorder T-\d+$/ })).toHaveCount(0);
      await expect(b.page.getByRole("button", { name: "Create task" })).toHaveCount(0);
    });
  } finally {
    await test.step("step 3: the role goes back to Contributor", async () => {
      await setRole(c.page, "Contributor");
    });
  }
  await test.step("step 3: after a reload, the board shows again with its write controls", async () => {
    await b.page.reload();
    await expect(card(column(b.page, "To Do"), title)).toBeVisible();
    await expectWriteControls();
    await expect(b.page.getByRole("button", { name: "Create task" })).toBeVisible();
  });
  await a.context.close();
  await b.context.close();
  await c.context.close();
});
