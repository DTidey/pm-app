// Packet 063, manual session M2 (AT-31.2, C, DEC-11, SC-08, KX-10): the journey of
// docs/reviews/increment-2-manual-sessions.md with single clicks and no drag. Text goes in by
// typing. The team list is a native select: the test chooses its option with selectOption(),
// because headless Chromium draws no option list for a click. A counter proves that no drag
// started. M7 (AT-136.9): the same journey while user A changes the same board and task.
import { type Locator, type Page, expect, test } from "@playwright/test";

import { countInput, inputOf, resetInput } from "./manual-input";
import { type Live, liveChanges } from "./manual-live";
import {
  type Project,
  WIDE,
  api,
  moveTask,
  notice,
  openBoard,
  type Settle,
  settledPage,
  reorderButton,
  seedProject,
  signedInPage,
  stamp,
  titlesOf,
} from "./manual-support";
import { USERS, card, column, escapeRegExp, openJson } from "./support";

async function clickJourney(page: Page, word: string, settle: Settle, live?: Live): Promise<void> {
  const name = `Pointer check ${word}`;
  const title = `Click card ${word}`;
  await test.step("M1 step 1 by clicks: Projects, Create project, the name, Create", async () => {
    await page.getByRole("link", { name: "Projects", exact: true }).click();
    await page.getByRole("button", { name: "Create project" }).click();
    await page.getByLabel("Name").click();
    await page.keyboard.type(name);
    await page.getByRole("form", { name: "Create project" }).getByRole("button", { name: "Create", exact: true }).click();
    await expect(notice(page, new RegExp(`^Project P-\\d+ created: ${escapeRegExp(name)}$`))).toBeVisible();
  });
  await test.step("M1 step 2 by clicks: the board, Create task with the team Platform", async () => {
    await page.getByRole("link", { name, exact: true }).click();
    const since = Date.now();
    await page.getByRole("button", { name: "Create task" }).click();
    await page.keyboard.type(title);
    const form = page.getByRole("form", { name: "Create task" });
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expect(notice(page, /^Task T-\d+ created\.$/)).toBeVisible();
    await expect(card(column(page, "To Do"), title)).toBeVisible();
    await settle(since);
  });
  if (live !== undefined) {
    const since = Date.now();
    await live.board(page.url().split("/").pop() ?? "");
    await settle(since);
  }
  await test.step("M1 step 3 by clicks: Move to In Progress", async () => {
    // Round 7: the notice names the card that moved, by the display ID that the card shows.
    const id = await card(column(page, "To Do"), title).getByText(/^T-\d+$/).innerText();
    await card(column(page, "To Do"), title).getByRole("button", { name: "In Progress", exact: true }).click();
    await expect(card(column(page, "In Progress"), title)).toBeVisible();
    await expect(notice(page, new RegExp(`^${id} moved to In Progress\\.$`))).toBeVisible();
  });
}

interface OrderStep {
  step: string;
  action: "up" | "down" | "to top" | "to bottom";
  text: string;
  index: number;
}

// Steps 2 to 5 of M2: "Manual" is third in To Do. With three cards (M2), Bottom makes it third
// again. With four cards (M7, manual-sessions section M6 to M9), Bottom makes it fourth, and one
// more Up returns it to third.
function orderSteps(cards: 3 | 4): OrderStep[] {
  const steps: OrderStep[] = [
    { step: "step 2: Up", action: "up", text: "up", index: 1 },
    { step: "step 3: Down", action: "down", text: "down", index: 2 },
    { step: "step 4: Top", action: "to top", text: "to the top", index: 0 },
    { step: "step 5: Bottom", action: "to bottom", text: "to the bottom", index: cards - 1 },
  ];
  return cards === 3 ? steps : [...steps, { step: "M7: Up once, back to third", action: "up", text: "up", index: 2 }];
}

// `change` runs after each step, so user A can change the board and the task (M7).
async function reorderByClicks(
  page: Page,
  project: Project,
  manual: string,
  settle: Settle,
  steps: OrderStep[],
  cards: number,
  change?: (step: number) => Promise<void>,
): Promise<void> {
  const id = project.tasks[manual].display_id;
  for (const [step, { action, text, index }] of steps.entries()) {
    await test.step(steps[step].step, async () => {
      const since = Date.now();
      await reorderButton(page, "To Do", manual, action).click();
      await expect(notice(page, `${id} moved ${text}.`)).toBeVisible();
      // The notice can show before the column reload ends, so the test polls the position.
      await expect.poll(async () => (await titlesOf(page, "To Do")).indexOf(manual), { message: `${manual} after ${action}` }).toBe(index);
      await expect.poll(() => titlesOf(page, "To Do")).toHaveLength(cards);
      // The own reorder comes back as a live frame, and its background reload ignores clicks.
      await settle(since);
      if (change !== undefined) {
        const changed = Date.now();
        await change(step);
        await settle(changed);
      }
    });
  }
}

// The element of the locator has the focus. The test marks it, so a later check can prove that
// the same element, not a new one, still has the focus.
function markFocused(locator: Locator): Promise<boolean> {
  return locator.evaluate((element) => {
    (window as unknown as { pmFocused?: Element }).pmFocused = element;
    return element === document.activeElement;
  });
}

function sameElementFocused(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    const marked = (window as unknown as { pmFocused?: Element }).pmFocused ?? null;
    return marked !== null && marked === document.activeElement && marked.isConnected;
  });
}

// Round 4: the set-up of the manual script: To Do, In Progress, Blocked and one recent Done card.
// Style guide and Archive have the team Data. M7 adds a fourth card to To Do.
function orderLayout(word: string, cards: 3 | 4 = 3) {
  const todo = [`Agree list ${word}`, `Style guide ${word}`, `Manual order ${word}`];
  return {
    todo: cards === 3 ? todo : [...todo, `Fourth card ${word}`],
    in_progress: [`Templates ${word}`],
    blocked: [`Archive ${word}`],
    done: [`Hosting ${word}`],
    data: [`Style guide ${word}`, `Archive ${word}`],
  };
}

// The whole board: the titles of the four columns in board order.
async function boardOf(page: Page): Promise<string[][]> {
  return Promise.all(["To Do", "In Progress", "Blocked", "Done"].map((label) => titlesOf(page, label)));
}

// The board is in the set-up state again, in every column.
async function expectSetUpBoard(page: Page, layout: ReturnType<typeof orderLayout>): Promise<void> {
  await expect.poll(() => boardOf(page)).toEqual([layout.todo, layout.in_progress, layout.blocked, layout.done]);
}

async function expectNoDrag(page: Page): Promise<void> {
  const input = await inputOf(page);
  expect(input, "the page never loaded again after the sign-in").toBeDefined();
  expect(input?.drag, "no drag started").toBe(0);
  expect(input?.pointer, "the journey used the pointer").toBeGreaterThan(0);
}

test("M2 (AT-31.2): the journey and Up, Down, Top and Bottom complete with single clicks and no drag", async ({ browser }) => {
  const b = await settledPage(browser, USERS.contributor, WIDE, countInput);
  const word = stamp();
  const project = await seedProject(b.page, `Pointer order ${word}`, orderLayout(word));
  await resetInput(b.page);
  await clickJourney(b.page, word, b.settle);
  await expectNoDrag(b.page);
  // openBoard() loads the page again, so the counter starts again.
  await openBoard(b.page, project);
  await resetInput(b.page);
  await reorderByClicks(b.page, project, `Manual order ${word}`, b.settle, orderSteps(3), 3);
  await expectSetUpBoard(b.page, orderLayout(word));
  await expectNoDrag(b.page);
  await b.context.close();
});

test("M7 (AT-136.9): the M2 journey by clicks while user A changes the same board and task", async ({ browser }) => {
  const a = await signedInPage(browser, USERS.owner);
  const b = await settledPage(browser, USERS.contributor, WIDE, countInput);
  const word = stamp();
  const project = await seedProject(a.page, `Pointer order ${word}`, orderLayout(word, 4));
  const manual = `Manual order ${word}`;
  await resetInput(b.page);
  await clickJourney(b.page, word, b.settle, liveChanges(a.page, b.page, "pointer"));
  await expectNoDrag(b.page);
  await openBoard(b.page, project);
  await resetInput(b.page);
  const owner = (await openJson<{ id: string }>(a.page, "/api/v1/me")).id;
  const assignees = `/api/v1/tasks/${project.tasks[manual].id}/assignees`;
  const templates = `Templates ${word}`;
  // After each reorder of B, A changes the board (a move in another column) or the same task (an
  // assignee). B must show the result. Before each change B clicks the filter toggle, which stays
  // enabled, so B has a focused control. The own reorder disabled the reorder button, and that
  // focus loss is the known gap of manual-m4-reorder-focus.spec.ts. The same element must keep
  // the focus after the visible update.
  const changes: { change: () => Promise<unknown>; shows: () => Promise<void> }[] = [
    {
      change: () => moveTask(a.page, project.tasks[templates].id, "blocked"),
      shows: () => expect(card(column(b.page, "Blocked"), templates)).toBeVisible(),
    },
    {
      change: () => api(a.page, "POST", assignees, { user_id: owner }),
      shows: () => expect(card(column(b.page, "To Do"), manual)).toContainText(`Assignees: ${USERS.owner.username}`),
    },
    {
      change: () => moveTask(a.page, project.tasks[templates].id, "in_progress"),
      shows: () => expect(card(column(b.page, "In Progress"), templates)).toBeVisible(),
    },
    {
      change: () => api(a.page, "DELETE", `${assignees}/${owner}`),
      shows: () => expect(card(column(b.page, "To Do"), manual)).toContainText("Unassigned"),
    },
    {
      // Round 4: a change that keeps the set-up order, so the board ends in the set-up state.
      change: () => api(a.page, "POST", `/api/v1/tasks/${project.tasks[`Archive ${word}`].id}/assignees`, { user_id: owner }),
      shows: () => expect(card(column(b.page, "Blocked"), `Archive ${word}`)).toContainText(`Assignees: ${USERS.owner.username}`),
    },
  ];
  const toggle = b.page.getByRole("button", { name: /^(Show|Hide) filters$/ });
  await reorderByClicks(b.page, project, manual, b.settle, orderSteps(4), 4, async (step) => {
    await toggle.click();
    expect(await markFocused(toggle), "the clicked filter toggle has the focus before the change of A").toBe(true);
    await changes[step].change();
    await changes[step].shows();
    expect(await sameElementFocused(b.page), "the same element has the focus after the change of A").toBe(true);
  });
  await expectSetUpBoard(b.page, orderLayout(word, 4));
  await expectNoDrag(b.page);
  await a.context.close();
  await b.context.close();
});
