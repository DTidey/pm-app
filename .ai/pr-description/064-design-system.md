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
- No text, route, role, accessible name, live-region text or behaviour changes. No E2E test changed. Round 2 adds assertions to two existing Vitest files and changes no other existing test.
- Round 2 (Codex review of `60049e5`):
  - no wordmark link while the session loads or a resumed tab waits for `/me` (DEC-29.5)
  - the focus goes to the Menu button after a navigation from the open narrow menu
  - disabled buttons dim by colour, so the focus outline keeps full strength
  - lists keep their markers or get `role="list"`
  - wide tables scroll in their own named box, so no screen scrolls sideways at 320 px or 375 px
  - the lock file keeps the resolutions of main for unrelated packages
  - the built app runs under the production CSP with no violation
  - the spec commit now comes first on the branch.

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
- [x] AC1: `web/package.json` holds exactly the approved packages of the dependency table, pinned exactly, and `package-lock.json` agrees. No Radix package, `clsx`, `tailwind-merge`, `class-variance-authority`, `shadcn`, `tw-animate-css` or font package is in either file. `package.json` has no `overrides`.
- [x] AC2: Tailwind CSS v4 builds the styles. `main.tsx` imports `./styles/index.css`, the only stylesheet import. `web/src/styles.css` does not exist. The source has no inline style and no `<style>` element.
- [x] AC3: `web/src/styles/theme.css` defines the tokens of the token table with `@theme`. Each pair of the contrast table meets its ratio, computed from the file.
- [x] AC4: `web/src/components/ui/` holds Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible from the shadcn/ui CLI, style `base-nova`. They use the tokens. They import no Radix package and use no `asChild`. `web/components.json` names the style `base-nova`.
- [x] AC5: The signed-in top bar shows the mark, the wordmark link to the project list, the navigation, search, inbox, the signed-in text and Sign out. The `<h1>` text stays "pm-app". `brand.ts` is the one place of the name. `index.html` links the favicon. While the session loads and while a resumed tab waits for `/me`, the top bar has no link to the project list.
- [x] AC6: On a narrow viewport, a Menu button with `aria-expanded` controls the navigation. Escape on the Menu button or in the open menu closes the menu and returns focus to the button. A navigation closes the menu. When the focus was in the menu, it moves to the Menu button. A wide viewport has no Menu button.
- [x] AC7: On a wide viewport with hover, the card controls show on `:hover` and `:focus-within` only. On a narrow viewport and with `(hover: none)`, they always show. The controls stay in the DOM and in the Tab order on every viewport.
- [x] AC8: Every existing Vitest test passes. Round 2 adds assertions to the resume test of `App.test.tsx` and a test to `ProjectList.test.tsx`. It changes no other existing test.
- [x] AC9: The focus indicator is a 3 px outline in the ring colour. It keeps 3:1 or more, also on a disabled or `aria-disabled` button. Transitions change only opacity and colour. `prefers-reduced-motion: reduce` turns them off.
- [x] AC10: `make e2e-dev` passes with the unchanged E2E tests.
- [x] AC11: ARCHITECTURE.md records that packet 064 brought Tailwind CSS v4 and shadcn/ui. It names Base UI, not Radix, for the component primitives, with the reason. The old text stays in "Superseded by packet 064" notes. The file keeps CRLF line endings.
- [x] AC12: Each `ul` and `ol` keeps its list role: it has visible markers or `role="list"`.
- [x] AC13: No screen scrolls sideways at the page level at 320 px or 375 px. A wide table scrolls inside a named, focusable box.
- [x] AC14: The built app shows no CSP violation under the production policy of `security-headers.inc.template`. The built `index.html` has no inline style, and the favicon is a separate file.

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

### Lock file against `origin/main`
- Changed: none. Round 2 restored `@babel/code-frame` and `@babel/helper-validator-identifier` to 7.29.17. It also removed the entry of the optional vitest peer `@opentelemetry/api`, as on main.
- Removed: none.
- Added, from `@base-ui/react`: `@base-ui/react` 1.10.0, `@base-ui/utils` 0.6.0, `@floating-ui/react-dom` 2.1.10, `@floating-ui/dom` 1.8.1, `@floating-ui/core` 1.8.1, `@floating-ui/utils` 0.2.13, `reselect` 5.3.0, `use-sync-external-store` 1.7.0.
- Added, from `cn` and `lucide-react`: `cn` 0.5.2, `lucide-react` 1.94.0.
- Added, from `tailwindcss` and `@tailwindcss/vite`: `tailwindcss` 4.3.5 and `@tailwindcss/vite` 4.3.5. These come with them:
  - `@tailwindcss/node` 4.3.5, with `enhanced-resolve` 5.27.3, `graceful-fs` 4.2.12, `tapable` 2.3.6, `jiti` 2.7.0, `@jridgewell/remapping` 2.3.5 and `@jridgewell/gen-mapping` 0.3.13
  - `@tailwindcss/oxide` 4.3.5 and its 12 optional platform packages, 4.3.5 each
  - under `@tailwindcss/oxide-wasm32-wasi`: `@emnapi/core` 1.11.3, `@emnapi/runtime` 1.11.3, `@emnapi/wasi-threads` 1.2.3, `@napi-rs/wasm-runtime` 1.2.2, `@tybys/wasm-util` 0.10.3 and `tslib` 2.8.1.
- Every added package comes from an approved package. A script read the `dependencies` and `optionalDependencies` of each lock entry to check this.

## Contrast ratios (computed from `theme.css`)
- Text: foreground on background 15.44:1, on card 16.55:1. Muted text 5.30:1, 5.68:1 and 4.85:1 on muted. Links (primary) 6.26:1 on card and 5.84:1 on background. White on primary 6.36:1.
- Status chips: To Do 5.39:1, In Progress 4.55:1, Blocked 5.41:1, Done 4.53:1. Alerts 6.14:1.
- Controls: the control border 4.00:1 on card and 3.73:1 on background. The focus outline 5.35:1 on muted and 6.26:1 on card.
- Round 2, an `aria-disabled` button (for example Up on the first card): the focus outline keeps 6.26:1 on card and 5.35:1 on muted. Its text has 5.68:1 on card and 4.85:1 on muted. The old opacity 0.55 gave the outline 2.47:1 on card.

## Bundle size (vite build, gzip in brackets)

| Build | CSS | JS |
|---|---|---|
| Before, `8eb6ac7` | 2.32 kB (0.88 kB) | 342.22 kB (102.48 kB) |
| After, this packet | 26.75 kB (6.40 kB) | 402.56 kB (125.82 kB) |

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
- `csp-report.json`: the CSP check, the page widths and the positive control.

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
- Round 2 `make lint`: passed. Ruff, mypy (no issue in 363 source files), import-linter (4 of 4 contracts kept), tsc and ESLint.
- Round 2 `make test`: passed. pytest 3918 passed in 18.4 minutes. Vitest 970 passed in 42 files. The build and the no-eval check passed.
  - A first round 2 run failed one pytest test: the CSP-01 source check found `outerHTML` in the new list check of `testSetup.ts`. Commit `test(web): report unmarked lists without outerHTML` fixed it.
- Round 2 `make security`: passed. Bandit found no issue. pip-audit and `npm audit` in `web/` and in `e2e/` found no vulnerability.
- Round 2 `make precommit`: passed.
- Round 2 `make e2e-dev`: 46 passed in 3.5 minutes, with the unchanged E2E tests. The harness cleanup left nothing. `make e2e-clean` ran after it, with no other e2e stack on the host, and found nothing left.
- `.github/scripts/validate_pr.py` passes on this draft as the PR body.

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

### Generalising check (round 2)

| Element | Reachable and hidden as on main | Focus outline | 320 px |
|---|---|---|---|
| Wordmark link | New. No link while the session loads or a resumed tab waits for `/me`, like the hidden Projects link of main. After that a link in the Tab order | 6.26:1 on card | No page scroll |
| Menu button | New, narrow only. Hidden with the user bar during a resume. Escape and a menu navigation return the focus to it | 6.26:1 on card | No page scroll |
| Main navigation, search, Sign out | As on main on a wide screen. On a narrow screen in the Menu panel, which `hidden` removes from the Tab order while closed | 6.26:1 on card | No page scroll |
| Card controls (Move to, reorder) | As on main: in the DOM and the Tab order on every viewport. Opacity 0 on a wide screen with hover until hover or focus | 6.26:1 on card, also when `aria-disabled` | No page scroll |
| Disabled and `aria-disabled` buttons | As on main. `aria-disabled` keeps the focus, `disabled` does not | 6.26:1 on card, 5.35:1 on muted. Text 5.68:1 and 4.85:1 | No page scroll |
| Tables (project list, users, teams, members) | As on main, in a new scroll box. The box is a focusable region, one new Tab stop | 5.84:1 on the page background | Box scrolls, page does not |
| Lists | As on main. Markers where main had them, `role="list"` where main had none, and on the activity list | No focus | No page scroll |
| Form fields and selects | As on main | 5.84:1 on background, 6.26:1 on card | No page scroll |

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
- Each table box is a new focusable region, so it adds one Tab stop on the project list and the administration screens.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.
