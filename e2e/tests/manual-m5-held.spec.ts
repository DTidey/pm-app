// Packet 063, manual session M5 (AT-136.1, C, KX-07, KX-09, DEC-47.7), "Held requests": the
// test holds each write in the browser for 3 seconds with page.route. During the hold, the
// pending state shows and no confirmation shows. After the hold, the confirmation shows.
// The board has no separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap): its
// pending state is the disabled controls and the card that stays in place.
import { type Page, expect, test } from "@playwright/test";

import {
  type Held,
  type Project,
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
} from "./manual-support";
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

const moved = (text: string) => /moved|saved|created/.test(text);

// A move through Move to or a drag: the move answer, then the reload. The test holds the reload too,
// so "The move is saved." shows first, then the board decides the notice with the task ID.
async function confirmMove(page: Page, held: Held, title: string, to: string): Promise<void> {
  const reload = await holdRequest(page, request("GET", /\/board$/));
  held.release();
  await reload.reached;
  await expect(notice(page, /^The move is saved\.$/)).toBeVisible();
  reload.release();
  await expect(card(column(page, to), title)).toBeVisible();
  await expect(notice(page, new RegExp(`^T-\\d+ moved to ${to}\\.$`))).toBeVisible();
  await reload.stop();
  await held.stop();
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
    await form.getByRole("button", { name: "Save" }).click();
    await expectPending(held, async () => ({
      saving: await form.getByText("Saving.", { exact: true }).isVisible(),
      save: await form.getByRole("button", { name: "Save" }).isDisabled(),
      cancel: await form.getByRole("button", { name: "Cancel" }).isDisabled(),
      saved: (await statusText(b.page)).includes("Saved."),
    }), { saving: true, save: true, cancel: true, saved: false });
    expect(held.count(), "one save request").toBe(1);
    held.release();
    await expect(b.page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
    await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(`Held save ${word}`)} \\(`) })).toBeVisible();
    await b.context.close();
  });

  test("Move to: the card stays with its buttons off, no message, then the saved move", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { titles } = await boardSetUp(b.page, stamp());
    const count = await readyControls(cardOf(b.page, titles[2]));
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await moveButton(b.page, "To Do", titles[2], "Blocked").click();
    await expectPending(held, async () => ({
      todo: await titlesOf(b.page, "To Do"),
      controls: await controlsOf(cardOf(b.page, titles[2])),
      message: moved(await statusText(b.page)),
    }), { todo: titles, controls: pendingControls(count), message: false });
    expect(held.count(), "one move request").toBe(1);
    await confirmMove(b.page, held, titles[2], "Blocked");
    await b.context.close();
  });

  test("drag to another column: the board stays still, a second drop waits, then the saved move", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { titles } = await boardSetUp(b.page, stamp());
    const count = await readyControls(cardOf(b.page, titles[2]));
    const held = await holdRequest(b.page, request("POST", /\/move$/));
    await card(column(b.page, "To Do"), titles[2]).dragTo(column(b.page, "In Progress"));
    await held.reached;
    // A second drag during the hold sends nothing (the board queue rule).
    await card(column(b.page, "To Do"), titles[0]).dragTo(column(b.page, "Blocked"));
    await expectPending(held, async () => ({
      todo: await titlesOf(b.page, "To Do"),
      controls: await controlsOf(cardOf(b.page, titles[2])),
      message: moved(await statusText(b.page)),
    }), { todo: titles, controls: pendingControls(count), message: false });
    expect(held.count(), "one move request").toBe(1);
    await confirmMove(b.page, held, titles[2], "In Progress");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(titles.slice(0, 2));
    await b.context.close();
  });

  test("Top: the other reorder and Move to buttons are off, no message, then moved to the top", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const { titles } = await boardSetUp(b.page, stamp());
    const counts = [];
    for (const title of titles) {
      counts.push(await readyControls(cardOf(b.page, title)));
    }
    const held = await holdRequest(b.page, request("POST", /\/reorder$/));
    await reorderButton(b.page, "To Do", titles[2], "to top").click();
    await expectPending(held, async () => ({
      todo: await titlesOf(b.page, "To Do"),
      controls: await Promise.all(titles.map((title) => controlsOf(cardOf(b.page, title)))),
      message: moved(await statusText(b.page)),
    }), { todo: titles, controls: counts.map(pendingControls), message: false });
    expect(held.count(), "one reorder request").toBe(1);
    held.release();
    await expect(notice(b.page, /^T-\d+ moved to the top\.$/)).toBeVisible();
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual([titles[2], titles[0], titles[1]]);
    await held.stop();
    await b.context.close();
  });

  test("Create task: Create and Cancel off, no created message, then Task T-n created.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    await boardSetUp(b.page, stamp());
    await b.page.getByRole("button", { name: "Create task" }).click();
    const form = b.page.getByRole("form", { name: "Create task" });
    await form.getByLabel("Title").fill(`Held create ${stamp()}`);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    const held = await holdRequest(b.page, request("POST", /^\/api\/v1\/tasks$/));
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expectPending(held, async () => ({
      create: await form.getByRole("button", { name: "Create", exact: true }).isDisabled(),
      cancel: await form.getByRole("button", { name: "Cancel" }).isDisabled(),
      message: moved(await statusText(b.page)),
    }), { create: true, cancel: true, message: false });
    expect(held.count(), "one create request").toBe(1);
    held.release();
    await expect(notice(b.page, /^Task T-\d+ created\.$/)).toBeVisible();
    await held.stop();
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
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expectPending(held, async () => ({
      create: await form.getByRole("button", { name: "Create", exact: true }).isDisabled(),
      cancel: await form.getByRole("button", { name: "Cancel" }).isDisabled(),
      message: moved(await statusText(b.page)),
    }), { create: true, cancel: true, message: false });
    expect(held.count(), "one create request").toBe(1);
    held.release();
    await expect(notice(b.page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
    await held.stop();
    await b.context.close();
  });
});
