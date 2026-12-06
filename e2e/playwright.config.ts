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
  ],
});
