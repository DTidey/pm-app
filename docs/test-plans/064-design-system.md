# Test Plan: design-system

Path: `docs/test-plans/064-design-system.md`

## What changed
- `web/package.json` and `web/package-lock.json`: `tailwindcss` and `@tailwindcss/vite` 4.3.5, `@base-ui/react` 1.10.0, `cn` 0.5.2 and `lucide-react` 1.94.0. No Radix package, `clsx`, `tailwind-merge` or `class-variance-authority`.
- `web/vite.config.ts` and `web/tsconfig.json`: the Tailwind plugin and the `@/` alias.
- `web/src/styles/index.css` and `web/src/styles/theme.css`: the stylesheet and the Studio tokens. `web/src/styles.css` is gone.
- `web/components.json`, `web/src/lib/utils.ts` and `web/src/components/ui/`: shadcn/ui on Base UI, style `base-nova`.
- `web/src/AppShell.tsx`, `BrandMark.tsx`, `brand.ts`, `StatusBadge.tsx`, `web/src/assets/favicon.svg` and `web/index.html`: the top bar, the logo, the status chip and the favicon.
- The screens: native buttons, inputs, selects and text areas became the shadcn/ui components. The task page has panels. The card controls are in a `card-tools` element.
- `docs/ARCHITECTURE.md`: sections 3.3 and 9.3 (AC11).

## Acceptance tests (06)
- AT-31 (C / P), responsive and accessible journeys: the keyboard and pointer paths of every journey stay. The Vitest suite and the E2E tests run unchanged. The contrast test and the focus test give evidence for the colour and focus criteria. The final evaluation stays in Increment 7 (DEC-47.7).
- AT-136 (C / P), usability checklist: the C item "Empty, no-match, loading-failure and denied states are distinct (KX-09)" keeps its tests unchanged.
- AT-108 (C): the signed-out shell shows no signed-in text. The E2E leak checks run unchanged.

| AT or check | Part | Level | Test |
|---|---|---|---|
| AT-31 | Keyboard and pointer paths stay | Web, E2E | the full Vitest suite, `make e2e-dev` |
| AT-31 | WCAG 2.2 AA contrast of the main pairs | Python | `tests/test_design_tokens.py::test_contrast_pairs_meet_wcag_aa` |
| AT-31 | Visible focus indicator | Python | `tests/test_design_tokens.py::test_focus_outline_and_reduced_motion` |
| AT-31 | The narrow navigation by keyboard | Web | `web/src/AppShell.test.tsx` |
| AT-136 | Distinct empty, no-match, failure and denied states | Web | the unchanged Vitest tests |
| AT-108 | No signed-in text when signed out | Web, E2E | `AppShell.test.tsx` (signed-out bar), the E2E leak checks |

## Acceptance criteria coverage
- AC1: `tests/test_web_config.py::test_web_dependencies_are_exact_and_agreed`, `test_package_lock_matches_package_json` and `test_adversarial_dependency_drift_detected`. The adversarial cases add `radix-ui`, `clsx`, `tailwind-merge`, a `cn` minor jump and a Tailwind major jump. `tests/test_design_tokens.py::test_removed_packages_are_absent` checks package.json and the lock for seven package names, for any `@radix-ui/` package and for `overrides`.
- AC2: `tests/test_web_config.py::test_web_source_renders_text_only` (the one stylesheet import is now `./styles/index.css`) and `test_adversarial_web_source_problem_detected`. `tests/test_design_tokens.py::test_tailwind_builds_the_styles` and `test_stylesheets_load_nothing_remote`.
- AC3: `tests/test_design_tokens.py::test_tokens_match_the_studio_values` and `test_contrast_pairs_meet_wcag_aa` (19 pairs, computed from `theme.css`). `test_adversarial_low_contrast_detected` shows that the formula rejects the mock-up border `#cfc6b5` as a control boundary.
- AC4: `tests/test_design_tokens.py::test_ui_components_present_and_themed` (8 components: no Radix, no `asChild`, only token colours) and `test_components_json_names_base_ui`.
- AC5: round 2 extends the resume tests of `web/src/App.test.tsx`. The top bar has no visible link to the project list while the first `/me` read runs. It has none while a resumed tab waits for `/me` either. The wordmark link comes back after `/me` answers. `web/src/AppShell.test.tsx`: the heading text, the wordmark link, the decorative mark, and the signed-out bar. `tests/test_design_tokens.py::test_index_links_the_favicon` and `test_brand_name_in_one_place`.
- AC6: `web/src/AppShell.test.tsx` checks the Menu button with `aria-expanded` and `aria-controls`, and Escape with the focus return.
  - A navigation closes the menu, and a wide viewport has no Menu button.
  - Round 2: Enter on a real link in the open narrow menu moves the focus to the Menu button. On a wide screen the focus stays on the link.
- AC7: `tests/test_design_tokens.py::test_card_controls_show_on_hover_or_focus` and `test_breakpoints_follow_the_narrow_query`. The unchanged `BoardNarrow.test.tsx` test "the narrow view keeps Create, filters, the task link, Move to and reorder by keyboard" checks the card controls. They have no `disabled` and no `tabindex`, and they take the focus. The screenshots `board-1280-hover.png` and `board-1280-focus.png` show the hover and focus rule in Chromium.
- AC7, round 4: the same test checks the media query `(hover: hover) and (not (any-pointer: coarse)) and (width > 60rem)`. Only one rule hides the controls.
- AC8: the full Vitest suite. Two existing test files changed, and each change only adds checks:
  - `web/src/App.test.tsx` (round 2): the resume helper and the first resume test check the wordmark link. They also check the visible links to the project list. The change adds 25 lines and removes none.
  - `web/src/ProjectList.test.tsx` (round 2): one new test for the scroll region of the table. The change adds 12 lines and removes none.
  - `web/src/testSetup.ts` (round 2), the shared setup: the list check. The change adds 27 lines and removes none.
  - `git diff origin/main -- web/src` shows only added lines in these files. No existing assertion is removed or relaxed. No other existing test file changed.
- AC9: `tests/test_design_tokens.py::test_focus_outline_and_reduced_motion`. Round 2: `test_disabled_buttons_keep_a_full_strength_focus_outline` forbids opacity on Button and checks the dimmed colours. `test_adversarial_faded_outline_detected` shows that the old fade gave the outline 2.47:1 on card.
- AC10: `make e2e-dev` with the unchanged E2E tests.
- AC11: `tests/test_design_tokens.py::test_architecture_records_packet_064`. It also checks CRLF.
- AC12: `web/src/testSetup.ts` watches every `ul` and `ol` that a Vitest test renders, in all 42 test files. Each one needs `role="list"`, or no class, so the base rule gives it markers. A negative check without `role="list"` on the cards failed 22 board tests. `tests/test_design_tokens.py::test_lists_keep_markers_or_role` checks the rule and the source.
- AC13: `web/src/ProjectList.test.tsx` (round 6) checks that a table that fits has no region and no Tab stop. A table that overflows, with stubbed `scrollWidth` and `clientWidth`, has the named region and the Tab stop. `tests/test_design_tokens.py::test_tables_scroll_in_their_own_box` checks every table. The CSP driver measures the page width at 320 px and 375 px on each screen.
- AC13, round 4: `tests/test_design_tokens.py::test_long_user_text_wraps` checks the wrap rule and the `min-width: 0` rule. "Reflow" below gives the browser check.
- AC14: a static check of the built `web/dist`, and the CSP driver. "CSP check" below gives the method.

## Adversarial cases
- A Radix, `clsx` or `tailwind-merge` pin in package.json fails the dependency test (`test_adversarial_dependency_drift_detected`).
- A `clsx` copy in the lock under any path fails `test_removed_packages_are_absent`. An npm `overrides` entry fails it too, because npm 9.2 rejects it.
- The closed narrow menu keeps its search draft (`AppShell.test.tsx::closing the narrow menu keeps the draft search term`).
- Escape with the focus still on the Menu button closes the open menu (`AppShell.test.tsx::Escape on the Menu button closes the open menu`). The first screenshot run found this defect.
- A resize from narrow to wide removes the Menu button and shows the navigation (`AppShell.test.tsx::a resize to wide shows the navigation without the Menu button`).
- A resumed tab shows no Menu button and no navigation (`AppShell.test.tsx::a hidden user bar shows no Menu button and no navigation`).
- A breakpoint other than 60rem in the stylesheet fails `test_breakpoints_follow_the_narrow_query`.
- A `display: none`, `visibility` or `pointer-events` rule on the card controls fails `test_card_controls_show_on_hover_or_focus`.
- A keyframe, an `animate-` class or a transition of another property fails `test_focus_outline_and_reduced_motion`.

- AC15: `tests/test_design_tokens.py::test_build_emits_the_licence_notices` checks the Vite option and the Dockerfile copy. After `npm run build`, `web/dist/third-party-licenses.md` lists `@base-ui/react`, `@base-ui/utils`, `@floating-ui/utils`, `cn`, `lucide-react` with the Feather notice, `react`, `react-dom` and `scheduler`, each with its licence text.
- AC16: `web/src/AppNarrow.test.tsx` renders the App on a narrow viewport. With the Menu closed, the inbox link with its count is visible and outside the Menu. It takes the focus and has no negative `tabindex`. One inbox link exists. A wide viewport keeps it in the main navigation, and a resize keeps one link.
- AC16, round 4: the test "a resize across the breakpoint keeps the focus on the inbox link" crosses the breakpoint both ways. The focus stays on the inbox link. "a resize does not move a focus that is not on the inbox link" is the adversarial case.
- AC6, round 3: `AppShell.test.tsx` "a navigation from a page link with the narrow menu open does not focus the Menu button". The page link unmounts with its screen.
- AC6, round 4 (packet 037): `web/src/AppNarrow.test.tsx` "a search from the open narrow Menu focuses the results heading, not the Menu button". It submits a search from the open Menu through `App`. The focus ends on the Search results heading, and the Menu button gets no focus event.
- AC17: `tests/test_design_tokens.py::test_sticky_top_bar_never_covers_the_focus` checks the CSS and the top bar. "Focus clearance" below gives the browser check.
- AC18: `tests/test_design_tokens.py::test_dragged_card_keeps_full_opacity`, and the pair primary on muted (5.35:1) in `test_contrast_pairs_meet_wcag_aa`.

## Focus clearance (AC17, round 3)
- Method: the temporary driver outside the repository ran the built app under the production CSP on a throwaway e2e stack. It opened the board of "Website relaunch" and set the viewport to 600 px high.
- It ran three cases: 1280x600, 375x600 with the Menu closed, and 375x600 with the Menu open.
- In each case it pressed Tab 45 times from the top of the page. Then it scrolled to the bottom and pressed Shift+Tab 45 times from the last button.
- After each key it checked the focused element. A control outside the top bar must lie fully below the bottom of a sticky top bar and inside the viewport.
- Result: 0 problems in 270 steps. A focused control was never under the top bar.
- Negative control: the same backward walk at 1280x600, with `scroll-padding-top` set to 0 through the CSSOM. It found 3 focused controls under the top bar, for example Refresh at 17 px under a bar that ends at 52 px. So the check detects a covered focus.
- `.ai/screenshots/064/focus-report.json` holds the steps. `focus-1280-menu-none.png`, `focus-375-menu-closed.png` and `focus-375-menu-open.png` show the end of each walk.

## Focus in the narrow Menu (AC6, round 5)
The invariant: no change of route, layout or Menu state hides the element that has the focus. If the Menu closes while it holds the focus, the focus goes to the Menu button. A screen that moves the focus itself on arrival, as on main, keeps that focus.

| Change | Where the focus ends | Visible | Test |
|---|---|---|---|
| Enter on a link in the open Menu | Menu button | Yes | `AppShell.test.tsx` "a keyboard navigation from the open narrow menu moves the focus to the Menu button" |
| Enter on a page link with the Menu open | Where the new screen puts it, as on main. Not the Menu button | Yes | `AppShell.test.tsx` "a navigation from a page link with the narrow menu open does not focus the Menu button" |
| Non-empty search from the open Menu | Search results heading, once | Yes | `AppNarrow.test.tsx` "a search from the open narrow Menu focuses the results heading, not the Menu button" |
| Second search on the search screen | Search results heading, the Menu closes | Yes | `AppNarrow.test.tsx` "a second search from the open Menu on the search screen closes it and focuses the heading" |
| Blank search from the open Menu, on another route | Menu button | Yes | `AppNarrow.test.tsx` "an empty search from the open Menu focuses the Menu button" |
| Blank search from the open Menu, on the search screen (round 6) | Menu button. The Menu closes, the route stays | Yes | `AppNarrow.test.tsx` "a blank search from the open Menu on the search screen focuses the Menu button" |
| Back to the search screen with a remembered term (round 6) | Search results heading, as on main. The Menu closes | Yes | `AppNarrow.test.tsx` "Back to the search screen with a remembered term focuses the results heading" |
| Click on Menu with the focus in the Menu search box (round 7) | Menu button. The Menu closes | Yes | `AppNarrow.test.tsx` "a click on Menu with the focus in the Menu search box focuses the Menu button" |
| Resize narrow to wide, focus on the Menu button, Menu open or closed (round 6) | First link of the main navigation | Yes | `AppNarrow.test.tsx` "a resize to wide with the focus on the Menu button (Menu open)" and "(Menu closed)" |
| Resize with the inbox count shown (round 6) | No change of focus. No count request, the count stays | Yes | `AppNarrow.test.tsx` "a resize across the breakpoint sends no count request and keeps the count" |
| Resize while a resumed tab waits for `/me` (round 6) | No count request. The count shows after `/me` answers | As on main | `AppNarrow.test.tsx` "a resize while a resumed tab waits for /me sends no count request" |
| Back or Forward with the focus in the Menu search box | Menu button | Yes | `AppNarrow.test.tsx` "Back with the focus in the Menu search box closes the Menu and focuses the Menu button" |
| Escape on the Menu button | Menu button | Yes | `AppShell.test.tsx` "Escape on the Menu button closes the open menu" |
| Escape in the panel | Menu button | Yes | `AppShell.test.tsx` "Escape in the open menu closes it and focuses the Menu button" |
| Escape outside the panel, for example on the inbox link | Stays there. The Menu stays open | Yes | `AppNarrow.test.tsx` "Escape on the narrow inbox link keeps the focus there" |
| Menu button click or Enter | Menu button | Yes | `AppNarrow.test.tsx` "the Menu button keeps the focus when it opens and closes the Menu" |
| Resize wide to narrow, focus in the user bar | The same control. The Menu opens | Yes | `AppNarrow.test.tsx` "a resize to narrow with the focus on ... opens the Menu and keeps the focus" (Projects link and search box) |
| Resize wide to narrow, focus on the page | The same control. The Menu stays closed | Yes | `AppNarrow.test.tsx` "a resize to narrow with the focus on the page keeps the Menu closed" |
| Resize narrow to wide | The same control | Yes | the resize tests above, back to wide |
| Resize with the focus on the inbox link | The new inbox link | Yes | `AppNarrow.test.tsx` "a resize across the breakpoint keeps the focus on the inbox link" |
| Sign out succeeds | The signed-out page of the API, as on main | Yes | `App.test.tsx` sign-out tests (unchanged) |
| Sign out fails | Sign out button. The Menu stays open | Yes | `AppNarrow.test.tsx` "a failed sign-out from the open Menu keeps the Menu open and the focus on Sign out" |
| Resumed tab waits for `/me` | As on main: the user bar and the Menu button are hidden until `/me` answers. Then they come back | As on main | `App.test.tsx` resume tests, `AppShell.test.tsx` "a hidden user bar shows no Menu button and no navigation" |

## Reflow (AC13, round 4)
- Method: the temporary driver outside the repository ran the built app under the production CSP on a throwaway e2e stack.
- As the contributor it created a project with a 200-character name and a 200-character description, both without spaces. It created a task with a 200-character title and description in that project.
- As the service administrator, in a second browser page, it assigned the task to the contributor, so the inbox has an item.
- It opened the project list, the board, the task page, My tasks, search and the inbox at 320 px and 375 px.
- On each screen it compared `document.documentElement.scrollWidth` with `innerWidth`.
- Result: on all 12 measurements `scrollWidth` equals `innerWidth`, so no screen scrolls sideways. No CSP message came up.
- Negative control: the same walk with the round 3 build failed. The board measured 2452 px, the task page 2190 px and My tasks 1618 px.
- `.ai/screenshots/064/reflow-report.json` and `reflow-negative-control.json` hold the numbers. `reflow-<screen>-<width>.png` shows each screen.

## Round 7 checks
- Safari: Safari does not focus a native button on click. jsdom does not either, so the round 7 click test models that case. No Safari run took place, because Safari is not available on this machine.
- Landmarks (AC5): `AppNarrow.test.tsx` "the signed-in shell has the landmarks of main and no navigation landmark". On the project list the shell has one `main`, one `search` and the region of the screen. It has no `navigation`, `banner`, `complementary` or `contentinfo` landmark, as on main. The main links sit in a `div` with no role and no name.
- Unread count (AC16): "after an account switch the old unread count never renders for the next user" switches the account through a resumed tab. The count request of the new user does not answer, and the link shows the plain label "Inbox". Without the session key the test showed "Inbox (3 unread)". "a sign-out drops the unread count" checks the sign-out.
- Licence notices (AC15): `tests/test_design_tokens.py::test_build_adds_and_requires_every_bundled_notice` checks the plugin. A build without the Tailwind notice failed with "licence notices missing". The Docker `web-build` stage builds the report with all eleven packages.

## Round 8 checks
- Unread count (AC16): `AppNarrow.test.tsx` "a role change and back shows no stale count while the fresh count requests wait". It changes the role from Contributor to service administrator and back through two resumed tabs. Both fresh count requests stay pending. No count shows, and the link shows the plain label "Inbox". Before the fix the old count "Inbox (3 unread)" showed again after the role came back.
- Licence guard (AC15): `web/src/licenceNotices.test.ts` builds a complete report from the real licence files of the eleven bundled packages. The guard accepts it.
- The same test removes the text under the `react` heading, replaces the Tailwind text with its use line only, and removes the `cn` heading. The guard names the package each time.
- `npm run build` runs the same guard on the real report, and the build passes.

## Round 9 checks (AC16)
- The count generation adds 1 for every change of the user, the role or the session token that `/me` confirms. The count reader is keyed by it, and the stored count keeps its generation.
- `AppNarrow.test.tsx` "two role changes in one update that end on the first role start a fresh count" uses two focus reads. They answer in one React update, first as service administrator, then as Contributor again. A fresh count request starts, and the old count does not show.
- "a new session of the same user and role starts a fresh count" uses one focus read. It answers with the same user and role and a new CSRF token. A fresh count request starts, and the old count does not show.
- "a count answer of an earlier generation is ignored": the first count request stays open across a role change. Its late answer of 7 does not show. The answer of the new generation shows "Inbox (2 unread)".
- Before the fix the first two tests failed. No second count request started, and the old count showed.
- The round 8 test of a role change and back through two resumed tabs still passes.

## Table box (AC13, round 6)
- Rule (PM-165 A): the box of a table is a named region with a Tab stop only while the table is wider than the box.
- Method: the temporary driver ran the built app under the production CSP on a fresh throwaway stack. It opened the project list as the contributor and the user list as the service administrator.
- It read the role, the name and the `tabindex` of the box at 1280 px, then at 320 px, then at 1280 px again.
- Result for both tables: at 1280 px the box has no role, no name and no `tabindex`. At 320 px it is the region "Projects table" or "Users table" with `tabindex="0"`. Back at 1280 px the region and the Tab stop go again.
- The first run of the check also ran the reflow walk on the same stack. The 200-character project name of that walk made the project table overflow at 1280 px too, so the box was a region there. That is the rule, so the check ran again on a fresh stack.
- The reflow walk of round 4 passed again on the round 6 build: 12 measurements, no sideways scroll, no CSP message.
- `.ai/screenshots/064/table-report.json` holds the numbers.

## CSP check (AC14)
- Static: in the built `web/dist`, the favicon is a separate SVG file. `index.html` has no `<style>` element, no `style` attribute and no `data:` address. The CSS has no `url()`, no `@font-face`, no `@import` and no `data:` address. The JS has no `createElement("style")`, no `insertRule`, no `data:image` and no `eval`.
- Browser: `make e2e-dev` uses `proxy-dev`, which sends no CSP. A temporary driver outside the repository reuses `e2e/run_e2e.py` unchanged. In the runner container, Playwright serves the SPA document and `/assets/` from the built `web/dist` with the exact header of `deploy/nginx/templates/security-headers.inc.template`. `/api`, `/auth` and Dex go to the throwaway stack.
- The driver opens My tasks, the project list and form, and the board with hover, focus and filters. It also opens a task and its edit form, search and the inbox. It also opens the narrow board and Menu, the narrow project list and task, and the administration screens.
- The driver records every `securitypolicyviolation` event and every CSP console error. A positive control adds an inline `<style>` element at the end and expects one violation, so the header is live.

## Commands
- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make precommit`
- `UV_NO_SYNC=1 make e2e-dev`. Do not run `make e2e-clean`, because it removes every e2e run on the machine, also the runs of other jobs. After the run, remove only the resources that carry the run id of this run, if any are left.

## Manual checks
- The screenshots under `.ai/screenshots/064/` come from a throwaway e2e stack. Round 2 took them from the built app under the production CSP. They show these screens:
  - the board at 1280 px and 375 px, with the card controls by hover and by focus
  - the focus outline on an `aria-disabled` control
  - the task page, the project list at 375 px and 320 px, and the narrow navigation menu
  - the administration tables at 1280 px and 375 px.
- With `prefers-reduced-motion: reduce`, the card controls appear with no fade.
