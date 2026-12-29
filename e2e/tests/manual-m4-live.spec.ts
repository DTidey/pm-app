// Packet 063, manual session M4 (AT-31.7, P, UX-01, R-051) and its live part of M7 (AT-136.9):
// user B works on the board and on the task page while user A changes the same board and task.
// The test checks what a screen reader would get: the polite live regions (role=status) hold the
// announcements, and the focus and the typed text stay. A real screen reader stays a manual
// check (spec 063): the test cannot hear what the screen reader says.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import { announcements, boardChanges, expectNewAnnouncement, expectPolite, recordAnnouncements, recordBoardChanges } from "./manual-announce";
import { focusOf, pressAcross, tabTo } from "./manual-input";
import {
  WIDE,
  clickUntilSent,
  moveButton,
  observeFor,
  openBoard,
  recordBoardReads,
  request,
  seedProject,
  settledPage,
  signedInPage,
  stamp,
  statusText,
  titlesOf,
  waitIdle,
} from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

// The live socket of B passes through the test unchanged. The test counts the column frames.
async function countFrames(context: BrowserContext): Promise<() => number> {
  let frames = 0;
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const server = route.connectToServer();
    route.onMessage((message) => server.send(message));
    server.onMessage((message) => {
      if ((JSON.parse(String(message)) as { type?: string }).type === "column.changed") {
        frames += 1;
      }
      route.send(message);
    });
  });
  return () => frames;
}

async function boardState(page: Page): Promise<string> {
  const columns = await Promise.all(["To Do", "In Progress", "Blocked"].map((label) => titlesOf(page, label)));
  return JSON.stringify({ columns, status: await statusText(page) });
}

test("M4 (AT-31.7, AT-136.9): live changes of A never move the focus of B, never interrupt a drag and keep the typed text", async ({
  browser,
}) => {
  const word = stamp();
  const [agree, style, manual, narrowCard] = [`Agree list ${word}`, `Style guide ${word}`, `Manual live ${word}`, `Narrow live ${word}`];
  const [templates, archive] = [`Templates ${word}`, `Archive ${word}`];
  const a = await settledPage(browser, USERS.owner);
  let frames: () => number = () => 0;
  const b = await signedInPage(browser, USERS.contributor, WIDE, async (context) => {
    frames = await countFrames(context);
  });
  const project = await seedProject(a.page, `Live check ${word}`, {
    todo: [agree, style, manual, narrowCard],
    in_progress: [templates],
    blocked: [archive],
  });
  const manualId = project.tasks[manual].display_id;
  await openBoard(a.page, project);
  await openBoard(b.page, project);
  await expect(b.page.getByText("Live", { exact: true })).toBeVisible();
  const reads = recordBoardReads(b.page);
  // A moves a card by a click. The own move of A comes back to A as a live frame, and the
  // background reload ignores a click. So A acts on a quiet board and waits for that reload.
  // Packet 143: a frame of a write of B can start a reload just after the board looked quiet, so
  // the test confirms that the click sent the move, and clicks again only if it did not.
  const moveByA = async (from: string, title: string, to: string) => {
    await a.quiet();
    const since = Date.now();
    await clickUntilSent(a.page, moveButton(a.page, from, title, to), request("POST", /^\/api\/v1\/tasks\/[^/]+\/move$/), a.quiet);
    await expect(card(column(a.page, to), title)).toBeVisible();
    await a.settle(since);
  };

  await test.step("step 1: B holds a drag, A moves a card: the board of B does not change for 3 s", async () => {
    const dragged = card(column(b.page, "To Do"), style);
    // No drag starts while background work runs (boardDrag.ts): wait until the board is idle.
    await waitIdle(b.page);
    // The press lands on the card ID text, which has no control, so no button takes the focus.
    await dragged.getByText(project.tasks[style].display_id, { exact: true }).hover();
    await b.page.mouse.down();
    await dragged.hover({ position: { x: 12, y: 12 } });
    await column(b.page, "In Progress").hover();
    await column(b.page, "In Progress").hover({ position: { x: 30, y: 30 } });
    await expect(dragged).toHaveClass(/dragging/);
    const before = await boardState(b.page);
    const [framesBefore, readsBefore] = [frames(), reads.count()];
    // Round 3: a recorder of the board columns starts before the move of A, so a short change
    // between the move and the start of the window still counts.
    await recordBoardChanges(b.page);
    // Round 7: "No announcement interrupts it": the live-region recorder starts before A selects
    // Blocked and runs until B drops. It must record no announcement in that time.
    await recordAnnouncements(b.page);
    await moveByA("To Do", agree, "Blocked");
    await expect.poll(() => frames(), { message: "the column frame reached B" }).toBeGreaterThan(framesBefore);
    const seen = await observeFor(3_000, () => boardState(b.page));
    expect(new Set(seen), "the board and the status of B during the drag").toEqual(new Set([before]));
    expect(reads.count(), "no board read of B during the drag").toBe(readsBefore);
    expect(await boardChanges(b.page), "no change of the board columns of B during the drag").toBe(0);
    await expect(dragged).toHaveClass(/dragging/);
  });

  await test.step("step 2: B drops in In Progress: the board shows the drop and the move of A, the focus stays", async () => {
    expect((await announcements(b.page)).filter((text) => text !== ""), "no announcement from the move of A until the drop").toEqual([]);
    // The pointer press on the card text took the focus away from any control, so the focus is on
    // the page during the drag. "The focus does not jump" means that it stays there after the drop.
    const focus = await focusOf(b.page);
    expect(focus.body, "the focus during the pointer drag").toBe(true);
    await column(b.page, "In Progress").hover();
    await b.page.mouse.up();
    await expect(card(column(b.page, "In Progress"), style)).toBeVisible();
    await expect(card(column(b.page, "Blocked"), agree)).toBeVisible();
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual([manual, narrowCard]);
    expect(await focusOf(b.page), "the focus of B after the drop").toEqual(focus);
  });

  await test.step("step 3: the focus of B on Down stays when A moves a card to the bottom of To Do", async () => {
    await tabTo(b.page, `Move ${manualId} down`, { boundary: "the pointer drop of step 2 left the focus on the page" });
    await moveByA("Blocked", archive, "To Do");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual([manual, narrowCard, archive]);
    expect((await focusOf(b.page)).name, "the focus of B after the live move").toBe(`Move ${manualId} down`);
  });

  await test.step("step 4: Enter on Down: the polite status says moved down", async () => {
    await recordAnnouncements(b.page);
    await pressAcross(b.page, "Enter", "known gap: a keyboard reorder loses the focus (manual-m4-reorder-focus.spec.ts)");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual([narrowCard, manual, archive]);
    await expectNewAnnouncement(b.page, 0, `${manualId} moved down.`);
    // The manual script expects the focus on a reorder control of the card. In Chromium a keyboard
    // reorder lost the focus until packet 105 (spec 063, Questions for David).
    // manual-m4-reorder-focus.spec.ts checks it.
  });

  const form = b.page.getByRole("form", { name: "Edit task" });
  const title = form.getByLabel("Title");
  const draft = `Draft of B ${word}`;
  await test.step("step 5: B types in the editor, A moves the task: the text and the focus stay, Changed by is polite", async () => {
    await card(column(b.page, "In Progress"), templates).getByRole("link", { name: templates }).click();
    await b.page.getByRole("button", { name: "Edit" }).click();
    await title.click();
    await b.page.keyboard.press("ControlOrMeta+A");
    await b.page.keyboard.type(draft);
    await expect(title).toBeFocused();
    await expect(form.getByRole("status").filter({ hasText: "Changed by" })).toHaveCount(0);
    const since = (await announcements(b.page)).length;
    await moveByA("In Progress", templates, "Blocked");
    await expect(b.page.getByRole("definition").filter({ hasText: /^Blocked$/ })).toBeVisible();
    await expectNewAnnouncement(b.page, since, "Changed by owner.");
    await expect(title).toHaveValue(draft);
    await expect(title).toBeFocused();
  });

  await test.step("step 6: A changes the title on its task page: the same outcome", async () => {
    const renamed = `Templates renamed ${word}`;
    const since = (await announcements(b.page)).length;
    await card(column(a.page, "Blocked"), templates).getByRole("link", { name: templates }).click();
    await a.page.getByRole("button", { name: "Edit" }).click();
    await a.page.getByRole("form", { name: "Edit task" }).getByLabel("Title").fill(renamed);
    await a.page.getByRole("form", { name: "Edit task" }).getByRole("button", { name: "Save" }).click();
    await expect(a.page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
    const heading = new RegExp(`^${escapeRegExp(renamed)} \\(T-\\d+\\)$`);
    await expect(b.page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
    // The polite region still holds the notice. Packet 105 puts a new node in the region for each
    // change (spec 063, Questions for David). manual-m4-announce.spec.ts checks the announcement.
    expect(since, "the announcements before the change of A").toBeGreaterThan(0);
    await expectPolite(b.page, "Changed by owner.");
    await expect(title).toHaveValue(draft);
    await expect(title).toBeFocused();
  });

  await test.step("step 7: B selects Cancel", async () => {
    await form.getByRole("button", { name: "Cancel" }).click();
    await expect(form).toHaveCount(0);
  });

  await a.context.close();
  await b.context.close();
});
