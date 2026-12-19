// Packet 063: the known focus losses of manual session M1 (AT-31.1). Manual M1 step 1 says "The
// focus is always visible", and step 3 says "The focus stays visible". In the packet 063 runs the
// focus went to the page after each action below. A fix needs application code, which packet 063
// does not change (spec 063, Questions for David). Each case stays test.fixme until a packet fixes
// it. Remove the fixme to run the check. The main M1 test keeps its other focus checks.
import { expect, test } from "@playwright/test";

import { expectVisibleFocus, tabTo } from "./manual-input";
import { moveButton, notice, openBoard, seedProject, signedInPage, stamp, waitIdle } from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

test.fixme("Create project gives the focus to the open form (AT-31.1 step 1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  await tabTo(b.page, "Projects");
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("heading", { level: 2, name: "Projects" })).toBeVisible();
  await tabTo(b.page, "Create project");
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("form", { name: "Create project" })).toBeVisible();
  await expectVisibleFocus(b.page, "after Create project");
  await b.context.close();
});

test.fixme("Create on the project form keeps a visible focus (AT-31.1 step 1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  const name = `Focus project ${stamp()}`;
  await tabTo(b.page, "Projects");
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Create project");
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Name");
  await b.page.keyboard.type(name);
  await tabTo(b.page, "Create");
  await b.page.keyboard.press("Enter");
  await expect(notice(b.page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
  await expectVisibleFocus(b.page, "after Create on the project form");
  await b.context.close();
});

test.fixme("Move to that changes the column keeps a visible focus (AT-31.1 step 3)", async ({ browser }) => {
  const word = stamp();
  const title = `Focus move ${word}`;
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus board ${word}`, { todo: [title] });
  await openBoard(b.page, project);
  await waitIdle(b.page);
  await tabTo(b.page, moveButton(b.page, "To Do", title, "In Progress"));
  await b.page.keyboard.press("Enter");
  await expect(card(column(b.page, "In Progress"), title)).toBeVisible();
  await expectVisibleFocus(b.page, "after Move to In Progress");
  await b.context.close();
});

test.fixme("Save on the task page keeps a visible focus (AT-31.1 step 4)", async ({ browser }) => {
  const word = stamp();
  const title = `Focus save ${word}`;
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus task ${word}`, { todo: [title] });
  await b.page.goto(`/tasks/${project.tasks[title].id}`);
  await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(`) })).toBeVisible();
  await tabTo(b.page, "Edit");
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Title");
  await b.page.keyboard.press("ControlOrMeta+A");
  await b.page.keyboard.type(`${title} saved`);
  await tabTo(b.page, "Save");
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
  await expectVisibleFocus(b.page, "after Save on the task page");
  await b.context.close();
});
