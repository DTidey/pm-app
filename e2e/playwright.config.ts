// Browser smoke test (packet 015). `make e2e-dev` runs it in the runner image against a
// throwaway stack. It never runs in `make test` or in the `CI` workflow. The `E2E` workflow runs
// `make e2e-dev` on push to main and on manual start (packet 016).
import { defineConfig, devices } from "@playwright/test";

// The one Node global that this file reads. The package has no @types/node.
declare const process: { env: Record<string, string | undefined> };

const baseURL = process.env.PM_E2E_BASE_URL;
if (!baseURL) {
  throw new Error("PM_E2E_BASE_URL is not set. Run `make e2e-dev`.");
}

export default defineConfig({
  testDir: "./tests",
  // The run script mounts the result folder of this run only, e2e/test-results/<run id>, at
  // /e2e/test-results. Git ignores it. Playwright empties this subfolder at the start, so it
  // cannot be the mount point itself, and it never empties the folder of another run.
  outputDir: "./test-results/playwright",
  // One stack, one worker. `walk-through` adds a project, so it runs after `sign-in`.
  workers: 1,
  fullyParallel: false,
  forbidOnly: true,
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 20_000 },
  reporter: [["list"]],
  use: {
    ...devices["Desktop Chrome"],
    // The full Chromium in new headless mode. The headless shell has no back-forward cache.
    channel: "chromium",
    baseURL,
    // The browser trusts the throwaway CA through its NSS database. The certificate check
    // stays on: no option and no browser flag turns it off.
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "sign-in", testMatch: "sign-in.spec.ts" },
    { name: "walk-through", testMatch: "walk-through.spec.ts", dependencies: ["sign-in"] },
    // Packet 029: two users on one new project board. A change of one reaches the other live.
    { name: "live-board", testMatch: "live-board.spec.ts", dependencies: ["sign-in"] },
    // Packet 030: two users on one task. A change of one reaches the open editor of the other.
    { name: "live-task", testMatch: "live-task.spec.ts", dependencies: ["sign-in"] },
    // Packet 082: the comment journey of each role, with a second reader live (AT-08, AT-29, AT-31).
    { name: "comments", testMatch: "comments.spec.ts", dependencies: ["sign-in"] },
    // Packet 076: the team board screen. Open, create, filter, sort, Move to and the phone layout.
    { name: "team-board", testMatch: "team-board.spec.ts", dependencies: ["sign-in"] },
    // Packet 079: drag, the reorder controls and the sorted drop on the team board, and the KX-07
    // usable position on Back to board.
    { name: "team-board-order", testMatch: "team-board-order.spec.ts", dependencies: ["sign-in"] },
    // Packet 081: the live team board. A change of one user reaches the team board of another.
    { name: "live-team-board", testMatch: "live-team-board.spec.ts", dependencies: ["sign-in"] },
    // Packet 095: AT-101 as written, the project-link case. T leaves the team board of four
    // watchers, watcher 4 reconnects with no replay, and watcher 5 sees nothing of T.
    { name: "at101", testMatch: "at101-left-board.spec.ts", dependencies: ["sign-in"] },
    // Packet 032: live notifications, and the polling fallback with a blocked socket.
    { name: "live-notifications", testMatch: "live-notifications.spec.ts", dependencies: ["sign-in"] },
    // Packet 088: status and comment notifications in the inbox (AT-64 comment part) and the
    // comment case of AT-84 on the project board and the team board.
    { name: "comment-notifications", testMatch: "comment-notifications.spec.ts", dependencies: ["sign-in"] },
    // Packet 096 (I3-10): select mode on both boards and the team retirement checklist.
    { name: "bulk-selection", testMatch: "bulk-selection.spec.ts", dependencies: ["sign-in"] },
    // Packet 099 (I3-14): the field administration screens and the promotion of a project field.
    { name: "field-admin", testMatch: "field-admin.spec.ts", dependencies: ["sign-in"] },
    // Packet 100 (I3-15): the task page field editors, the person picker and a card field.
    { name: "task-card-fields", testMatch: "task-card-fields.spec.ts", dependencies: ["sign-in"] },
    // Packet 109 (I3-17): the custom field filters and Sort by of both boards, by keyboard.
    { name: "field-filter-sort", testMatch: "field-filter-sort.spec.ts", dependencies: ["sign-in"] },
    // Packet 152 (I4-02): the project page. Open it from the board and the list, edit, viewer read.
    { name: "project-page", testMatch: "project-page.spec.ts", dependencies: ["sign-in"] },
    // Packet 153 (I4-03): the live project page. An edit and task changes reach a viewer's page.
    { name: "live-project-page", testMatch: "live-project-page.spec.ts", dependencies: ["sign-in"] },
    // Packet 154 (I4-04): set and change a RAG rating, the history, and the viewer read-only view.
    { name: "project-rag", testMatch: "project-rag.spec.ts", dependencies: ["sign-in"] },
    // Packet 157 (I4-12a): archive and restore a task on the task page, and the viewer has no control.
    { name: "task-archive", testMatch: "task-archive.spec.ts", dependencies: ["sign-in"] },
    // Packet 166 (I4-12b): archive and restore a project on the project page, with the axe-core scan.
    { name: "project-archive", testMatch: "project-archive.spec.ts", dependencies: ["sign-in"] },
    // Packet 070: the 90-day purge on a connected inbox (AT-64.8, AT-64.10). The host runs each
    // purge through the purge channel of run_e2e.py, with a new operator container each time.
    {
      name: "purge-invalidation",
      testMatch: "purge-invalidation.spec.ts",
      dependencies: ["sign-in"],
      timeout: 240_000,
    },
    // Packet 063: the manual sessions M1 to M5 and M7 of AT-31 and AT-136, automated. Each test
    // builds its own project. The 3-second holds and the role change make it the longest project.
    { name: "manual-sessions", testMatch: /manual-m[1-5]-[a-z0-9-]+\.spec\.ts$/, dependencies: ["sign-in"] },
    // Packet 105: the AT-136.11 measurement of the UX-01 feedback target at 1280 and 375 pixels.
    { name: "feedback-timing", testMatch: "feedback-timing.spec.ts", dependencies: ["sign-in"] },
    // Packet 063: axe-core scans of the Increment 2 screens against WCAG 2.2 A and AA.
    { name: "axe", testMatch: "axe-scan.spec.ts", dependencies: ["sign-in"] },
    // Review round 4: the negative control of the N-017 leak check, on static pages. The Back
    // test runs only when the control passes.
    { name: "leak-check", testMatch: "leak-check.spec.ts" },
    {
      name: "back-after-sign-out",
      testMatch: "back-after-sign-out.spec.ts",
      dependencies: ["leak-check"],
      // Review round 2: Playwright starts Chromium with --disable-back-forward-cache
      // (chromiumSwitches.ts, 1.65.2). Without it, Back can restore a page from the
      // back-forward cache, as in a browser of a person. Only this project drops the switch.
      use: { launchOptions: { ignoreDefaultArgs: ["--disable-back-forward-cache"] } },
    },
    // Packet 033: the AT-130 measurement. Only `make measure-at130` sets PM_E2E_MEASURE, so
    // `make e2e-dev` never has this project. The run takes minutes, so it has a long limit.
    // Round 2 (finding 8): no trace and no screenshot, because a trace holds the session cookie.
    // Playwright records no moving picture unless a project asks for it, and none does.
    ...(process.env.PM_E2E_MEASURE === "at130"
      ? [
          {
            name: "at130",
            testMatch: /measure\/at130\.spec\.ts$/,
            timeout: 3_600_000,
            use: { trace: "off" as const, screenshot: "off" as const },
          },
        ]
      : []),
    // Packet 034: the browser state cases of AT-108 (spec 025, build plan 034). They use the
    // recorder of the leak check, so they run after its negative control. The back-forward cache
    // stays on, as in a browser of a person. The session expiry case waits for the idle limit
    // of the e2e stack (60 seconds plus the server tolerance), so this project has a longer limit.
    {
      name: "at108",
      testMatch: /at108-[a-z-]+\.spec\.ts$/,
      dependencies: ["leak-check"],
      timeout: 240_000,
      use: { launchOptions: { ignoreDefaultArgs: ["--disable-back-forward-cache"] } },
    },
    // Packet 160 (I4-06): publish, correct and withdraw an update, the viewer read-only view, the
    // live withdrawal on a viewer's page and the axe-core scan of the updates section.
    { name: "project-updates", testMatch: "project-updates.spec.ts", dependencies: ["sign-in"] },
    // Packet 161 (I4-14): the bulk archive of Done tasks on the project board (AT-141).
    { name: "bulk-archive", testMatch: "bulk-archive.spec.ts", dependencies: ["sign-in"] },
    // Packet 165 (I4-11): grant add and removal, the visibility change, the owner transfer and the
    // viewer read-only view of the access section, with the axe-core scan (AT-14, AT-19, AT-143).
    { name: "project-access", testMatch: "project-access.spec.ts", dependencies: ["sign-in"] },
    // Packet 162 (I4-08): create, managed edit, correct and withdraw a risk/issue, the viewer
    // read-only register and the axe-core scans of the register, the detail and two Dialogs.
    { name: "risks-issues", testMatch: "risks-issues.spec.ts", dependencies: ["sign-in"] },
    // Packet 167 (I4-13): the archived task list with Restore, the board of an archived project,
    // the project page counts by scope and the "Include archived" switch, with axe-core scans.
    { name: "archive-views", testMatch: "archive-views.spec.ts", dependencies: ["sign-in"] },
    // Packet 168 (I4-15b): custom values on the project page and on a risk/issue, with axe scans.
    { name: "record-values", testMatch: "record-values.spec.ts", dependencies: ["sign-in"] },
    // Packet 172 (I4-16b): the project and risk/issue field screens, AT-56 and AT-76, with axe scans.
    { name: "record-field-screens", testMatch: "record-field-screens.spec.ts", dependencies: ["sign-in"] },
  ],
});
