// Packet 063, manual session M5 (AT-136.1, C, KX-07, KX-09, DEC-47.7), "Held requests": the
// test holds each write in the browser for 3 seconds with page.route. During the hold, the
// pending state shows and no confirmation shows. After the hold, the confirmation shows.
// The board has no separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap): its
// pending state is the disabled controls and the card that stays in place.
import { type Locator, type Page, expect, test } from "@playwright/test";

import {
  type Held,
  type Controls,
  type Project,
  CONFIRMATIONS,
  boardColumns,
  controlsOf,
  holdRequest,
  moveButton,
  notice,
  observeFor,
  openBoard,
  readyControls,
  reorderButton,
  request,
  seedProject,
  signedInPage,
  stamp,
  statusText,
  titlesOf,
  visibleMatches,
} from "./manual-support";
import { announcements, recordAnnouncements } from "./manual-announce";
import { USERS, card, column, escapeRegExp } from "./support";

const HOLD_MS = 3_000;

// During the hold, every sample of the page is the pending state.
async function expectPending(held: Held, sample: () => Promise<Record<string, unknown>>, pending: Record<string, unknown>) {
  await held.reached;
  const seen = await observeFor(HOLD_MS, async () => JSON.stringify(await sample()));
  const states = seen.map((text) => JSON.parse(text) as Record<string, unknown>);
  expect(states, "every sample during the hold").toEqual(states.map(() => pending));
}

async function boardSetUp(page: Page, word: string): Promise<{ project: Project; titles: string[] }> {
  const titles = [`Agree list ${word}`, `Style guide ${word}`, `Manual held ${word}`];
  const project = await seedProject(page, `Held check ${word}`, { todo: titles, in_progress: [`Templates ${word}`] });
  await openBoard(page, project);
  return { project, titles };
}

function cardOf(page: Page, title: string) {
  return card(column(page, "To Do"), title);
}

// The pending state of a card: the same number of controls as before the action, all visible
// and all disabled. A card that lost its controls does not pass.
function pendingControls(count: number) {
  return { count, visible: true, disabled: true };
}

const moved = (text: string) => /moved|saved|created/i.test(text);

// Round 6: a form button that is off must be visible and disabled, so a hidden button never passes.
async function offState(button: Locator): Promise<[boolean, boolean]> {
  return [await button.isVisible(), await button.isDisabled()];
}

async function expectOff(buttons: Locator[]): Promise<void> {
  for (const button of buttons) {
    await expect(button).toBeVisible();
    await expect(button).toBeDisabled();
  }
}

// Round 6: the controls of every card on the board, column by column, in board order.
function boardControls(page: Page): Promise<Controls[][]> {
  return Promise.all(
    ["To Do", "In Progress", "Blocked", "Done"].map((label) =>
      column(page, label)
        .getByRole("listitem")
        .evaluateAll((items) =>
          items.map((item) => {
            const buttons = Array.from(item.getElementsByTagName("button"));
            return {
              count: buttons.length,
              visible: buttons.length > 0 && buttons.every((button) => button.checkVisibility()),
              // Packet 105: aria-disabled (inactive, keeps the focus) also counts as off
              disabled: buttons.length > 0 && buttons.every((button) => button.disabled || button.getAttribute("aria-disabled") === "true"),
            };
          }),
        ),
    ),
  );
}

// The recorder of the status regions starts before the first action, so a short confirmation that
// shows and goes during the hold still counts.
async function startConfirmations(page: Page): Promise<void> {
  await recordAnnouncements(page);
}

async function expectNoConfirmationYet(page: Page): Promise<void> {
  const seen = await announcements(page);
  expect(seen.filter(moved), "no confirmation in a live region before the release of the write").toEqual([]);
  // Round 5: the manual step reads the screen, so the visible page text must hold no confirmation.
  expect(await visibleMatches(page, CONFIRMATIONS), "no confirmation on the screen before the release").toEqual([]);
}

// After the confirmation, a reload of the page: the page still sent exactly one write.
async function expectOneWriteAfterReload(page: Page, held: Held, ready: () => Promise<void>): Promise<void> {
  await page.reload();
  await ready();
  expect(held.count(), "exactly one write after the confirmation and a reload").toBe(1);
  await held.stop();
}

// A move through Move to or a drag: the move answer, then the reload. The test holds the reload too,
// so "The move is saved." shows first, then the board decides the notice with the task ID.
// Round 7: the notice names the card that B acted on, by its seeded display ID.
async function confirmMove(page: Page, held: Held, title: string, id: string, to: string): Promise<void> {
  const reload = await holdRequest(page, request("GET", /\/board$/));
  held.release();
  await reload.reached;
  await expect(notice(page, /^The move is saved\.$/)).toBeVisible();
  reload.release();
  await expect(card(column(page, to), title)).toBeVisible();
  await expect(notice(page, new RegExp(`^${id} moved to ${to}\\.$`))).toBeVisible();
  await reload.stop();
}

test.describe("M5 held requests (AT-136.1)", () => {
  test("task page Save: Saving., Save and Cancel off, then Saved.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const { project } = await boardSetUp(b.page, word);
    const task = project.tasks[`Templates ${word}`];
    await b.page.goto(`/tasks/${task.id}`);
    await b.page.getByRole("button", { name: "Edit" }).click();
    const form = b.page.getByRole("form", { name: "Edit task" });
    await form.getByLabel("Title").fill(`Held save ${word}`);
    const held = await holdRequest(b.page, request("PATCH", new RegExp(`/tasks/${task.id}$`)));
    await startConfirmations(b.page);
    await form.getByRole("button", { name: "Save" }).click();
    await expectPending(held, async () => ({
      saving: await form.getByText("Saving.", { exact: true }).isVisible(),
      save: await offState(form.getByRole("button", { name: "Save" })),
      cancel: await offState(form.getByRole("button", { name: "Cancel" })),
      saved: (await statusText(b.page)).includes("Saved."),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { saving: true, save: [true, true], cancel: [true, true], saved: false, shown: [] });
    await expectOff([form.getByRole("button", { name: "Save" }), form.getByRole("button", { name: "Cancel" })]);
    expect(held.count(), "one save request").toBe(1);
    await expectNoConfirmationYet(b.page);
    held.release();
    await expect(b.page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
    const heading = b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(`Held save ${word}`)} \\(`) });
    await expect(heading).toBeVisible();
    await expectOneWriteAfterReload(b.page, held, () => expect(heading).toBeVisible());
    await b.context.close();
  });

  test("Move to: the card stays with its buttons off, no message, then the saved move", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    const count = await readyControls(cardOf(b.page, titles[2]));
    // Round 5: the whole board before the action. During the hold, every column stays still.
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await startConfirmations(b.page);
    await moveButton(b.page, "To Do", titles[2], "Blocked").click();
    await expectPending(held, async () => ({
      board: await boardColumns(b.page),
      controls: await controlsOf(cardOf(b.page, titles[2])),
      message: moved(await statusText(b.page)),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { board: still, controls: pendingControls(count), message: false, shown: [] });
    expect(held.count(), "one move request").toBe(1);
    await expectNoConfirmationYet(b.page);
    await confirmMove(b.page, held, titles[2], project.tasks[titles[2]].display_id, "Blocked");
    await expectOneWriteAfterReload(b.page, held, () => expect(card(column(b.page, "Blocked"), titles[2])).toBeVisible());
    await b.context.close();
  });

  test("drag to another column: the board stays still, a second drop waits, then the saved move", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { project, titles } = await boardSetUp(b.page, stamp());
    const count = await readyControls(cardOf(b.page, titles[2]));
    // Round 5: the whole board before the action. During the hold, every column stays still.
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await startConfirmations(b.page);
    await card(column(b.page, "To Do"), titles[2]).dragTo(column(b.page, "In Progress"));
    await held.reached;
    // A second drag during the hold sends nothing (the board queue rule).
    await card(column(b.page, "To Do"), titles[0]).dragTo(column(b.page, "Blocked"));
    await expectPending(held, async () => ({
      board: await boardColumns(b.page),
      controls: await controlsOf(cardOf(b.page, titles[2])),
      message: moved(await statusText(b.page)),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { board: still, controls: pendingControls(count), message: false, shown: [] });
    expect(held.count(), "one move request").toBe(1);
    await expectNoConfirmationYet(b.page);
    await confirmMove(b.page, held, titles[2], project.tasks[titles[2]].display_id, "In Progress");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(titles.slice(0, 2));
    await expectOneWriteAfterReload(b.page, held, () => expect(card(column(b.page, "In Progress"), titles[2])).toBeVisible());
    await b.context.close();
  });

  test("Top: the other reorder and Move to buttons are off, no message, then moved to the top", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const { project, titles } = await boardSetUp(b.page, word);
    const counts = [];
    for (const title of titles) {
      counts.push(await readyControls(cardOf(b.page, title)));
    }
    // Round 6: "the other reorder and Move to buttons are off" covers every card on the board, also
    // the seeded In Progress card. The count of each card comes from before the action.
    await readyControls(card(column(b.page, "In Progress"), `Templates ${word}`));
    const before = await boardControls(b.page);
    const pendingBoard = before.map((cards) => cards.map((each) => pendingControls(each.count)));
    expect(before.flat().every((each) => each.count > 0), "every card has controls before the action").toBe(true);
    const still = await boardColumns(b.page);
    const held = await holdRequest(b.page, request("POST", /\/reorder$/));
    await startConfirmations(b.page);
    await reorderButton(b.page, "To Do", titles[2], "to top").click();
    await expectPending(held, async () => ({
      board: await boardColumns(b.page),
      controls: await Promise.all(titles.map((title) => controlsOf(cardOf(b.page, title)))),
      everyCard: await boardControls(b.page),
      message: moved(await statusText(b.page)),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { board: still, controls: counts.map(pendingControls), everyCard: pendingBoard, message: false, shown: [] });
    expect(held.count(), "one reorder request").toBe(1);
    await expectNoConfirmationYet(b.page);
    held.release();
    await expect(notice(b.page, new RegExp(`^${project.tasks[titles[2]].display_id} moved to the top\\.$`))).toBeVisible();
    const order = [titles[2], titles[0], titles[1]];
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(order);
    await expectOneWriteAfterReload(b.page, held, () => expect.poll(() => titlesOf(b.page, "To Do")).toEqual(order));
    await b.context.close();
  });

  test("Create task: Create and Cancel off, no created message, then Task T-n created.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    await boardSetUp(b.page, stamp());
    await b.page.getByRole("button", { name: "Create task" }).click();
    const form = b.page.getByRole("form", { name: "Create task" });
    const created = `Held create ${stamp()}`;
    await form.getByLabel("Title").fill(created);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    const held = await holdRequest(b.page, request("POST", /^\/api\/v1\/tasks$/));
    await startConfirmations(b.page);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expectPending(held, async () => ({
      create: await offState(form.getByRole("button", { name: "Create", exact: true })),
      cancel: await offState(form.getByRole("button", { name: "Cancel" })),
      message: moved(await statusText(b.page)),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { create: [true, true], cancel: [true, true], message: false, shown: [] });
    await expectOff([form.getByRole("button", { name: "Create", exact: true }), form.getByRole("button", { name: "Cancel" })]);
    expect(held.count(), "one create request").toBe(1);
    await expectNoConfirmationYet(b.page);
    held.release();
    await expect(notice(b.page, /^Task T-\d+ created\.$/)).toBeVisible();
    await expectOneWriteAfterReload(b.page, held, () => expect(card(column(b.page, "To Do"), created)).toBeVisible());
    await b.context.close();
  });

  test("Create project: the form buttons off, no created message, then Project P-n created", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const name = `Held project ${stamp()}`;
    await b.page.getByRole("link", { name: "Projects", exact: true }).click();
    await b.page.getByRole("button", { name: "Create project" }).click();
    const form = b.page.getByRole("form", { name: "Create project" });
    await form.getByLabel("Name").fill(name);
    const held = await holdRequest(b.page, request("POST", /^\/api\/v1\/projects$/));
    await startConfirmations(b.page);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expectPending(held, async () => ({
      create: await offState(form.getByRole("button", { name: "Create", exact: true })),
      cancel: await offState(form.getByRole("button", { name: "Cancel" })),
      message: moved(await statusText(b.page)),
      shown: await visibleMatches(b.page, CONFIRMATIONS),
    }), { create: [true, true], cancel: [true, true], message: false, shown: [] });
    await expectOff([form.getByRole("button", { name: "Create", exact: true }), form.getByRole("button", { name: "Cancel" })]);
    expect(held.count(), "one create request").toBe(1);
    await expectNoConfirmationYet(b.page);
    held.release();
    await expect(notice(b.page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
    await expectOneWriteAfterReload(b.page, held, () => expect(b.page.getByRole("link", { name, exact: true })).toBeVisible());
    await b.context.close();
  });
});
