// Packet 063: the known focus losses of manual session M1 (AT-31.1). Manual M1 step 1 says "The
// focus is always visible", and step 3 says "The focus stays visible". In the packet 063 runs the
// focus went to the page after each action below (spec 063, Questions for David, items 1 and 3).
// Packet 105 fixed them and removed the test.fixme marks. The checks did not change.
import { expect, test } from "@playwright/test";

import { expectVisibleFocus, tabTo } from "./manual-input";
import { holdRequest, moveButton, notice, openBoard, request, seedProject, signedInPage, stamp, waitIdle } from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

test("Create project gives the focus to the open form (AT-31.1 step 1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  await tabTo(b.page, "Projects", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("heading", { level: 2, name: "Projects" })).toBeVisible();
  await tabTo(b.page, "Create project", { boundary: "navigation to Projects" });
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("form", { name: "Create project" })).toBeVisible();
  await expectVisibleFocus(b.page, "after Create project");
  await b.context.close();
});

test("Create on the project form keeps a visible focus (AT-31.1 step 1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  const name = `Focus project ${stamp()}`;
  await tabTo(b.page, "Projects", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Create project", { boundary: "navigation to Projects" });
  await b.page.keyboard.press("Enter");
  await tabTo(b.page, "Name", { boundary: "known gap: the open form has no focus" });
  await b.page.keyboard.type(name);
  await tabTo(b.page, "Create");
  await b.page.keyboard.press("Enter");
  await expect(notice(b.page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
  await expectVisibleFocus(b.page, "after Create on the project form");
  await b.context.close();
});

test("Move to that changes the column keeps a visible focus (AT-31.1 step 3)", async ({ browser }) => {
  const word = stamp();
  const title = `Focus move ${word}`;
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus board ${word}`, { todo: [title] });
  await openBoard(b.page, project);
  await waitIdle(b.page);
  await tabTo(b.page, moveButton(b.page, "To Do", title, "In Progress"), { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await expect(card(column(b.page, "In Progress"), title)).toBeVisible();
  await expectVisibleFocus(b.page, "after Move to In Progress");
  await b.context.close();
});

test("Save on the task page keeps a visible focus (AT-31.1 step 4)", async ({ browser }) => {
  const word = stamp();
  const title = `Focus save ${word}`;
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus task ${word}`, { todo: [title] });
  await b.page.goto(`/tasks/${project.tasks[title].id}`);
  await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(`) })).toBeVisible();
  await tabTo(b.page, "Edit", { boundary: "page load" });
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

// Round 4: the Enter on Create of the task form. While the create runs, the board disables the
// focused Create button, and the focus goes to the page until the form closes. Then Create task
// gets the focus back (KX-09). The test holds the create request, so the pending state is stable.
test("the pending create keeps a visible focus (AT-31.1 step 2, AT-31.4 step 3)", async ({ browser }) => {
  const word = stamp();
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus create ${word}`, { todo: [`Focus first ${word}`] });
  await openBoard(b.page, project);
  await waitIdle(b.page);
  await tabTo(b.page, "Create task", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await b.page.keyboard.type(`Focus pending ${word}`);
  const form = b.page.getByRole("form", { name: "Create task" });
  await expect(form.getByRole("button", { name: "Create", exact: true })).toBeEnabled();
  const held = await holdRequest(b.page, request("POST", /^\/api\/v1\/tasks$/));
  await tabTo(b.page, form.getByRole("button", { name: "Create", exact: true }));
  await b.page.keyboard.press("Enter");
  await held.reached;
  await expectVisibleFocus(b.page, "during the pending create");
  held.release();
  // Packet 105: the held create ends before the route goes, as in manual-m5-held.spec.ts. Without
  // this wait, the route continues after the unroute and fails with "Route is already handled".
  // The form names no team, so the server refuses the create. Any answer ends the pending state.
  await expect(form.getByRole("button", { name: "Create", exact: true })).not.toHaveAttribute("aria-disabled");
  await held.stop();
  await b.context.close();
});

// Round 4: Edit on the task page. The editor opens, and the focus goes to the page.
test("Edit opens the editor with a visible focus (AT-31.1 step 4)", async ({ browser }) => {
  const word = stamp();
  const title = `Focus edit ${word}`;
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(b.page, `Focus editor ${word}`, { todo: [title] });
  await b.page.goto(`/tasks/${project.tasks[title].id}`);
  await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(`) })).toBeVisible();
  await tabTo(b.page, "Edit", { boundary: "page load" });
  await b.page.keyboard.press("Enter");
  await expect(b.page.getByRole("form", { name: "Edit task" })).toBeVisible();
  await expectVisibleFocus(b.page, "after Edit");
  await b.context.close();
});
