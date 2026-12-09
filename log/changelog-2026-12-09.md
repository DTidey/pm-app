# Packet 034: the browser state cases of AT-108 in Playwright

Packet: `docs/specs/034-at108-browser-cases.md`

## Why the tab switches use real focus events
- A probe in the runner image (Playwright 1.65.2, full Chromium in new headless mode) checked which events a tab switch fires:
  - `document.visibilityState` stays `visible` for every page. This includes a page after `bringToFront()`, a background tab of the same window, a minimised window, and `Page.setWebLifecycleState` frozen and active.
  - Playwright emulates focus by default. Every page reports `document.hasFocus()` true, and `bringToFront()` fires no `focus` event.
  - With `Emulation.setFocusEmulationEnabled` false, `bringToFront()` fires `blur` on the old tab and `focus` on the new tab, as in a browser of a person.
- The emulation setting does not survive a cross-site navigation, for example from `about:blank` to the stack. `focusTab()` therefore turns the emulation off just before each switch.
- The app listens to `focus`, `visibilitychange` and `pageshow` (`web/src/App.tsx`). Only `focus` and `pageshow` can be driven in headless Chromium. The Vitest tests of `App.test.tsx` cover the resume after a hidden period.
- A synthetic `dispatchEvent(new Event("focus"))` was not used. It tests the app, not the browser.

## Why the focus cases have their own frame check
- The first runs used the strict frame check of packet 015 in every case. The two-tab, account-switch and session expiry cases failed with one frame each.
- The frame texts showed the cause. A background tab learns of the session end only at its next focus. On that focus, the screen of the tab starts its own refresh, and `/me` starts at the same time.
  - Sign-out and expiry: the screen re-renders the same view of A once. Then `/me` answers 401, and the tab shows the sign-in link.
  - Account switch: the board refresh runs with the session cookie of B. It renders while the user bar and the filter of A are still on the screen. Then `/me` answers B, and the app clears the tab.
- The number of these frames changes from run to run (0 or 1), because it depends on which answer comes first.
- The app design keeps the view on a plain focus with no hidden period. The Vitest test "a plain focus with no hidden period hides nothing while /me runs" in `App.test.tsx` shows this.
- A real tab switch hides the page first. A person therefore gets the resume path, which hides the content until `/me` answers.
- AC-29 rule 9: content already shown cannot be recalled. Spec 025 gives "no queued refetch after sign-out" to packet 029. The live channel then purges the tab at once.
- `focusLeaks()` therefore checks two things:
  - Until the first frame without the user bar of A, a frame shows only forbidden texts that were already on the screen.
  - From that frame on, no frame shows any forbidden text.
- Back, Forward, the restored tab and the tab of the sign-out keep the strict check.
- The PR draft asks David whether packet 029 is the intended closure, or whether he wants a cross-tab signal earlier.

## Why the Back case leaves the task page before the sign-out
- `signOut()` in `web/src/api.ts` calls `history.replaceState(null, "", "/")`, then `location.replace("/auth/signed-out")`. Both replace the current history entry.
- In the first run, the task page was the current entry, so Back never reached it. The case now opens the list with client routing before the sign-out. The task page entry stays in the history.

## Why the restored tab expects "This project was not found."
- Viewer cannot read Data warehouse. The board answers as for a missing project, so the page shows "This project was not found.", not the access message of a readable project. The first run showed this.

## Why the expiry case reads `/me` in the page
- The first run used `context.request`. Node in the runner does not trust the throwaway CA, because only the NSS database of Chromium holds it. The certificate check stays on, so the request failed.
- An in-page `fetch("/api/v1/me")` carries the session cookie and no `X-PM-Interaction` marker. It never counts as activity (SES-01 item 3), so it cannot keep the session alive.

## Why the idle limit is in the env file
- `run_e2e.py` already writes every value of the run into its env file. `PM_SESSION_IDLE_SECONDS=60` joins them. The Compose interpolation `${PM_SESSION_IDLE_SECONDS:-1800}` of `api-dev` reads it.
- 60 is `MIN_IDLE_SECONDS`. The API refuses a lower value at start-up. The absolute limit keeps its default, 28800, which is more than 60.
- The other tests of the run take less than 60 seconds without a user action, so the short limit changes nothing for them. Each test signs in again in its own browser context.

## Which users each case uses
- Sign-out, Back and Forward, and the restored tab: owner, then viewer. Viewer cannot read Private budget, Research pipeline or Data warehouse, and has no My tasks.
- Account switch: owner, then contributor. Both have My tasks and the board filters. Contributor cannot read Private budget.
- The cases compute the data of each user at run time with in-page reads. The walk-through adds a project, and a fixed list does not see it.

## Negative controls
- Control 1: the `pageshow` handler of `App.tsx` turned off, and the `Screen` key without the user ID.
  - The Back and Forward case failed: a first frame after a restore from the cache showed data of A.
  - The restored-tab case passed. The `visibilitychange` resume also hides a restored page, as in packet 015, review round 2.
  - The account-switch case passed. The switch first sets the session to "loading", so the whole signed-in tree unmounts. The key is a second guard.
- Control 2: the `pageshow` handler and the `visibilitychange` resume turned off, and `clearBrowserState()` skipped on an account switch.
  - The restored-tab case failed: the restored board kept the user bar of owner.
  - The Back and Forward case and the packet 015 Back test failed.
  - The account-switch case failed: the My tasks address kept the filter query of owner.
- The focus check has its own negative control in `leak-check.spec.ts`, with synthetic reports.
- The faults were local edits of `web/src/App.tsx`, restored with the editor. `git diff web/` is empty.

# Packet 034, round 2: Codex findings and PM-23 A

## Why the focus check stays
- David decided PM-23 A on 2026-12-09: the focus frame before `/me` answers is accepted until packet 029. The comment of `focusLeaks()` names it as a known gap.

## Why a `visibilitychange` report is a snapshot before the paint
- The first round 2 run failed five tests with `visibilitychange` reports. Each one showed the content of a document that entered or left the back-forward cache.
- Chromium fires the event on a restored document before `pageshow`, so the browser has not painted it yet. On a document that enters the cache, the page is no longer shown.
- The recorder therefore treats it like `pageshow`: the report itself is not a leak. A first-frame report follows each change to visible, and the leak check reads that frame.

## Why the Dex pages report no field values
- Chromium restores typed form values on Back. The Dex login form then holds the e-mail address of the person, which the leak check forbids. That value belongs to the identity provider, not to the application.

## Why a screen 401 is a question, not a fix
- A temporary Vitest test showed that `onSignedOut()` keeps `history.state`, `localStorage` and `sessionStorage` when a screen 401 answers before `/me`. The later `/me` 401 changes nothing, because the sign-out marks every pending read as applied.
- The brief says: report it, do not fix the app. The expiry case asserts the purge, so it fails when this order happens. The test file is restored.

## Why the address check lists keys
- An ID-or-lowercase-word rule accepted `?q=confidential`. `ADDRESS_QUERY` now lists the keys that the board and My tasks write, and the values of each key. The API query `q` and the Done scope never reach a page address.

## Why the restore flash is a question, not a fix
- The first recorded round 2 run failed the restored-tab case. Both first-frame reports after the restore showed the board and the user bar of owner.
- A first-frame report reads the page in `requestAnimationFrame`, before the paint of that frame. So the browser painted the old session for one frame.
- The `pageshow` handler of the app sets React state. React commits it in a later task, so the commit can come after the first frame. The packet 015 Back test has the same check and the same exposure.
- The check stays strict, because AT-108 says "even briefly". The PR draft asks David about a small web fix. The run record keeps the failed run.

# Packet 034, round 3: the restore paint and the screen 401 purge (PM-29 A)

## Why `flushSync` in the restore and resume handlers
- React gives a `pageshow` or `visibilitychange` update the default priority. It commits the update in a later task, so the browser can paint the old frame first. Round 2 saw this in 2 of 4 runs.
- `flushSync` commits the hide in the event task, before the next rendering step. The content shows again only after `/me` answers, as before.
- A Vitest test dispatches the event without `act()` and reads the page at once. It failed on `7ec58da`.

## Why `onSignedOut()` calls `clearBrowserState()`
- A screen 401 proves that the session ended. The `/me` path already purged before it rendered the signed-out page. The screen path now does the same.
- `clearBrowserState()` now replaces the history state before its asynchronous Cache Storage step. The sign-out flow calls the purge twice: once in `onSignedOut()` with the current path, then with "/". Both history writes now run in this order.

## Why `historyStep()` waits for the document
- An exploratory run lost the page target: the next Back started while a Dex page still loaded. The step now waits until a page outside the application has a complete document.
- `waitForLoadState("load")` was not usable. A page from the back-forward cache fires no load event, so the wait never ended.

## Why the switch case seeds only the session storage
- localStorage and the Cache Storage belong to the whole origin. A sign-in of B in a new tab purges nothing, because the new document has no earlier user. A shared seed therefore fails B's first view in that tab. The PR draft asks David about this.
