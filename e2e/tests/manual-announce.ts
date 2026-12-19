// Packet 063: the announcement checks of manual session M4 (AT-31.7). A screen reader announces
// a live region when its content changes. These helpers check the politeness of a role=status
// region and record each change of its text in the page.
import { type Page, expect } from "@playwright/test";

import { notice } from "./manual-support";

// A status region that announces politely: role=status (getByRole), with no aria-live attribute
// (role=status is polite by its role) or with aria-live="polite". "off" and "assertive" fail.
export async function expectPolite(page: Page, text: string | RegExp): Promise<void> {
  const region = notice(page, text);
  await expect(region).toBeVisible();
  expect([null, "polite"], "the aria-live value of the status region").toContain(await region.getAttribute("aria-live"));
}

// Record every change of the text of a live region in the page: role=status (polite) and, since
// round 3, role=alert (assertive). A screen reader announces a live region when its content
// changes, so a new entry proves a new announcement.
export function recordAnnouncements(page: Page): Promise<void> {
  return page.evaluate(() => {
    const log: string[] = [];
    (window as unknown as { pmAnnounced: string[] }).pmAnnounced = log;
    new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        const node = mutation.target;
        const element = node instanceof Element ? node : node.parentElement;
        const region = element?.closest('[role="status"], [role="alert"]');
        if (region) {
          log.push((region.textContent ?? "").trim());
        }
      }
    }).observe(document.body, { subtree: true, childList: true, characterData: true });
  });
}

export function announcements(page: Page): Promise<string[]> {
  return page.evaluate(() => [...((window as unknown as { pmAnnounced?: string[] }).pmAnnounced ?? [])]);
}

// After a change of A, a status region of B gets the text again: a new announcement, not the
// notice that an earlier change left.
export async function expectNewAnnouncement(page: Page, since: number, text: string): Promise<void> {
  await expect.poll(async () => (await announcements(page)).slice(since), { message: `a new announcement of "${text}"` }).toContain(text);
  await expectPolite(page, text);
}

// Count every change of the cards of the board columns (added, removed or changed text). The
// recorder starts before an action, so a short change during a window still counts.
export function recordBoardChanges(page: Page): Promise<void> {
  return page.evaluate(() => {
    const state = window as unknown as { pmBoardChanges: number };
    state.pmBoardChanges = 0;
    new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        const node = mutation.target;
        const element = node instanceof Element ? node : node.parentElement;
        if (element?.closest(".board-column")) {
          state.pmBoardChanges += 1;
        }
      }
    }).observe(document.body, { subtree: true, childList: true, characterData: true });
  });
}

export function boardChanges(page: Page): Promise<number> {
  return page.evaluate(() => (window as unknown as { pmBoardChanges?: number }).pmBoardChanges ?? -1);
}
