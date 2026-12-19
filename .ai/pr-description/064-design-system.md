# feat(web): bring in the design system and the Studio look (packet 064)

## Summary
- This packet brings in the design system that ARCHITECTURE.md names and restyles every screen in the "Studio" direction. David chose it on 2026-12-18.
- Tailwind CSS v4 with its Vite plugin builds the one stylesheet, `web/src/styles/index.css`. The Studio tokens are in `web/src/styles/theme.css` (`@theme`). `web/src/styles.css` is gone.
- shadcn/ui on Base UI, not Radix (David's change of 2026-12-18, the shadcn/ui default since July 2026):
  - `shadcn init -t vite -b base -p nova` and `shadcn add`, CLI 4.24.1, style `base-nova`
  - Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible in `web/src/components/ui/`, themed with the tokens
  - `cn` replaces `clsx` and `tailwind-merge`. No Radix package, `clsx`, `tailwind-merge` or `class-variance-authority` is in package.json or the lock file.
- App shell: a top bar with the "Moving card" mark, the wordmark "pm·app" (the dot in the accent colour) and the favicon. `web/src/brand.ts` holds the working name. On a narrow screen a Base UI Collapsible Menu button opens the navigation.
- Card controls (Move to and the reorder actions) show on hover and on focus within the card on a wide screen with hover. They always show on a narrow screen and on a device without hover. Opacity only, so they stay in the Tab order.
- Task page: a main panel, a facts side panel and an activity panel. The DOM order does not change. The status shows as a coloured chip.
- No text, route, role, accessible name, live-region text or behaviour changes. No E2E test changed.
- Two existing Vitest files gain checks: `App.test.tsx` (25 lines added) and `ProjectList.test.tsx` (12 lines added). The shared `testSetup.ts` gains the list check (27 lines added). `git diff origin/main -- web/src` shows no removed line in these files. No existing assertion is removed or relaxed.
- Round 2 (Codex review of `60049e5`):
  - no wordmark link while the session loads or a resumed tab waits for `/me` (DEC-29.5)
  - the focus goes to the Menu button after a navigation from the open narrow menu
  - disabled buttons dim by colour, so the focus outline keeps full strength
  - lists keep their markers or get `role="list"`
  - wide tables scroll in their own named box, so no screen scrolls sideways at 320 px or 375 px
  - the lock file keeps the resolutions of main for unrelated packages
  - the built app runs under the production CSP with no violation
  - the spec commit now comes first on the branch.
- Round 3 (Codex review of `b925b58`):
  - the build writes `web/dist/third-party-licenses.md` with the licence text of every bundled package
  - on a narrow screen the inbox link with its unread count stays in the top bar, outside the Menu
  - the top bar is sticky on a wide screen only, with `scroll-padding-top`, so the focus is never under it
  - a navigation from a page link no longer moves the focus to the Menu button
  - a dragged card keeps full opacity and gets a dashed accent border
  - the lock keeps the `libc` fields of main.
- Round 4 (Codex review of `3f19e23`):
  - the card controls also show on any device with a coarse pointer, for example a touch laptop with a mouse
  - a search from the open narrow Menu focuses only the Search results heading, as on main
  - a keyboard focus on the inbox link stays on it when the viewport crosses the breakpoint
  - 200-character unbroken user text wraps, so no screen scrolls sideways at 320 px or 375 px
  - `make e2e-clean` no longer runs. Each run removes only its own resources.
- Round 5 (Codex review of `7c66328`):
  - one focus invariant for the narrow Menu, in `AppShell.tsx` and in spec AC6
  - a search submission is marked explicitly. Back or Forward with the focus in the search box focuses the Menu button again
  - a second search on the search screen closes the Menu, and the heading takes the focus
  - a change to the narrow layout with the focus in the user bar opens the Menu
  - Escape works on the Menu button and in the Menu panel only
  - the test plan no longer tells a reviewer to run `make e2e-clean`.
- Round 6 (Codex review of `b910dda`):
  - the unread count reader stays mounted in one place, so a resize starts no count request and keeps the count
  - a change to the wide layout with the focus on the Menu button focuses the first navigation link
  - a blank search from the open Menu closes it and focuses the Menu button, also on the search screen
  - the table box is a named region with a Tab stop only while the table overflows (PM-165 A)
  - the focus invariant names screens that move the focus on arrival, as the Search results heading does.
- Round 7 (Codex review of `6967ac0`, round approved by David on 2026-12-19):
  - the unread count belongs to the session and role that read it, so a sign-out or an account switch never shows the old count
  - the licence report also holds the notices of Tailwind CSS, Vite and Rolldown, and the build fails without a notice
  - a click on Menu that closes it focuses the Menu button, because Safari does not focus a button on click
  - the main links sit in a neutral wrapper, so the shell has the landmarks of main.
- Round 8 (Codex review of `dc5ab4c`, a tightly scoped round approved by David on 2026-12-19):
  - App drops the stored unread count when `/me` confirms another user, role or session, so a role change and back never shows a stale count
  - the licence guard needs licence text under each of the eleven package headings, not the heading alone.
- Round 9 (Codex review of `fcc19f2`, approved by David on 2026-12-19, PM-168 A):
  - a count generation replaces the per-key clear of round 8. It adds 1 for every change of the user, the role or the session that `/me` confirms
  - each generation sends a fresh count request, and a count of an earlier generation never shows. That covers two role changes in one update and a new session of the same user and role.
- Round 10 (CodeQL on PR #116, PM-175 A): the Studio mock-up accepts only known values and escapes every value in its markup. That closes the two `js/xss-through-dom` alerts in `docs/design/studio-mockup.html`. No app code changed.

## Spec
- Spec: `docs/specs/064-design-system.md`
- Test plan: `docs/test-plans/064-design-system.md`
- PR draft path: `.ai/pr-description/064-design-system.md`
- Requirements covered:
  - UX-01 (C / P): the reusable design system and clear status labels
  - ARCHITECTURE.md 3.3 Styling (C, DEC-15) and Components (P, now Base UI), 9.3 tokens (P) and the accessibility target (C, DEC-11)
  - CSP-01 (C), KX-08, KX-09 and KX-10 (C): no behaviour change
  - AT-31, AT-108 and AT-136: the existing tests run unchanged.

## Acceptance Criteria
- [x] AC1: `web/package.json` holds exactly the approved packages of the dependency table, pinned exactly, and `package-lock.json` agrees. Each package of main keeps its lock fields, apart from the three changes that "Lock file metadata" names. No Radix package, `clsx`, `tailwind-merge`, `class-variance-authority`, `shadcn`, `tw-animate-css` or font package is in either file. `package.json` has no `overrides`.
- [x] AC2: Tailwind CSS v4 builds the styles. `main.tsx` imports `./styles/index.css`, the only stylesheet import. `web/src/styles.css` does not exist. The source has no inline style and no `<style>` element.
- [x] AC3: `web/src/styles/theme.css` defines the tokens of the token table with `@theme`. Each pair of the contrast table meets its ratio, computed from the file.
- [x] AC4: `web/src/components/ui/` holds Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible from the shadcn/ui CLI, style `base-nova`. They use the tokens. They import no Radix package and use no `asChild`. `web/components.json` names the style `base-nova`.
- [x] AC5: The signed-in top bar shows the mark, the wordmark link to the project list, the navigation, search, inbox, the signed-in text and Sign out. The `<h1>` text stays "pm-app". `brand.ts` is the one place of the name. `index.html` links the favicon. While the session loads and while a resumed tab waits for `/me`, the top bar has no link to the project list. Round 7: the main links sit in a neutral wrapper with no landmark role and no name. The landmarks of the signed-in shell are the landmarks of main: `main`, `search` and the screen regions.
- [x] AC6: On a narrow viewport, a Menu button with `aria-expanded` controls the navigation. One invariant holds for the focus: no change of route, layout or Menu state hides the element that has the focus. If the Menu closes while it holds the focus, the focus goes to the Menu button. A screen that moves the focus itself on arrival, as on main, keeps that focus. The cases:
- [x] AC7: On a wide viewport with hover and no coarse pointer, the card controls show on `:hover` and `:focus-within` only. The query is `(hover: hover) and (not (any-pointer: coarse)) and (width > 60rem)`. On every other device, for example a narrow viewport, `(hover: none)` or a touch laptop with a mouse, they always show. The controls stay in the DOM and in the Tab order on every viewport.
- [x] AC8: Every existing Vitest test passes. Two existing test files gain checks: `App.test.tsx` and `ProjectList.test.tsx`. No existing assertion is removed or relaxed.
- [x] AC9: The focus indicator is a 3 px outline in the ring colour. It keeps 3:1 or more, also on a disabled or `aria-disabled` button. Transitions change only opacity and colour. `prefers-reduced-motion: reduce` turns them off.
- [x] AC10: `make e2e-dev` passes with the unchanged E2E tests. After the run, only the resources that carry the run id of this run are removed, if any are left. `make e2e-clean` does not run, because it removes every e2e run on the machine.
- [x] AC11: ARCHITECTURE.md records that packet 064 brought Tailwind CSS v4 and shadcn/ui. It names Base UI, not Radix, for the component primitives, with the reason. The old text stays in "Superseded by packet 064" notes. The file keeps CRLF line endings.
- [x] AC12: Each `ul` and `ol` keeps its list role: it has visible markers or `role="list"`.
- [x] AC13: No screen scrolls sideways at the page level at 320 px or 375 px. This holds with 200-character unbroken user text, for example a project name, a task title or a description. A wide table scrolls inside its own box. The box is a named region with a Tab stop only while the table overflows it. This is the one role and focus exception of the packet. The reason: a keyboard user must reach and scroll a box that scrolls (WCAG 1.4.10 and 2.1.1). A table that fits keeps the roles and the Tab order of main.
- [x] AC14: The built app shows no CSP violation under the production policy of `security-headers.inc.template`. The built `index.html` has no inline style, and the favicon is a separate file.
- [x] AC15: `npm run build` writes `web/dist/third-party-licenses.md` with the licence text of every bundled package. That includes Tailwind CSS, Vite and Rolldown, whose code is in the bundle. The build fails when a notice is missing. Round 8: a heading without licence text below it counts as missing.
- [x] AC16: On a narrow viewport the inbox link with its unread count shows outside the closed Menu and takes the focus by Tab. One inbox link exists. When the viewport crosses the breakpoint, a focus on the inbox link moves to the new inbox link. A resize starts no count request and keeps the count, also while a resumed tab waits for `/me`. The count belongs to the session and role that read it. A sign-out, an expiry or an account switch never shows the old count. Round 9: every change of the user, the role or the session that `/me` confirms starts a new count generation with a fresh count request. A count of an earlier generation never shows.
- [x] AC17: A focused control is never hidden under the top bar. The top bar is sticky on a wide viewport only, and the page keeps a focused control below it.
- [x] AC18: A dragged card keeps full opacity. Its drag border has 3:1 or more against the column.

## Dependencies

| Package | Version | License | Kind |
|---|---|---|---|
| `tailwindcss` | 4.3.5 | MIT | development |
| `@tailwindcss/vite` | 4.3.5 | MIT | development |
| `@base-ui/react` | 1.10.0 | MIT | runtime |
| `cn` | 0.5.2 | MIT | runtime |
| `lucide-react` | 1.94.0 | ISC | runtime |

- Transitive runtime packages of `@base-ui/react`, all MIT: `@base-ui/utils` 0.6.0, `@floating-ui/core` 1.8.1, `@floating-ui/dom` 1.8.1, `@floating-ui/react-dom` 2.1.10, `@floating-ui/utils` 0.2.13, `reselect` 5.3.0, `use-sync-external-store` 1.7.0 and `@babel/runtime` 7.29.17.
- Not kept: `shadcn`, `tw-animate-css` and `@fontsource-variable/geist`, which `shadcn init` added. `class-variance-authority` is not kept either, because it depends on `clsx`. An npm override to `cn` works with npm 10, but the local npm 9.2 rejects it. David accepted fewer packages than approved in round 2.

### Lock file against `origin/main` (round 3)
- The comparison reads every field of every lock entry, metadata included.
- Changed versions: none. Round 2 restored `@babel/code-frame` and `@babel/helper-validator-identifier` to 7.29.17, and the entry of the optional vitest peer `@opentelemetry/api` as on main.
- Changed metadata, from the new packages only:
  - `@babel/runtime` 7.29.17 loses `dev`, because `@base-ui/react` needs it at run time.
  - `@types/react` and `csstype` become `devOptional`, because `@types/react` is an optional peer of `@base-ui/react`.
- Round 3 restored the `libc` fields (`glibc`, `musl`) of the six `@rolldown/binding-linux-*` entries exactly as on main. An npm version difference dropped them. Round 2 called the changed list "none" without checking these fields.
- Removed: none.
- Added, from `@base-ui/react`: `@base-ui/react` 1.10.0, `@base-ui/utils` 0.6.0, `@floating-ui/react-dom` 2.1.10, `@floating-ui/dom` 1.8.1, `@floating-ui/core` 1.8.1, `@floating-ui/utils` 0.2.13, `reselect` 5.3.0, `use-sync-external-store` 1.7.0.
- Added, from `cn` and `lucide-react`: `cn` 0.5.2, `lucide-react` 1.94.0.
- Added, from `tailwindcss` and `@tailwindcss/vite`: `tailwindcss` 4.3.5 and `@tailwindcss/vite` 4.3.5. These come with them:
  - `@tailwindcss/node` 4.3.5, with `enhanced-resolve` 5.27.3, `graceful-fs` 4.2.12, `tapable` 2.3.6, `jiti` 2.7.0, `@jridgewell/remapping` 2.3.5 and `@jridgewell/gen-mapping` 0.3.13
  - `@tailwindcss/oxide` 4.3.5 and its 12 optional platform packages, 4.3.5 each
  - under `@tailwindcss/oxide-wasm32-wasi`: `@emnapi/core` 1.11.3, `@emnapi/runtime` 1.11.3, `@emnapi/wasi-threads` 1.2.3, `@napi-rs/wasm-runtime` 1.2.2, `@tybys/wasm-util` 0.10.3 and `tslib` 2.8.1.
- Every added package comes from an approved package. A script read the `dependencies` and `optionalDependencies` of each lock entry to check this.
- `npm ci` with npm 9.2 succeeds in this worktree and leaves the lock unchanged.

### Licence notices (rounds 3 and 7)
- `web/vite.config.ts` sets the Vite 8 option `build.license` with `fileName: "third-party-licenses.md"`. The Vite type definitions document the option.
- `npm run build` writes `web/dist/third-party-licenses.md` (11.09 kB). The Dockerfile copies `web/dist/` whole into the proxy image, so the image carries the file. The Dockerfile and Nginx do not change.
- The file lists each bundled package with its licence text:
  - `@base-ui/react` 1.10.0, `@base-ui/utils` 0.6.0, `@floating-ui/utils` 0.2.13 and `cn` 0.5.2 (MIT)
  - `lucide-react` 1.94.0 (ISC), with the MIT notice of Feather and the list of the icons that come from Feather
  - `react` 19.3.1, `react-dom` 19.3.1 and `scheduler` 0.28.0 (MIT).
- `tests/test_design_tokens.py::test_build_emits_the_licence_notices` checks the option.

- Round 7: the Vite report reads only the JS chunks. A build plugin in `web/vite.config.ts` adds three more notices, because their code is in the bundle too:
  - `tailwindcss` 4.3.5 (MIT): Preflight and the utilities in the CSS bundle, with the copyright of Tailwind Labs
  - `vite` 8.4.2 (MIT): the module preload polyfill in the JS bundle, with the Vite core licence
  - `rolldown` 1.4.0 (MIT): the runtime helpers in the JS bundle.
- Round 7: an unminified build lists the source of each bundled module. It shows only these eleven packages and the application source. The plugin fails the build when one of the eleven notices is missing.
- Round 7: the Docker `web-build` stage built the report with all eleven packages. The check image had a unique tag and was removed.

## Contrast ratios (computed from `theme.css`)
- Text: foreground on background 15.44:1, on card 16.55:1. Muted text 5.30:1, 5.68:1 and 4.85:1 on muted. Links (primary) 6.26:1 on card and 5.84:1 on background. White on primary 6.36:1.
- Status chips: To Do 5.39:1, In Progress 4.55:1, Blocked 5.41:1, Done 4.53:1. Alerts 6.14:1.
- Controls: the control border 4.00:1 on card and 3.73:1 on background. The focus outline 5.35:1 on muted and 6.26:1 on card.
- Round 3, a dragged card: full opacity, so the text and the focus outline keep their normal contrast. The dashed accent border has 5.35:1 against the muted column. Opacity 0.45 gave the title 2.94:1, the muted text 1.98:1 and the outline 2.11:1.
- Round 2, an `aria-disabled` button (for example Up on the first card): the focus outline keeps 6.26:1 on card and 5.35:1 on muted. Its text has 5.68:1 on card and 4.85:1 on muted. The old opacity 0.55 gave the outline 2.47:1 on card.

## Bundle size (vite build, gzip in brackets)

| Build | CSS | JS |
|---|---|---|
| Before, `8eb6ac7` | 2.32 kB (0.88 kB) | 342.22 kB (102.48 kB) |
| After, this packet (round 4) | 27.28 kB (6.55 kB) | 403.58 kB (126.15 kB) |

The build also writes `third-party-licenses.md` (11.09 kB).

The favicon adds one file of 0.44 kB (0.22 kB).

The CSS grows by Tailwind's base rules and the utilities. The JS grows by Base UI (Input, Collapsible, `useRender`), `cn` and the Lucide icons.

## Screenshots
Round 2 took them from the built `web/dist` under the production CSP, on a throwaway e2e stack (`e2e/run_e2e.py`), not the demo stack. They are in `.ai/screenshots/064/`:
- `board-1280.png`, `board-1280-hover.png` (card controls by hover), `board-1280-focus.png` (card controls by keyboard focus), `board-1280-filters.png`
- `board-1280-disabled-focus.png`: the full-strength focus outline on the `aria-disabled` Up button
- `board-375.png` (controls always shown), `nav-375-open.png`, `nav-375-closed.png` (after Escape, focus on Menu)
- `task-1280.png`, `task-edit-1280.png`, `task-375.png`
- `project-list-1280.png`, `project-list-375.png` and `project-list-320.png` (the table scrolls in its own box, focus on Menu after Enter on Projects), `project-form-1280.png`
- `my-tasks-1280.png`, `search-1280.png`, `inbox-1280.png`, `signed-out-1280.png`
- `admin-users-1280.png`, `admin-users-375.png`, `admin-teams-1280.png`, `admin-team-members-1280.png`
- `nav-375-closed.png` and `board-375.png` also show the inbox link beside the Menu button (round 3).
- `focus-1280-menu-none.png`, `focus-375-menu-closed.png` and `focus-375-menu-open.png`: the end of each focus walk (round 3).
- `csp-report.json`: the CSP check, the page widths and the positive control. `focus-report.json`: the focus walks and the negative control.

The runner image has no Segoe UI, so the screenshots show the `system-ui` fallback font.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Dependencies: five direct packages with exact pins and eight transitive runtime packages, all MIT or ISC. `npm audit` finds no vulnerability. The no-eval check of the bundle passes.
  - CSP-01: no component injects a `<style>` element. Base UI injects one only for ScrollArea, Select with `alignItemWithTrigger` and PasswordField. This packet uses none of them. The Collapsible sets CSS custom properties through the CSSOM only.
  - The favicon is a packaged file under `/assets/`, not a `data:` address (`img-src 'self'`). No CDN, font or remote stylesheet.
  - The wordmark uses CSS `content: attr(...)` on constant attributes only.
  - Round 2 (DEC-29.5): the wordmark is no link while a resumed tab waits for `/me`.
  - Round 2: the built app shows no CSP violation under the production header. "CSP check" under Validation gives the method.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree and left the shared `.venv` unchanged.
- Round 9 `make lint`: passed. Ruff, mypy (no issue in 363 source files), import-linter (4 of 4 contracts kept), tsc and ESLint.
- Round 9 `make test`: passed. pytest 3924 passed in 19.4 minutes. Vitest 1005 passed in 44 files. The build with the licence guard and the no-eval check passed.
- Round 9 `make security`: passed. Bandit found no issue. pip-audit and `npm audit` in `web/` and in `e2e/` found no vulnerability.
- Round 9 `make precommit`: passed.
- Round 9 `make e2e-dev`: 46 passed in 5.1 minutes, with the unchanged E2E tests. Run id `34ef135d6f4d`. The run removed its own resources. A check by run id found nothing left, so nothing needed removal. `make e2e-clean` did not run.
- `.github/scripts/validate_pr.py` passes on this draft as the PR body.
- Reviewers: run `UV_NO_SYNC=1 make e2e-dev` only. Do not run `make e2e-clean`, because it removes every e2e run on the machine. Remove only the resources that carry the run id of your run, if any are left.

### Focus in the narrow Menu (rounds 5 to 9, AC6)
The invariant: no change of route, layout or Menu state hides the element that has the focus. If the Menu closes while it holds the focus, the focus goes to the Menu button. A screen that moves the focus itself on arrival, as on main, keeps that focus.

| Change | Focus ends on | Visible |
|---|---|---|
| Enter on a link in the open Menu | Menu button | Yes |
| Enter on a page link with the Menu open | Where the new screen puts it, as on main | Yes |
| Non-empty search from the open Menu, also on the search screen | Search results heading, once. The Menu closes | Yes |
| Blank search from the open Menu, on any route, the search screen included | Menu button. The Menu closes | Yes |
| Back to the search screen with a remembered term | Search results heading, as on main. The Menu closes | Yes |
| Resize narrow to wide with the focus on the Menu button, Menu open or closed | First link of the main navigation | Yes |
| Resize with the inbox count shown, also while a resumed tab waits for `/me` | No change of focus. No count request, and the count stays | Yes |
| Table that fits | No region, no name, no Tab stop, as on main | Not focusable |
| Table that overflows its box | The box is a named region with a Tab stop. A Tab reaches it | Yes |
| Click on Menu with the focus in the Menu search box (round 7) | Menu button. The Menu closes. This also covers Safari, which does not focus a button on click. No Safari run took place | Yes |
| Role change and back while the fresh count requests wait (round 8) | No change of focus. No count shows until a fresh count arrives | Yes |
| Two role changes in one update, or a new session of the same user and role (round 9) | No change of focus. A fresh count request starts, and no old count shows | Yes |
| Back or Forward with the focus in the Menu, the search box included | Menu button | Yes |
| Escape on the Menu button or in the panel | Menu button | Yes |
| Escape outside the panel, for example on the inbox link | Stays there | Yes |
| Menu button click or Enter | Menu button | Yes |
| Resize wide to narrow with the focus in the user bar | The same control. The Menu opens | Yes |
| Resize wide to narrow with the focus on the page | The same control. The Menu stays closed | Yes |
| Resize narrow to wide | The same control | Yes |
| Resize with the focus on the inbox link | The new inbox link | Yes |
| Sign out succeeds | The signed-out page, as on main | Yes |
| Sign out fails | Sign out button. The Menu stays open | Yes |
| Resumed tab waits for `/me` | As on main. The user bar is hidden until `/me` answers | As on main |

The test plan names the test of each row.

### Landmarks (round 7, AC5)
- Main has no navigation landmark in the shell. The main links now sit in a `div` with no role and no name. A ref to it is the focus target after a widening.
- On the signed-in project list the landmarks are one `main`, one `search` and the region of the screen, as on main. A test checks it.

### Layout changes (round 6 generalising check)
- `App.tsx`: the inbox link is the one element that moves between two parents when the layout changes. That holds for the link with the count and for the plain link of a denied inbox. Both are plain links with no state and no request. The count reader stays in one place.
- `AppShell.tsx`: the Menu button mounts on the narrow layout only. It has no state of its own. The focus rule moves its focus to the first navigation link on a change to the wide layout.
- Every other part of the top bar stays mounted in one parent. That holds for the wordmark, the main navigation, the search form with its draft, the user text and Sign out.
- The board column selector of packet 047 mounts on the narrow layout only, as on main.
- The table box keeps its element. Only its role, name and Tab stop change with the overflow.

### Table box (round 6, AC13)
- In Chromium under the production CSP, the project table and the user table have no region and no Tab stop at 1280 px. At 320 px each box is a named region with `tabindex="0"`. Back at 1280 px both go again.
- `.ai/screenshots/064/table-report.json` holds the numbers. The reflow walk passed again on the round 6 build.

### E2E cleanup (round 3 incident, round 4 method)
- Round 3: `make e2e-clean` ran after the smoke test. Another job had an active e2e run (`46af70f15ebe`) on the host at that time. The check before the command counted its 6 containers but did not stop. `make e2e-clean` removed that run too, its Playwright container included. Its owner must run it again.
- The cause: `make e2e-clean` (`run_e2e.py --clean`) removes every e2e run on the machine, not only the run of the caller.
- Round 4 method: no `make e2e-clean` at all. `make e2e-dev` and the temporary driver remove their own run at the end. After each run the containers, networks, volumes and image tags that carry the run id were listed. Only a resource with that run id was a candidate for removal by exact name.
- Round 4 runs: `a9526fb581a6` (`make e2e-dev`), and `40a5fee94fda`, `b1956261438d` and `7c0d4b6d4e7c` (the temporary driver). For each id, no container, network, volume or image tag was left, so nothing needed removal. `b1956261438d` stopped at the image list step of the harness and cleaned up after itself.

### Reflow (round 4, AC13)
- The temporary driver ran the built app under the production CSP on a throwaway stack. It created a project with a 200-character unbroken name and description, and a task with a 200-character unbroken title and description.
- A second browser page, signed in as the service administrator, assigned the task to the contributor, so the inbox has an item.
- On the project list, the board, the task page, My tasks, search and the inbox, at 320 px and 375 px, `document.documentElement.scrollWidth` equals `innerWidth`.
- Negative control: the round 3 build overflows. The board measured 2452 px, the task page 2190 px and My tasks 1618 px.
- The reports are `.ai/screenshots/064/reflow-report.json` and `reflow-negative-control.json`.

### Focus clearance (round 3, AC17)
- The temporary driver of round 2 ran the built app under the production CSP on a throwaway stack. It opened the board of "Website relaunch" at a height of 600 px.
- Cases: 1280x600, 375x600 with the Menu closed, and 375x600 with the Menu open. Each case pressed Tab 45 times from the top. Then it pressed Shift+Tab 45 times from the last button, with the page scrolled to the bottom.
- After each key the driver checked that a focused control outside the top bar lies fully below a sticky bar and inside the viewport.
- Result: 0 problems in 270 steps.
- Negative control: with `scroll-padding-top` set to 0, the backward walk at 1280x600 found 3 controls under the bar, for example Refresh. So the check detects a covered focus.
- The CSP check of round 2 ran again on the round 3 build. The app caused no violation, and the browser blocked the positive control. No screen of the 13 scrolls sideways at 320 px or 375 px.

### CSP check (round 2, AC14)
- Static: in the built `web/dist`, the favicon is a separate file, `assets/favicon-DkGAU93I.svg`. Vite did not inline it.
  - `index.html` has no `<style>` element, no `style` attribute and no `data:` address.
  - The CSS has no `url()`, `@font-face`, `@import` or `data:` address.
  - The JS has no `createElement("style")`, no `insertRule`, no `data:image` and no `eval`.
- Browser: `make e2e-dev` uses `proxy-dev`, which sends no CSP. A temporary driver outside the repository reused `e2e/run_e2e.py` unchanged on a throwaway stack.
  - In the runner container, Playwright served the SPA document and `/assets/` from the built `web/dist`, with the exact header of `deploy/nginx/templates/security-headers.inc.template`.
  - `/api`, `/auth` and Dex went to the stack. The sign-in ran through Dex as in the smoke test.
  - The driver opened My tasks, the project list and form, and the board with hover, focus and filters. It opened a task and its edit form, search and the inbox.
  - It also opened the narrow board and the Menu with Escape and with Enter on Projects. It opened the narrow project list and task, and the three administration screens.
- Result: no `securitypolicyviolation` event and no CSP console error on any screen of the app.
- Positive control: an inline `<style>` element added at the end raised one `style-src-elem` violation, so the header was enforced. A first run showed one CSP console message without a place. The second run tagged each message with its phase, and the message came from the positive control.
- The same run measured the page width: at 320 px and 375 px, no screen of the 13 scrolls sideways (overflow 0 px). `.ai/screenshots/064/csp-report.json` holds the numbers.
- In Chromium, Enter on Projects in the open narrow menu left the focus on the Menu button.

### Generalising check (round 4)
Controls that CSS or the narrow layout hides or moves. "Hybrid" is a wide touch laptop or a tablet with a mouse. "Phone" is a narrow touch screen.

| Control | Mouse | Keyboard | Touch, hybrid | Touch, phone | Focus after use |
|---|---|---|---|---|---|
| Card controls (Move to, Top, Up, Down, Bottom) | Wide: shown on hover of the card, so visible when the pointer can press them | Shown on focus within the card | Always shown (coarse pointer) | Always shown (narrow) | As on main |
| Inbox link | Wide: in the main navigation. Narrow: in the top bar | Same, in the Tab order. A resize keeps its focus | Wide layout, always visible | Top bar, outside the Menu | Inbox heading, as on main |
| Menu items (navigation links, Administration) | Wide: always visible. Narrow: inside the Menu, which `hidden` removes while closed | Same. Reachable only with the Menu open | Wide layout, always visible | Only with the Menu open | Narrow: Menu button. Wide: as on main |
| Search form | Wide: in the top bar. Narrow: in the Menu | Same | Wide layout, always visible | Only with the Menu open | Search results heading, once, as on main |
| Sign out | Wide: in the top bar. Narrow: in the Menu | Same | Wide layout, always visible | Only with the Menu open | The signed-out page, as on main |

No control can take a pointer, a tap or a key while it is invisible. A hidden Menu panel has `hidden`, so it takes no input and no focus. Card controls with opacity 0 exist only on a device with no coarse pointer. A hover or a focus shows them.

Text that shows user data, at 320 px:
- Wraps: the board heading (project name), card titles, team chips, assignee names, the task title, the facts, the description and the activity.
- Wraps: My tasks, the search term and results, the inbox items, filter labels, and the user name in the top bar.
- Tables (project list and administration): the cells keep their width, and the table scrolls in its own box. The page does not scroll sideways.

### Round 2 commit order
- Before: `e5fd865` build, `de71c37` feat, `b669c5e` docs (spec), `fe68c8e` test, `6beb233` fix, `60049e5` docs (PR draft).
- After the scripted `git rebase -i origin/main`: `e40f9e0` docs (spec), `9a07e0f` build, `34d26a5` feat, `f65c0a2` test, `309b5d7` fix, `54b114d` docs (PR draft).
- `git diff 60049e5 54b114d` is empty, so the tree did not change. The round 2 commits follow on top.

## Open risks
- Move to stays a group of buttons, not a DropdownMenu. The E2E tests click the button "Blocked" in the group "Move ... to" and must stay unchanged. A menu needs an E2E change in a later packet.
- The Base UI Button is not used. It adds `tabindex="0"` to native buttons, and a board test forbids that. A later shadcn `add` of Button overwrites the owned file. Keep the native element.
- `class-variance-authority`, `tw-animate-css`, `shadcn` and the Geist font are left out (accepted by David in round 2). A later shadcn `add` of a component that imports `class-variance-authority` needs a decision. The npm override to `cn` needs npm 10 for `make sync`.
- The task page leaves a gap under the main panel when the facts panel is taller, because Activity is outside the grid. A DOM move fixes it, but changes the reading order.
- The CSP check is a manual driver outside the repository. It is not part of `make e2e-dev` or CI, because `proxy-dev` sends no CSP and `e2e/` belongs to packet 063.
- A table box that overflows is a focusable region, so it adds one Tab stop on the project list and the administration screens. A table that fits adds none. This is the one role and focus exception of the packet (PM-165 A).

## Follow-ups
- Codex finding 5 of round 7: after a round trip between the wide and the narrow layout, the Menu opens again. The focus stays visible on Refresh. David made it a follow-up on 2026-12-19. New focus edge cases in the narrow Menu or on resize are follow-ups, not blockers. The condition: the focus stays visible, and the e2e and focus tests pass.

- Codex finding 3 of round 7 and round 8: the behavioural checks in existing web test files stay where they are. AC8 allows added checks.
- `scripts/eslint-config.test.mjs` (packet 003) has a 5-second limit. It timed out in a Vitest run of round 8 at a host load of about 11, as in earlier rounds. A later packet can raise the limit.

- Codex licence point of round 9: the guard accepts a copyright line with no licence terms below it. David made it a follow-up. The guard stays as in round 8.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.
