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
// changes, so a new entry proves a new announcement. Round 4: the recorder also reads the nodes
// that a mutation adds or removes (a new region has its parent as the target) and the old value of
// changed text. A detached node keeps its text, so a message that shows and goes in one batch of
// mutations is still recorded.
export function recordAnnouncements(page: Page): Promise<void> {
  return page.evaluate(() => {
    const log: string[] = [];
    (window as unknown as { pmAnnounced: string[] }).pmAnnounced = log;
    const isRegion = (element: Element) => ["status", "alert"].includes(element.getAttribute("role") ?? "");
    const regionOf = (node: Node) => (node instanceof Element ? node : node.parentElement)?.closest('[role="status"], [role="alert"]') ?? null;
    // The regions in a node: the node itself and every element in it with the role status or alert.
    const regionsIn = (node: Node): Element[] =>
      node instanceof Element ? [node, ...Array.from(node.getElementsByTagName("*"))].filter(isRegion) : [];
    new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        const region = regionOf(mutation.target);
        if (mutation.type === "characterData" && region !== null && (mutation.oldValue ?? "").trim() !== "") {
          log.push((mutation.oldValue ?? "").trim());
        }
        for (const node of [...Array.from(mutation.addedNodes), ...Array.from(mutation.removedNodes)]) {
          if (region !== null) {
            log.push((node.textContent ?? "").trim());
          }
          for (const inner of regionsIn(node)) {
            log.push((inner.textContent ?? "").trim());
          }
        }
        if (region !== null) {
          log.push((region.textContent ?? "").trim());
        }
      }
    }).observe(document.body, { subtree: true, childList: true, characterData: true, characterDataOldValue: true });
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
// recorder starts before an action, so a short change during a window still counts. Round 4: a
// column that is added or removed as a whole (its parent is the target) counts too.
export function recordBoardChanges(page: Page): Promise<void> {
  return page.evaluate(() => {
    const state = window as unknown as { pmBoardChanges: number };
    state.pmBoardChanges = 0;
    const inColumn = (node: Node) => (node instanceof Element ? node : node.parentElement)?.closest(".board-column") != null;
    const hasColumn = (node: Node) =>
      node instanceof Element && (node.classList.contains("board-column") || node.getElementsByClassName("board-column").length > 0);
    new MutationObserver((mutations) => {
      for (const mutation of mutations) {
        const moved = [...Array.from(mutation.addedNodes), ...Array.from(mutation.removedNodes)];
        if (inColumn(mutation.target) || moved.some(hasColumn)) {
          state.pmBoardChanges += 1;
        }
      }
    }).observe(document.body, { subtree: true, childList: true, characterData: true });
  });
}

export function boardChanges(page: Page): Promise<number> {
  return page.evaluate(() => (window as unknown as { pmBoardChanges?: number }).pmBoardChanges ?? -1);
}
