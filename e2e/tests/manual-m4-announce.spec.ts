// Packet 063: the announcement of a second change (AT-31.7 step 6 of
// docs/reviews/increment-2-manual-sessions.md). B types in the editor. A changes the task twice.
// The manual script expects the "Changed by" notice to be announced politely after each change.
// In the packet 063 runs the second change of the same user left the text "Changed by owner."
// unchanged, so the status region did not change and a screen reader gets no new announcement.
// The fix needs application code, which packet 063 does not change (spec 063, Questions for
// David). The case stays test.fixme until a packet fixes it. Remove the fixme to run the check.
import { expect, test } from "@playwright/test";

import { announcements, expectNewAnnouncement, recordAnnouncements } from "./manual-announce";
import { moveTask, renameTask, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS, escapeRegExp } from "./support";

test.fixme("a second change of the same user is announced again in the editor of B (AT-31.7 step 6)", async ({ browser }) => {
  const word = stamp();
  const title = `Announce task ${word}`;
  const a = await signedInPage(browser, USERS.owner);
  const b = await signedInPage(browser, USERS.contributor);
  const project = await seedProject(a.page, `Announce check ${word}`, { todo: [title] });
  const task = project.tasks[title].id;
  await b.page.goto(`/tasks/${task}`);
  await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(`) })).toBeVisible();
  await b.page.getByRole("button", { name: "Edit" }).click();
  const field = b.page.getByRole("form", { name: "Edit task" }).getByLabel("Title");
  await field.click();
  await b.page.keyboard.type(" draft");
  await recordAnnouncements(b.page);
  await moveTask(a.page, task, "blocked");
  await expectNewAnnouncement(b.page, 0, "Changed by owner.");
  const since = (await announcements(b.page)).length;
  await renameTask(a.page, task, `Announce renamed ${word}`);
  await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^Announce renamed ${word} \\(`) })).toBeVisible();
  await expectNewAnnouncement(b.page, since, "Changed by owner.");
  await expect(field).toBeFocused();
  await a.context.close();
  await b.context.close();
});
