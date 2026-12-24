// Packet 105: the AT-136.11 measurement of the UX-01 feedback target (P, R-051). "After a drag,
// Move to, a reorder action or a task-detail Save, the interface shows pending feedback within
// 100 ms of the input." Each sample times one action from its input event to the first frame that
// shows the pending feedback. The write is held, so the feedback cannot be a saved state.
//
// - Input: the `timeStamp` of the input event in the page (keydown of Enter, or drop).
// - Feedback: the board card chip "Saving." (`card-pending`, KX-07), or "Saving." in the status
//   region of the task editor.
// - First frame: a MutationObserver sees the feedback in the DOM. The time is read in the second
//   animation frame after that, when the frame that shows the feedback was presented. So each
//   number is an upper bound, up to one frame interval above the paint.
// - Sizes: the desktop (1280 CSS pixels) and phone (375 CSS pixels) layouts of the manual sessions.
//   The runner has Chromium only (DEC-11), so the other browsers of 04 section 6.2 are not timed.
//
// Every sample must meet the target. The numbers print as `[feedback]` lines for the test plan.
import { type Browser, type Locator, type Page, expect, test } from "@playwright/test";

import {
  PHONE,
  type Settle,
  WIDE,
  holdRequest,
  moveButton,
  openBoard,
  recordBoardReads,
  reorderButton,
  request,
  seedProject,
  settleAfterWrite,
  signedInPage,
  stamp,
  waitIdle,
  watchBoardFrames,
} from "./manual-support";
import { USERS, card, column, escapeRegExp } from "./support";

const TARGET_MS = 100;
const SAMPLES = 5;

// Each board sample waits for the background reload of its own write, so 15 board samples and the
// set-up take longer than the 90-second default of the config.
test.describe.configure({ timeout: 240_000 });

type Input = "keydown" | "drop";
type Feedback = "card" | "editor";

interface Timing {
  input: number | null;
  shown: number | null;
}

// Arm the recorder of one sample in the page, before the input.
function arm(page: Page, input: Input, feedback: Feedback): Promise<void> {
  return page.evaluate(
    ({ input: kind, feedback: where }) => {
      const state: Timing = { input: null, shown: null };
      (window as unknown as { pmFeedback: Timing }).pmFeedback = state;
      const shows = () =>
        where === "card"
          ? document.getElementsByClassName("card-pending").length > 0
          : Array.from(document.getElementsByTagName("p")).some(
              (element) => element.getAttribute("role") === "status" && element.textContent === "Saving.",
            );
      window.addEventListener(
        kind,
        (event) => {
          state.input = event.timeStamp;
        },
        { capture: true, once: true },
      );
      const observer = new MutationObserver(() => {
        if (state.input === null || !shows()) {
          return;
        }
        observer.disconnect();
        requestAnimationFrame(() =>
          requestAnimationFrame(() => {
            state.shown = performance.now();
          }),
        );
      });
      observer.observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
    },
    { input, feedback },
  );
}

// The time of the armed sample, in milliseconds.
async function measured(page: Page): Promise<number> {
  const read = () => page.evaluate(() => (window as unknown as { pmFeedback: Timing }).pmFeedback);
  await expect.poll(async () => (await read()).shown, { message: "the frame with the feedback" }).not.toBeNull();
  const timing = await read();
  expect(timing.input, "the input event of the sample").not.toBeNull();
  return Number(timing.shown) - Number(timing.input);
}

// A signed-in board page whose `settle(since)` waits for the background reload of the own write,
// then for a quiet board: no board frame and no board read for one second. A move changes two
// columns, and their frames can fall in two live windows, so one reload is not always the last.
async function boardPage(browser: Browser, viewport: { width: number; height: number }) {
  let lastFrame: () => number = () => 0;
  const b = await signedInPage(browser, USERS.contributor, viewport, async (context) => {
    lastFrame = await watchBoardFrames(context);
  });
  const reads = recordBoardReads(b.page);
  const settle: Settle = async (since) => {
    await settleAfterWrite(b.page, () => lastFrame(), reads, since);
    const quiet = () => Date.now() - Math.max(lastFrame(), reads.last());
    await expect.poll(quiet, { message: "a quiet board" }).toBeGreaterThanOrEqual(1_000);
    await waitIdle(b.page);
  };
  return { ...b, settle };
}

// One board sample: arm, act, read the time while the write is held, then release it and wait
// for the saved notice. The own board frame of the write then starts a background reload, and a
// press during it does nothing (packet 029), so the sample ends when that reload is done.
async function boardSample(
  page: Page,
  settle: Settle,
  path: RegExp,
  input: Input,
  act: () => Promise<void>,
  saved: RegExp,
): Promise<number> {
  await waitIdle(page);
  const since = Date.now();
  const held = await holdRequest(page, request("POST", path));
  await arm(page, input, "card");
  await act();
  await expect.poll(() => held.count(), { message: "the held write of the sample" }).toBe(1);
  const ms = await measured(page);
  held.release();
  await expect(page.getByRole("status").filter({ hasText: saved })).toBeVisible();
  await held.stop();
  await settle(since);
  return ms;
}

// Enter on a focused button. `focus()` is not an input event, so only the Enter is timed.
async function enterOn(button: Locator): Promise<void> {
  await button.focus();
  await button.page().keyboard.press("Enter");
}

// The press of a drag lands on the card ID text, which has no control (team-board-order.spec.ts).
// The centre of a wide card can be on its Move to row, and a press on a button starts no drag.
function dragHandle(card: Locator): Locator {
  return card.getByText(/^T-\d+$/);
}

function report(action: string, size: string, samples: number[]): void {
  const sorted = [...samples].sort((a, b) => a - b);
  const median = sorted[Math.floor(sorted.length / 2)];
  const line = `${action} at ${size} px: ${samples.map((ms) => ms.toFixed(1)).join(", ")} ms (median ${median.toFixed(1)}, max ${sorted[sorted.length - 1].toFixed(1)}, target ${TARGET_MS})`;
  test.info().annotations.push({ type: "feedback", description: line });
  console.log(`[feedback] ${line}`);
  for (const ms of samples) {
    expect(ms, `${action} at ${size} px: the pending feedback within ${TARGET_MS} ms of the input`).toBeLessThanOrEqual(TARGET_MS);
  }
}

for (const [size, viewport] of [["1280", WIDE], ["375", PHONE]] as const) {
  test(`AT-136.11: Move to, drag drop and keyboard reorder show pending feedback within 100 ms at ${size} CSS pixels`, async ({ browser }) => {
    const word = stamp();
    const titles = Array.from({ length: SAMPLES + 2 }, (_, index) => `Timing ${index + 1} ${word}`);
    const b = await boardPage(browser, viewport);
    const sample = (path: RegExp, input: Input, act: () => Promise<void>, saved: RegExp) =>
      boardSample(b.page, b.settle, path, input, act, saved);
    const project = await seedProject(b.page, `Timing board ${word}`, { todo: titles, in_progress: [`Timing target ${word}`] });
    await openBoard(b.page, project);

    const moves: number[] = [];
    for (const title of titles.slice(0, SAMPLES)) {
      moves.push(await sample(/\/move$/, "keydown", () => enterOn(moveButton(b.page, "To Do", title, "Blocked")), /moved to Blocked/));
    }
    report("Move to", size, moves);

    const left = titles.slice(SAMPLES);
    const reorders: number[] = [];
    for (let index = 0; index < SAMPLES; index += 1) {
      // The two cards left in To Do swap places, so each press is a real reorder.
      const action = index % 2 === 0 ? "down" : "up";
      const title = left[0];
      reorders.push(await sample(/\/reorder$/, "keydown", () => enterOn(reorderButton(b.page, "To Do", title, action)), /moved (down|up)\./));
    }
    report("Keyboard reorder", size, reorders);

    // The wide board drops on another column (a move). The phone board shows one column, so the
    // drop lands on the other card of the same column (a reorder by drag).
    const drops: number[] = [];
    const blocked = titles.slice(0, SAMPLES);
    for (let index = 0; index < SAMPLES; index += 1) {
      if (size === "1280") {
        const source = dragHandle(card(column(b.page, "Blocked"), blocked[index]));
        drops.push(await sample(/\/move$/, "drop", () => source.dragTo(column(b.page, "In Progress")), /moved to In Progress/));
      } else {
        const [first, second] = await column(b.page, "To Do").getByRole("link").allInnerTexts();
        const source = dragHandle(card(column(b.page, "To Do"), first));
        drops.push(await sample(/\/reorder$/, "drop", () => source.dragTo(card(column(b.page, "To Do"), second)), /moved to a new place\./));
      }
    }
    report("Drag drop", size, drops);
    await b.context.close();
  });

  test(`AT-136.11: the task-detail Save shows Saving. within 100 ms at ${size} CSS pixels`, async ({ browser }) => {
    const word = stamp();
    const title = `Timing save ${word}`;
    const b = await signedInPage(browser, USERS.contributor, viewport);
    const project = await seedProject(b.page, `Timing task ${word}`, { todo: [title] });
    await b.page.goto(`/tasks/${project.tasks[title].id}`);
    await expect(b.page.getByRole("heading", { level: 2, name: new RegExp(`^${escapeRegExp(title)} \\(`) })).toBeVisible();
    const saves: number[] = [];
    for (let index = 0; index < SAMPLES; index += 1) {
      await enterOn(b.page.getByRole("button", { name: "Edit" }));
      const form = b.page.getByRole("form", { name: "Edit task" });
      await form.getByLabel("Title").fill(`${title} ${index}`);
      const held = await holdRequest(b.page, request("PATCH", /^\/api\/v1\/tasks\/[^/]+$/));
      await arm(b.page, "keydown", "editor");
      await enterOn(form.getByRole("button", { name: "Save" }));
      await expect.poll(() => held.count(), { message: "the held save of the sample" }).toBe(1);
      saves.push(await measured(b.page));
      held.release();
      await expect(b.page.getByRole("status").filter({ hasText: /^Saved\.$/ })).toBeVisible();
      await held.stop();
    }
    report("Task-detail Save", size, saves);
    await b.context.close();
  });
}
