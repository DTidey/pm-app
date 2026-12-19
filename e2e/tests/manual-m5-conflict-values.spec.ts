// Packet 063: the current values in the editor after a Save conflict (M5 "Conflicts (409)", task
// page "Save", of docs/reviews/increment-2-manual-sessions.md). The conflict message says "The
// current values are shown. Your changes are kept." The round 2 brief reads this as the current
// title of A in the editor form, next to the draft of B. In the packet 063 runs the page heading
// showed the title of A, but the form showed no current value: after the 409 the form takes the
// current task as its base, and the page reloads the task, so its "Current values" list is empty.
// The fix needs application code, which packet 063 does not change (spec 063, Questions for
// David). The case stays test.fixme until a packet fixes it. Remove the fixme to run the check.
import { expect, test } from "@playwright/test";

import { WIDE, renameTask, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

test.fixme("after a Save conflict, the editor form shows the current title of A next to the draft of B", async ({ browser }) => {
  const word = stamp();
  const title = `Values task ${word}`;
  const a = await signedInPage(browser, USERS.owner);
  // The live socket of B is closed, so only the 409 tells B about the change of A.
  const b = await signedInPage(browser, USERS.contributor, WIDE, async (context) => {
    await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
      void route.close({ code: 1011, reason: "blocked by the test" });
    });
  });
  const project = await seedProject(a.page, `Values check ${word}`, { todo: [title] });
  const task = project.tasks[title].id;
  await b.page.goto(`/tasks/${task}`);
  await b.page.getByRole("button", { name: "Edit" }).click();
  const form = b.page.getByRole("form", { name: "Edit task" });
  await form.getByLabel("Title").fill(`Draft of B ${word}`);
  await renameTask(a.page, task, `Title of A ${word}`);
  await form.getByRole("button", { name: "Save" }).click();
  await expect(form.getByRole("alert")).toContainText("The current values are shown.");
  await expect(form.getByLabel("Title")).toHaveValue(`Draft of B ${word}`);
  await expect(form.getByText(`Title of A ${word}`)).toBeVisible();
  await a.context.close();
  await b.context.close();
});
