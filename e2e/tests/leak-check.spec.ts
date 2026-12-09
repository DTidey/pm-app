// Packet 015 AC9, review round 4: the negative control of the N-017 leak check. Static pages,
// served by Playwright itself through a route, so the control needs no stack and no network.
// It proves that a frame with only the user bar fails the check, also when the page clears it a
// frame later, and that the signed-out shell passes.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import { focusLeaks } from "./browser-state";
import { type Report, forbiddenTexts, installRecorder, leakingReports } from "./leaks";
import { SIGN_OUT, SIGNED_IN_PREFIX, USERS } from "./support";

const ORIGIN = "https://leak-check.invalid";
const person = USERS.contributor;
// No project name and no task title: only the signed-in texts are forbidden.
const forbidden = forbiddenTexts(person, []);

// The signed-out shell of web/src/App.tsx.
const SIGNED_OUT_SHELL = '<h1>pm-app</h1><p><a href="/auth/login">Sign in</a></p>';
// The user bar of web/src/App.tsx, built from the constants of the sign-in steps.
const USER_BAR =
  `<h1>pm-app</h1><div class="user-bar"><p>${SIGNED_IN_PREFIX} ` +
  `<strong>${person.username}</strong> (${person.role})</p>` +
  `<button type="button">${SIGN_OUT}</button></div>`;
// The user bar for one frame, then the signed-out shell: a short flash of signed-in content.
const FLASH_SCRIPT =
  "<script>requestAnimationFrame(() => requestAnimationFrame(() => {" +
  `document.body.innerHTML = ${JSON.stringify(`<main>${SIGNED_OUT_SHELL}</main>`)};` +
  "}));</script>";

const PAGES: Record<string, string> = {
  "/user-bar": `<main>${USER_BAR}</main>`,
  "/user-bar-flash": `<main>${USER_BAR}</main>${FLASH_SCRIPT}`,
  "/signed-out": `<main>${SIGNED_OUT_SHELL}</main>`,
};

async function serveStaticPages(context: BrowserContext): Promise<void> {
  await context.route(`${ORIGIN}/**`, (route) => {
    const body = PAGES[new URL(route.request().url()).pathname];
    return body === undefined
      ? route.fulfill({ status: 404, body: "" })
      : route.fulfill({ contentType: "text/html", body: `<!doctype html><body>${body}</body>` });
  });
}

async function record(page: Page, context: BrowserContext, path: string): Promise<Report[]> {
  const reports: Report[] = [];
  await installRecorder(context, reports, () => true);
  await serveStaticPages(context);
  await page.goto(`${ORIGIN}${path}`);
  // Wait for the report of the first painted frame, not for a fixed time.
  await expect.poll(() => reports.some((report) => report.event === "first-frame")).toBe(true);
  return reports;
}

test("a frame with only the user bar fails the leak check", async ({ page, context }) => {
  const reports = await record(page, context, "/user-bar");
  const found = leakingReports(reports, forbidden).flatMap((leak) => leak.found);
  for (const text of [SIGNED_IN_PREFIX, person.username, person.role, SIGN_OUT]) {
    expect(found, `the leak check finds "${text}"`).toContain(text);
  }
});

test("a user bar that clears after one frame still fails the leak check", async ({
  page,
  context,
}) => {
  const reports = await record(page, context, "/user-bar-flash");
  // The end state alone looks signed out. Only the recorded frames show the flash.
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  await expect(page.getByText(SIGNED_IN_PREFIX)).toHaveCount(0);
  await expect.poll(() => reports.some((report) => report.text.includes("Sign in"))).toBe(true);
  expect(leakingReports(reports, forbidden)).not.toEqual([]);
});

test("the signed-out shell passes the leak check", async ({ page, context }) => {
  const reports = await record(page, context, "/signed-out");
  await expect(page.getByRole("link", { name: "Sign in" })).toBeVisible();
  expect(reports.length).toBeGreaterThan(0);
  expect(leakingReports(reports, forbidden)).toEqual([]);
});

// Packet 034: the negative control of the frame check of a tab that learns of a session end at
// its next focus (focusLeaks in browser-state.ts). Synthetic reports, no browser.
const userBar = `${SIGNED_IN_PREFIX} ${person.username} (${person.role})`;
const shownBefore = `pm-app\n${userBar}\nSign out\nData warehouse\nMap the source tables`;
const focusForbidden = forbiddenTexts(person, [
  "Data warehouse",
  "Map the source tables",
  "Fix the date parsing",
]);

function report(text: string): Report {
  return { event: "change", persisted: false, path: "/tasks/x", text };
}

test("a focus refresh that renders the view already shown passes the focus check", () => {
  const reports = [report(shownBefore), report("pm-app\nLoading."), report("pm-app\nSign in")];
  expect(focusLeaks(reports, focusForbidden, userBar, shownBefore)).toEqual([]);
});

test("a focus refresh that renders new data of A fails the focus check", () => {
  const reports = [report(`${shownBefore}\nFix the date parsing`), report("pm-app\nSign in")];
  const leaks = focusLeaks(reports, focusForbidden, userBar, shownBefore);
  const found = leaks.flatMap((leak) => leak.found);
  expect(found).toEqual(["Fix the date parsing"]);
});

test("any text of A after the first frame without the user bar fails the focus check", () => {
  const reports = [report("pm-app\nLoading."), report("pm-app\nSign in\nData warehouse")];
  const leaks = focusLeaks(reports, focusForbidden, userBar, shownBefore);
  const found = leaks.flatMap((leak) => leak.found);
  expect(found).toEqual(["Data warehouse"]);
});
