// Packet 063, manual session M5 (AT-136.1), "Conflicts (409)": user B acts on a stale card or a
// stale editor. Two things refresh the board of B before it acts, so the test stops both:
// - The live socket of B is closed by the test, so the board shows "Reconnecting.".
// - Window focus: A and B are separate browser contexts. Playwright gives each page its own focus,
//   so a change in A fires no focus event in B.
// The read recorder of B runs from the change of A until the write of B reaches the test, and it
// must count no read. The write must carry the stale revision or column, and the server must
// answer 409. The test holds the write for 3 seconds, so the pending state shows first.
import { type BrowserContext, type Locator, type Page, type Request, expect, test } from "@playwright/test";

import {
  type Held,
  CONFLICT_MESSAGES,
  WIDE,
  boardColumns,
  controlsOf,
  holdRequest,
  moveButton,
  moveTask,
  observeFor,
  openBoard,
  readyControls,
  renameTask,
  reorderButton,
  request,
  seedProject,
  signedInPage,
  stamp,
  titlesOf,
  visibleMatches,
  waitIdle,
} from "./manual-support";
import { announcements, recordAnnouncements } from "./manual-announce";
import { USERS, card, column, openJson } from "./support";

const SAVE_CONFLICT =
  "This task changed while you edited it. The current values are shown. Your changes are kept. " +
  "Save again to replace the current values.";

interface Revisions {
  detail_revision: number;
  workflow_revision: number;
  scope_revision: number;
  status: string;
}

async function blockLive(context: BrowserContext): Promise<void> {
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    void route.close({ code: 1011, reason: "blocked by the test" });
  });
}

// Every read of B that can make a card or the editor current: the board reads and the task reads.
function recordReads(page: Page): () => number {
  let reads = 0;
  page.on("request", (sent) => {
    const path = new URL(sent.url()).pathname;
    const board = /\/api\/v1\/projects\/[^/]+\/board(\/columns\/[a-z_]+)?$/.test(path);
    const task = /\/api\/v1\/tasks\/[^/]+$/.test(path);
    if (sent.method() === "GET" && (board || task)) {
      reads += 1;
    }
  });
  return () => reads;
}

// The write of B reached the test with no read of B since the change of A.
async function staleWrite(held: Held, reads: () => number): Promise<Request> {
  const sent = await held.reached;
  expect(reads(), "no board or task read of B between the change of A and the write of B").toBe(0);
  return sent;
}

// The pending state holds for 3 seconds: the whole board stays as before the action (round 5),
// the card keeps its controls and all are disabled. No alert and no conflict message shows.
async function expectBoardPending(page: Page, locator: Locator, count: number, still: string[][]): Promise<void> {
  const sample = async () =>
    JSON.stringify({
      board: await boardColumns(page),
      controls: await controlsOf(locator),
      alerts: await page.getByRole("alert").count(),
      shown: await visibleMatches(page, CONFLICT_MESSAGES),
    });
  const seen = await observeFor(3_000, sample);
  const pending = JSON.stringify({ board: still, controls: { count, visible: true, disabled: true }, alerts: 0, shown: [] });
  expect(new Set(seen), "the pending state during the hold").toEqual(new Set([pending]));
}

// After the hold: nothing showed in a status or alert region since the action (the recorder started
// before it). Then the server answers 409, the message replaces the pending state, and the page
// tried exactly one write.
async function expectConflict(page: Page, held: Held, sent: Request, message: string, alert: Locator): Promise<void> {
  // "Saving." is the pending state of the editor, not a message about the write.
  const shown = (await announcements(page)).filter((text) => text !== "" && text !== "Saving.");
  expect(shown, "no message in a live region before the answer").toEqual([]);
  expect(await visibleMatches(page, CONFLICT_MESSAGES), "no conflict message on the screen before the answer").toEqual([]);
  held.release();
  const response = await sent.response();
  expect(response?.status(), "the status of the answer to the write of B").toBe(409);
  await expect(alert).toHaveText(message);
  expect(held.count(), "the page tried exactly one write").toBe(1);
  await held.stop();
}

const STATUS_LABELS = ["To Do", "In Progress", "Blocked", "Done"];
// The reorder actions that a card can take at its position in a complete column.
const VALID_REORDERS = {
  first: ["down", "to bottom"],
  middle: ["up", "down", "to top", "to bottom"],
  last: ["up", "to top"],
  only: [],
} as const;

interface Back {
  locator: Locator;
  // The control count of the card before the action of B.
  count: number;
  // The column of the card after the conflict.
  status: string;
  position: keyof typeof VALID_REORDERS;
}

// Round 5: after the conflict, the buttons are on again. Each card has the same control count as
// before the action. Its three Move to buttons and its valid reorder buttons are visible and pass
// toBeEnabled(), which also fails on aria-disabled.
async function expectControlsBack(page: Page, cards: Back[]): Promise<void> {
  await waitIdle(page);
  for (const each of cards) {
    expect((await controlsOf(each.locator)).count, "the control count of the card after the conflict").toBe(each.count);
    const group = each.locator.getByRole("group", { name: /^Move T-\d+ to$/ });
    for (const label of STATUS_LABELS.filter((name) => name !== each.status)) {
      const button = group.getByRole("button", { name: label, exact: true });
      await expect(button).toBeVisible();
      await expect(button).toBeEnabled();
    }
    for (const action of VALID_REORDERS[each.position]) {
      const button = each.locator.getByRole("button", { name: new RegExp(`^Move T-\\d+ ${action}$`) });
      await expect(button).toBeVisible();
      await expect(button).toBeEnabled();
    }
  }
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

  function revisions(taskId: string): Promise<Revisions> {
    return openJson<Revisions>(a.page, `/api/v1/tasks/${taskId}`);
  }

  // A changes the card. B still shows it in To Do. The returned recorder keeps counting.
  async function staleAfter(change: () => Promise<void>): Promise<() => number> {
    const reads = recordReads(b.page);
    await change();
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(titles);
    return reads;
  }

  test("task page Save: Saving., then the conflict message, the current values and the text of B", async () => {
    const task = ids[titles[1]];
    await b.page.goto(`/tasks/${task}`);
    await b.page.getByRole("button", { name: "Edit" }).click();
    const form = b.page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Title").fill("Title of B");
    const before = await revisions(task);
    const reads = recordReads(b.page);
    await renameTask(a.page, task, "Title of A");
    expect((await revisions(task)).detail_revision, "the change of A raised the revision").toBeGreaterThan(before.detail_revision);
    const held = await holdRequest(b.page, request("PATCH", new RegExp(`/tasks/${task}$`)));
    await recordAnnouncements(b.page);
    await form.getByRole("button", { name: "Save" }).click();
    const sent = await staleWrite(held, reads);
    expect(sent.headers()["if-match"], "the write of B carries the revision that B saw").toBe(`"${before.detail_revision}"`);
    const save = form.getByRole("button", { name: "Save" });
    const cancel = form.getByRole("button", { name: "Cancel" });
    const sample = async () =>
      JSON.stringify({
        saving: await form.getByText("Saving.", { exact: true }).isVisible(),
        save: [await save.isVisible(), await save.isDisabled()],
        cancel: [await cancel.isVisible(), await cancel.isDisabled()],
        // Round 6: no conflict message on the screen before the answer, as in the other rows.
        shown: await visibleMatches(b.page, CONFLICT_MESSAGES),
      });
    const seen = await observeFor(3_000, sample);
    const pending = JSON.stringify({ saving: true, save: [true, true], cancel: [true, true], shown: [] });
    expect(new Set(seen), "Saving. with Save and Cancel visible and off, during the hold").toEqual(new Set([pending]));
    await expectConflict(b.page, held, sent, SAVE_CONFLICT, form.getByRole("alert"));
    await expect(form.getByText("Saving.", { exact: true })).toHaveCount(0);
    await expect(form.getByLabel("Title")).toHaveValue("Title of B");
    // "The current values are shown": the page reloads the task, so its heading shows the title of
    // A next to the draft of B. The "Current values" list of the form is for a live change only.
    await expect(b.page.getByRole("heading", { level: 2, name: /^Title of A \(T-\d+\)$/ })).toBeVisible();
    // The form itself does not show the title of A after the 409: that check is the test.fixme
    // case of manual-m5-conflict-values.spec.ts (spec 063, Questions for David).
    await expect(save).toBeVisible();
    await expect(save).toBeEnabled();
    await expect(cancel).toBeVisible();
    await expect(cancel).toBeEnabled();
  });

  test("Move to on a stale card: the pending state, then This task changed. The board is reloaded.", async () => {
    const task = ids[titles[2]];
    const before = await revisions(task);
    const reads = await staleAfter(() => moveTask(a.page, task, "done"));
    const locator = card(column(b.page, "To Do"), titles[2]);
    const count = await readyControls(locator);
    const firstCount = await readyControls(card(column(b.page, "To Do"), titles[0]));
    const secondCount = await readyControls(card(column(b.page, "To Do"), titles[1]));
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await recordAnnouncements(b.page);
    await moveButton(b.page, "To Do", titles[2], "In Progress").click();
    const sent = await staleWrite(held, reads);
    expect(sent.postDataJSON(), "the write of B carries the revisions that B saw").toEqual(
      expect.objectContaining({ status: "in_progress", expected_workflow_revision: before.workflow_revision, expected_scope_revision: before.scope_revision }),
    );
    expect((await revisions(task)).workflow_revision, "the stored revision is newer").toBeGreaterThan(before.workflow_revision);
    await expectBoardPending(b.page, locator, count, still);
    await expectConflict(b.page, held, sent, "This task changed. The board is reloaded.", b.page.getByRole("alert"));
    await expect(card(column(b.page, "Done"), titles[2])).toBeVisible();
    await expectControlsBack(b.page, [
      { locator: card(column(b.page, "Done"), titles[2]), count, status: "Done", position: "only" },
      { locator: card(column(b.page, "To Do"), titles[0]), count: firstCount, status: "To Do", position: "first" },
      { locator: card(column(b.page, "To Do"), titles[1]), count: secondCount, status: "To Do", position: "last" },
    ]);
  });

  test("drag of a stale card: the pending state, then This task changed. The board is reloaded.", async () => {
    const task = ids[titles[2]];
    const before = await revisions(task);
    const reads = await staleAfter(() => moveTask(a.page, task, "done"));
    const locator = card(column(b.page, "To Do"), titles[2]);
    const count = await readyControls(locator);
    const firstCount = await readyControls(card(column(b.page, "To Do"), titles[0]));
    const secondCount = await readyControls(card(column(b.page, "To Do"), titles[1]));
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await recordAnnouncements(b.page);
    await locator.dragTo(column(b.page, "Blocked"));
    const sent = await staleWrite(held, reads);
    expect(sent.postDataJSON(), "the write of B carries the revisions that B saw").toEqual(
      expect.objectContaining({ status: "blocked", expected_workflow_revision: before.workflow_revision, expected_scope_revision: before.scope_revision }),
    );
    await expectBoardPending(b.page, locator, count, still);
    await expectConflict(b.page, held, sent, "This task changed. The board is reloaded.", b.page.getByRole("alert"));
    await expect(card(column(b.page, "Done"), titles[2])).toBeVisible();
    await expectControlsBack(b.page, [
      { locator: card(column(b.page, "Done"), titles[2]), count, status: "Done", position: "only" },
      { locator: card(column(b.page, "To Do"), titles[0]), count: firstCount, status: "To Do", position: "first" },
      { locator: card(column(b.page, "To Do"), titles[1]), count: secondCount, status: "To Do", position: "last" },
    ]);
  });

  test("Top on a stale card: the pending state, then This card moved. The column is reloaded.", async () => {
    const task = ids[titles[2]];
    const reads = await staleAfter(() => moveTask(a.page, task, "blocked"));
    const locator = card(column(b.page, "To Do"), titles[2]);
    const count = await readyControls(locator);
    const firstCount = await readyControls(card(column(b.page, "To Do"), titles[0]));
    const secondCount = await readyControls(card(column(b.page, "To Do"), titles[1]));
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/reorder$/));
    await recordAnnouncements(b.page);
    await reorderButton(b.page, "To Do", titles[2], "to top").click();
    const sent = await staleWrite(held, reads);
    // A reorder sends no revision. It sends the column that B saw, which is stale.
    expect(sent.postDataJSON(), "the write of B carries the column that B saw").toEqual(expect.objectContaining({ board: "project", column: "todo" }));
    expect((await revisions(task)).status, "the stored column").toBe("blocked");
    await expectBoardPending(b.page, locator, count, still);
    await expectConflict(b.page, held, sent, "This card moved. The column is reloaded.", b.page.getByRole("alert"));
    await expect(card(column(b.page, "To Do"), titles[2])).toHaveCount(0);
    await expectControlsBack(b.page, [
      { locator: card(column(b.page, "To Do"), titles[0]), count: firstCount, status: "To Do", position: "first" },
      { locator: card(column(b.page, "To Do"), titles[1]), count: secondCount, status: "To Do", position: "last" },
    ]);
  });
});
