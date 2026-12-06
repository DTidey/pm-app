// Packet 015 AC9 (N-017, DEC-29.5, 03-access-control AC-29 C part): after sign-out, the browser
// Back button shows no signed-in content and no user data.
import { type Page, expect, test } from "@playwright/test";

import { type Named, USERS, signIn, signOut } from "./support";

// At most this many Back steps. The history before the application holds the Dex pages.
const MAX_BACK_STEPS = 6;

interface BoardColumnData {
  items: { title: string }[];
}

// The names and titles that the session can see, read in the page with the session cookie.
// An in-page read adds no history entry.
async function sessionData(page: Page, projectId: string): Promise<string[]> {
  return page.evaluate(async (id) => {
    const read = async (path: string) => (await fetch(path, { cache: "no-store" })).json();
    const projects = (await read("/api/v1/projects")) as { items: Named[] };
    const board = (await read(`/api/v1/projects/${id}/board`)) as { columns: BoardColumnData[] };
    return [
      ...projects.items.map((project) => project.name),
      ...board.columns.flatMap((boardColumn) => boardColumn.items.map((item) => item.title)),
    ];
  }, projectId);
}

function isApplicationPage(url: string): boolean {
  const path = new URL(url).pathname;
  return !path.startsWith("/dex") && !path.startsWith("/auth/");
}

async function expectNoSessionContent(page: Page, secrets: string[]): Promise<void> {
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText("Signed in as")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);
  const text = await page.locator("body").innerText();
  for (const secret of secrets) {
    expect(text, `page text after Back holds "${secret}"`).not.toContain(secret);
  }
  const storage = await page.evaluate(() => [localStorage.length, sessionStorage.length]);
  expect(storage, "localStorage and sessionStorage").toEqual([0, 0]);
  const status = await page.evaluate(async () => (await fetch("/api/v1/me")).status);
  expect(status, "GET /api/v1/me").toBe(401);
}

test("Back after sign-out shows no signed-in content and no user data (N-017)", async ({
  page,
  context,
}) => {
  // A recorder in every document sends the page text after each change and on pageshow, also
  // for a page from the back-forward cache. Only reports after the first Back count.
  const reports: string[] = [];
  let armed = false;
  await context.exposeBinding("pmE2eReport", (_source, text: string) => {
    if (armed) {
      reports.push(text);
    }
  });
  await context.addInitScript(() => {
    const target = window as unknown as { pmE2eReport?: (text: string) => Promise<void> };
    const report = () => void target.pmE2eReport?.(document.body?.innerText ?? "");
    new MutationObserver(report).observe(document, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    window.addEventListener("pageshow", report);
  });

  let secrets: string[] = [];
  await test.step("sign in as contributor, open the list, a board, then the list again", async () => {
    await signIn(page, USERS.contributor);
    await page.getByRole("link", { name: "Website relaunch" }).click();
    await expect(page).toHaveURL(/\/projects\/[0-9a-f-]{36}$/);
    await expect(page.getByRole("region", { name: /^To Do \(\d+\)$/ })).toBeVisible();
    const projectId = new URL(page.url()).pathname.split("/").pop() ?? "";
    secrets = await sessionData(page, projectId);
    expect(secrets).toContain("Website relaunch");
    expect(secrets.length).toBeGreaterThan(5);
    await page.getByRole("link", { name: "All projects" }).click();
    await expect(page.getByRole("heading", { name: "Projects" })).toBeVisible();
  });

  await test.step("sign out", async () => {
    await signOut(page);
  });

  await test.step("Back until the browser leaves the application: no session content", async () => {
    armed = true;
    let applicationPages = 0;
    for (let step = 0; step < MAX_BACK_STEPS; step += 1) {
      const before = page.url();
      await page.goBack();
      if (page.url() === before || !isApplicationPage(page.url())) {
        break;
      }
      applicationPages += 1;
      await expectNoSessionContent(page, secrets);
    }
    expect(applicationPages, "application pages reached with Back").toBeGreaterThanOrEqual(1);
    const leaks = reports.filter((text) => secrets.some((secret) => text.includes(secret)));
    expect(leaks, "page text with session data after Back").toEqual([]);
  });
});
