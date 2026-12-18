// Packet 063, manual session M5 (AT-136.1), "Conflicts (409)": user B acts on a stale card or a
// stale editor. Two things refresh the board of B before it acts, so the test stops both:
// - The live socket of B is closed by the test, so the board shows "Reconnecting.".
// - Window focus: A and B are separate browser contexts. Playwright gives each page its own focus,
//   so a change in A fires no focus event in B. The test checks that B read no board before it acted.
// The test holds the write of B for 3 seconds, so the pending state shows before the conflict.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import {
  type Held,
  WIDE,
  holdRequest,
  moveButton,
  moveTask,
  observeFor,
  openBoard,
  recordBoardReads,
  renameTask,
  reorderButton,
  request,
  seedProject,
  signedInPage,
  stamp,
  titlesOf,
} from "./manual-support";
import { USERS, card, column } from "./support";

const SAVE_CONFLICT =
  "This task changed while you edited it. The current values are shown. Your changes are kept. " +
  "Save again to replace the current values.";

async function blockLive(context: BrowserContext): Promise<void> {
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    void route.close({ code: 1011, reason: "blocked by the test" });
  });
}

// The pending state holds for 3 seconds: the card stays and its buttons are off. No alert shows.
async function expectBoardPending(page: Page, held: Held, title: string, todo: string[]): Promise<void> {
  await held.reached;
  const sample = async () =>
    JSON.stringify({
      todo: await titlesOf(page, "To Do"),
      off: await card(column(page, "To Do"), title)
        .getByRole("button")
        .evaluateAll((buttons) => buttons.every((button) => (button as HTMLButtonElement).disabled)),
      alerts: await page.getByRole("alert").count(),
    });
  const seen = await observeFor(3_000, sample);
  expect(new Set(seen), "the pending state during the hold").toEqual(new Set([JSON.stringify({ todo, off: true, alerts: 0 })]));
}

// After the conflict, the message replaces the pending state, and the buttons are on again.
async function expectConflict(page: Page, held: Held, message: string): Promise<void> {
  held.release();
  await expect(page.getByRole("alert")).toHaveText(message);
  await held.stop();
}

test.describe("M5 conflicts (AT-136.1)", () => {
  let a: { context: BrowserContext; page: Page };
  let b: { context: BrowserContext; page: Page };
  let titles: string[];
  let ids: Record<string, string>;

  test.beforeEach(async ({ browser }) => {
    const word = stamp();
    titles = [`Agree list ${word}`, `Style guide ${word}`, `Manual stale ${word}`];
    a = await signedInPage(browser, USERS.owner);
    const project = await seedProject(a.page, `Conflict check ${word}`, { todo: titles, in_progress: [`Templates ${word}`] });
    ids = Object.fromEntries(Object.entries(project.tasks).map(([title, task]) => [title, task.id]));
    b = await signedInPage(browser, USERS.contributor, WIDE, blockLive);
    await openBoard(b.page, project);
    await expect(b.page.getByText(/^Reconnecting\./)).toBeVisible();
  });

  test.afterEach(async () => {
    await a.context.close();
    await b.context.close();
  });

  // A changes the card. B still shows it in To Do and read no board since then.
  async function staleAfter(change: () => Promise<void>): Promise<void> {
    const reads = recordBoardReads(b.page);
    await change();
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(titles);
    expect(reads.count(), "no board read of B after the change of A").toBe(0);
  }

  test("task page Save: Saving., then the conflict message, and the text of B stays", async () => {
    const task = ids[titles[1]];
    await b.page.goto(`/tasks/${task}`);
    await b.page.getByRole("button", { name: "Edit" }).click();
    const form = b.page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Title").fill("Title of B");
    await renameTask(a.page, task, "Title of A");
    const held = await holdRequest(b.page, request("PATCH", new RegExp(`/tasks/${task}$`)));
    await form.getByRole("button", { name: "Save" }).click();
    await held.reached;
    const seen = await observeFor(3_000, async () => `${await form.getByText("Saving.", { exact: true }).isVisible()}`);
    expect(new Set(seen), "Saving. during the hold").toEqual(new Set(["true"]));
    held.release();
    await expect(form.getByRole("alert")).toHaveText(SAVE_CONFLICT);
    await expect(form.getByText("Saving.", { exact: true })).toHaveCount(0);
    await expect(form.getByLabel("Title")).toHaveValue("Title of B");
    await held.stop();
  });

  test("Move to on a stale card: the pending state, then This task changed. The board is reloaded.", async () => {
    await staleAfter(() => moveTask(a.page, ids[titles[2]], "done"));
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await moveButton(b.page, "To Do", titles[2], "In Progress").click();
    await expectBoardPending(b.page, held, titles[2], titles);
    await expectConflict(b.page, held, "This task changed. The board is reloaded.");
    await expect(card(column(b.page, "Done"), titles[2])).toBeVisible();
  });

  test("drag of a stale card: the pending state, then This task changed. The board is reloaded.", async () => {
    await staleAfter(() => moveTask(a.page, ids[titles[2]], "done"));
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await card(column(b.page, "To Do"), titles[2]).dragTo(column(b.page, "Blocked"));
    await expectBoardPending(b.page, held, titles[2], titles);
    await expectConflict(b.page, held, "This task changed. The board is reloaded.");
    await expect(card(column(b.page, "Done"), titles[2])).toBeVisible();
  });

  test("Top on a stale card: the pending state, then This card moved. The column is reloaded.", async () => {
    await staleAfter(() => moveTask(a.page, ids[titles[2]], "blocked"));
    const held = await holdRequest(b.page, request("POST", /\/reorder$/));
    await reorderButton(b.page, "To Do", titles[2], "to top").click();
    await expectBoardPending(b.page, held, titles[2], titles);
    await expectConflict(b.page, held, "This card moved. The column is reloaded.");
    await expect(card(column(b.page, "To Do"), titles[2])).toHaveCount(0);
  });
});
