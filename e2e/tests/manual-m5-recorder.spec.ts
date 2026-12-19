// Packet 063, round 4: the negative controls of the page-side recorders of manual-announce.ts.
// The held, conflict and M4 checks rely on these recorders to see a short message or a short
// board change. Each control makes such a change on a static page and expects the recorder to
// catch it. The page needs no stack: page.setContent() gives the markup.
import { expect, test } from "@playwright/test";

import { announcements, boardChanges, recordAnnouncements, recordBoardChanges } from "./manual-announce";

const MARKUP = '<main><section class="board-column"><ul><li>Card</li></ul></section><div id="host"></div><p role="status"></p></main>';

test.describe("the page-side recorders (packet 063, negative controls)", () => {
  test("a new alert that shows and goes in one batch is recorded", async ({ page }) => {
    await page.setContent(MARKUP);
    await recordAnnouncements(page);
    await page.evaluate(() => {
      const alert = document.createElement("p");
      alert.setAttribute("role", "alert");
      alert.textContent = "The move is saved.";
      document.getElementById("host")?.append(alert);
      alert.remove();
    });
    await expect.poll(() => announcements(page)).toContain("The move is saved.");
  });

  test("a confirmation that is set and cleared in one batch is recorded", async ({ page }) => {
    await page.setContent(MARKUP);
    await recordAnnouncements(page);
    await page.evaluate(() => {
      const status = document.getElementsByTagName("p")[0];
      status.textContent = "Saved.";
      (status.firstChild as Text).data = "";
    });
    await expect.poll(() => announcements(page)).toContain("Saved.");
  });

  test("a board column that is added and removed as a whole is counted", async ({ page }) => {
    await page.setContent(MARKUP);
    await recordBoardChanges(page);
    await page.evaluate(() => {
      const column = document.createElement("section");
      column.className = "board-column";
      document.getElementById("host")?.append(column);
      column.remove();
    });
    await expect.poll(() => boardChanges(page)).toBeGreaterThan(0);
  });
});
