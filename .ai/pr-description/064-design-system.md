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
- No text, route, role, accessible name, live-region text or behaviour changes. No existing Vitest or E2E test changed.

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
- [x] AC5: The signed-in top bar shows the mark, the wordmark link to the project list, the navigation, search, inbox, the signed-in text and Sign out. The `<h1>` text stays "pm-app". `brand.ts` is the one place of the name. `index.html` links the favicon.
- [x] AC6: On a narrow viewport, a Menu button with `aria-expanded` controls the navigation. Escape on the Menu button or in the open menu closes the menu and returns focus to the button. A navigation closes the menu. A wide viewport has no Menu button.
- [x] AC7: On a wide viewport with hover, the card controls show on `:hover` and `:focus-within` only. On a narrow viewport and with `(hover: none)`, they always show. The controls stay in the DOM and in the Tab order on every viewport.
- [x] AC8: Every existing Vitest test passes unchanged.
- [x] AC9: The focus indicator is a 3 px outline in the ring colour. Transitions change only opacity and colour. `prefers-reduced-motion: reduce` turns them off.
- [x] AC10: `make e2e-dev` passes with the unchanged E2E tests.
- [x] AC11: ARCHITECTURE.md records that packet 064 brought Tailwind CSS v4 and shadcn/ui. It names Base UI, not Radix, for the component primitives, with the reason. The old text stays in "Superseded by packet 064" notes. The file keeps CRLF line endings.

## Dependencies

| Package | Version | License | Kind |
|---|---|---|---|
| `tailwindcss` | 4.3.5 | MIT | development |
| `@tailwindcss/vite` | 4.3.5 | MIT | development |
| `@base-ui/react` | 1.10.0 | MIT | runtime |
| `cn` | 0.5.2 | MIT | runtime |
| `lucide-react` | 1.94.0 | ISC | runtime |

- Transitive runtime packages of `@base-ui/react`, all MIT: `@base-ui/utils` 0.6.0, `@floating-ui/core` 1.8.1, `@floating-ui/dom` 1.8.1, `@floating-ui/react-dom` 2.1.10, `@floating-ui/utils` 0.2.13, `reselect` 5.3.0, `use-sync-external-store` 1.7.0 and `@babel/runtime` 7.29.17.
- Not kept: `shadcn`, `tw-animate-css` and `@fontsource-variable/geist`, which `shadcn init` added. `class-variance-authority` is not kept either, because it depends on `clsx`. An npm override to `cn` works with npm 10, but the local npm 9.2 rejects it. The spec gives the details.

## Contrast ratios (computed from `theme.css`)
- Text: foreground on background 15.44:1, on card 16.55:1. Muted text 5.30:1, 5.68:1 and 4.85:1 on muted. Links (primary) 6.26:1 on card and 5.84:1 on background. White on primary 6.36:1.
- Status chips: To Do 5.39:1, In Progress 4.55:1, Blocked 5.41:1, Done 4.53:1. Alerts 6.14:1.
- Controls: the control border 4.00:1 on card and 3.73:1 on background. The focus outline 5.35:1 on muted and 6.26:1 on card.

## Bundle size (vite build, gzip in brackets)

| Build | CSS | JS |
|---|---|---|
| Before, `8eb6ac7` | 2.32 kB (0.88 kB) | 342.22 kB (102.48 kB) |
| After, this packet | 25.85 kB (6.28 kB) | 401.40 kB (125.59 kB) |

The favicon adds one file of 0.44 kB (0.22 kB).

The CSS grows by Tailwind's base rules and the utilities. The JS grows by Base UI (Input, Collapsible, `useRender`), `cn` and the Lucide icons.

## Screenshots
Taken from a throwaway e2e stack (`e2e/run_e2e.py`), not the demo stack. They are in `.ai/screenshots/064/`:
- `board-1280.png`, `board-1280-hover.png` (card controls by hover), `board-1280-focus.png` (card controls by keyboard focus), `board-1280-filters.png`
- `board-375.png` (controls always shown), `nav-375-open.png`, `nav-375-closed.png` (after Escape, focus on Menu)
- `task-1280.png`, `task-edit-1280.png`, `task-375.png`
- `project-list-1280.png`, `project-list-375.png`, `project-form-1280.png`
- `my-tasks-1280.png`, `search-1280.png`, `inbox-1280.png`, `admin-users-1280.png`, `admin-teams-1280.png`, `signed-out-1280.png`.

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

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- `UV_NO_SYNC=1 make lint`: passed. Ruff, mypy, import-linter (4 of 4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pytest 3914 passed in 23.7 minutes. In the same run, Vitest had 965 passed and 1 failed: `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" hit its 5-second limit at a host load of about 6.4.
  - The known flake under load: in isolation at that load it failed 2 of 3 runs.
  - At a load of about 4, the test took 2.10 s here and 2.08 s on `8eb6ac7`. `eslint src scripts` takes 3.1 s on both.
  - The web steps of `make test` then ran again: Vitest 966 passed in 42 files, the build passed, and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. Bandit found no issue. pip-audit, `npm audit` in `web/` and in `e2e/` found no vulnerability. A full `npm audit` in `web/` (with development packages) also found none.
- `UV_NO_SYNC=1 make precommit`: passed.
- `UV_NO_SYNC=1 make e2e-dev`: 46 passed in 4.4 minutes, with the unchanged E2E tests. The harness cleanup left nothing. `make e2e-clean` ran after it, with no other e2e stack on the host, and found nothing left.
- `.github/scripts/validate_pr.py` passes on this draft as the PR body.
- The first screenshot run found a defect: Escape did nothing while the focus was still on the Menu button. Commit `fix(web): close the narrow menu on Escape from its button` fixes it, with a test.

## Open risks
- Move to stays a group of buttons, not a DropdownMenu. The E2E tests click the button "Blocked" in the group "Move ... to" and must stay unchanged. A menu needs an E2E change in a later packet.
- The Base UI Button is not used. It adds `tabindex="0"` to native buttons, and a board test forbids that. A later shadcn `add` of Button overwrites the owned file. Keep the native element.
- `class-variance-authority` is out. A later shadcn `add` of a component that imports it needs a decision, or an npm 10 floor for the override.
- The task page leaves a gap under the main panel when the facts panel is taller, because Activity is outside the grid. A DOM move fixes it, but changes the reading order.

## Questions for David
- Is it acceptable to leave out `class-variance-authority`, which you approved, so that `clsx` leaves the lock file with the local npm 9.2? The alternative is an npm override and an npm 10 floor for `make sync`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.
