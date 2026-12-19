# Design system: Tailwind CSS v4, shadcn/ui on Base UI and the Studio look

**Spec file:** `docs/specs/064-design-system.md`  
**Spec slug:** design-system  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-18

## Problem statement
- ARCHITECTURE.md section 3.3 names Tailwind CSS v4 (C, DEC-15) for styling and shadcn/ui for components. Section 9.3 names design tokens through the Tailwind v4 `@theme` rule.
- The web still uses one plain stylesheet, `web/src/styles.css`, from packet 013. Section 3.3 says that Tailwind CSS v4 comes with a later packet.
- UX-01 (P part) asks for "a small reusable design system for typography, spacing, colours, buttons, forms, cards and dialogs" and for "clear status labels".
- On 2026-12-18 David chose the "Studio" direction of the mock-up `docs/design/studio-mockup.html` and logo concept 2, "Moving card", of `docs/design/logo-concepts.html`.
- On 2026-12-18 David also chose shadcn/ui on Base UI, not on Radix. shadcn/ui made Base UI its default in July 2026.
- Goal: bring in the design system and restyle every existing screen in the Studio direction.
- Expected outcome: the screens look like the approved mock-up. Behaviour, wording, routes, roles, accessible names and live-region texts do not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| UX-01 | C / P | 01-work-management.md | C statement: "a polished, responsive interface". P part: the reusable design system for typography, spacing, colours, buttons, forms and cards. Clear status labels as coloured chips |
| UX-01 C item | C (KX-02, KX-07, KX-09, DEC-03) | 01-work-management.md | The identifiers, readable assignees, distinct empty states and saved and error feedback stay as they are. Only their look changes |
| Styling row, section 3.3 | C (DEC-15) | ARCHITECTURE.md | Tailwind CSS v4 builds the one packaged stylesheet |
| Components row, section 3.3 | P | ARCHITECTURE.md | shadcn/ui components on Base UI primitives, owned in `web/src/components/ui/`. This packet changes the row from Radix to Base UI |
| Section 9.3 | P | ARCHITECTURE.md | Design tokens for colour, radius, spacing and elevation through `@theme`. Lucide icons |
| Section 9.3 accessibility target | C (DEC-11) | ARCHITECTURE.md, 04-non-functional-and-operations.md section 6 | WCAG 2.2 AA contrast for text and controls. A clear focus indicator. Keyboard operation stays |
| CSP-01 | C (DEC-07, DEC-31.1) | ARCHITECTURE.md section 9.4 | Styles stay one same-origin packaged stylesheet. No component injects a `<style>` element. No inline style in the source |
| KX-08, KX-10 | C (DEC-03, DEC-31.4) | 01-work-management.md | Move to and the four reorder actions stay real buttons. Keyboard and a simple tap operate them. They are never reachable only by hover |
| KX-09 | C (DEC-03) | 01-work-management.md | The narrow board keeps the column selector. On a narrow viewport the card controls always show |
| Section 9.2, small animations | P | ARCHITECTURE.md | Only short opacity and colour transitions. `prefers-reduced-motion` turns them off |

AT mapping:
- AT-31 (C / P), responsive and accessible journeys: the journeys keep their keyboard and pointer paths. The contrast test (AC3) and the focus test (AC9) give evidence for the WCAG 2.2 AA colour and focus criteria. The final evaluation stays in Increment 7 (DEC-47.7).
- AT-136 (C / P), usability checklist: the C item "Empty, no-match, loading-failure and denied states are distinct (KX-09)" keeps its tests. This packet changes only the look of these states.
- AT-108 (C, AC-29, DEC-29.5): the signed-out shell shows no signed-in text. The E2E leak checks run unchanged (AC10).

## Scope
In scope:
- Build: Tailwind CSS v4 with the Vite plugin. The `@/` import alias through `resolve.tsconfigPaths` of Vite and `paths` of `web/tsconfig.json`.
- Tokens: `web/src/styles/theme.css` (the `@theme` rule) and `web/src/styles/index.css` (the entry stylesheet, base rules, custom variants and the component rules of the semantic class names).
- Components: `web/src/components/ui/` from the shadcn/ui CLI. The CLI is version 4.24.1, base `base` (Base UI), preset `nova`, so style `base-nova`. The components are themed with the tokens. They are Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible. `web/src/lib/utils.ts` re-exports `cn` from the `cn` package. `web/components.json` holds the CLI settings.
- App shell: a top bar with the logo mark, the wordmark and the main navigation. The bar also holds search, the inbox link with its count, the signed-in user and Sign out. On a narrow viewport a Menu button opens and closes the navigation.
- Logo: `web/src/BrandMark.tsx` (the mark), `web/src/brand.ts` (the working name, in one place) and the favicon `web/src/assets/favicon.svg`.
- Screens restyled:
  - project list and project form
  - board: columns, cards, card controls, filter bar, Sort by, column selector, Done window note, live indicator, Load more
  - task page: main panel, facts side panel, activity panel, task create form, task edit form, Change project form, assignees
  - My tasks, search form and results, inbox
  - administration: users, teams, team members, team form, retire confirmation
  - sign-in link, loading, empty, failure and not-found states.
- `web/src/styles.css` is removed.
- Tests: the Python checks in `tests/test_web_config.py` that name `styles.css` or the dependency list, a new `tests/test_design_tokens.py` and a new `web/src/AppShell.test.tsx`.
- Documents: this spec, the test plan, the PR draft, `CHANGELOG.md`, the log, three places in ARCHITECTURE.md (AC11) and the design references under `docs/design/`.

Out of scope / non-goals:
- Any change of behaviour, API, route, accessible name, role or message text. The one new control is the Menu button of the narrow top bar (AC6).
- A DropdownMenu for Move to. "Decision log" gives the reason.
- Dialog and Tooltip. The application has no dialog, and no control needs a tooltip.
- `api/`, migrations, `.github/`, `e2e/`, `docs/requirements/`, the ADRs and other specs.
- Dark mode, new screens and a product name.
- TanStack Router and TanStack Query.
- Dependencies other than the approved list.

## Assumptions
- Packet 063 changes `e2e/` in parallel. This packet changes no file in `e2e/`.
- jsdom applies no stylesheet. The Vitest tests therefore check structure, names and roles. The Python tests check the CSS rules.
- `(max-width: 60rem)` (`NARROW_QUERY`, packet 047) stays the one breakpoint. The top bar uses it too.
- The local npm is 9.2 (Debian). `make sync` and the Hermes worktrees run `npm ci` with it. The package files must work with npm 9 and npm 10.

## Proposed behavior / API
### Public interface
- `web/src/styles/index.css`: the only stylesheet. `main.tsx` imports it.
- `web/src/styles/theme.css`: the tokens.
- `web/src/components/ui/*.tsx`: Button, Input, Textarea, NativeSelect, Label, Badge, Card, Collapsible.
- `web/src/brand.ts`: `PRODUCT_NAME` ("pm-app") and the wordmark parts ("pm", "·", "app").
- `web/src/BrandMark.tsx`: the logo mark as inline SVG. Its colours come from the tokens.
- `web/src/AppShell.tsx`: the top bar and the narrow navigation menu.
- `web/src/StatusBadge.tsx`: the coloured status chip for a workflow state.

### Dependencies

All versions are exact, as in the rest of `web/package.json`.

| Package | Version | License | Kind | Why |
|---|---|---|---|---|
| `tailwindcss` | 4.3.5 | MIT | development | Tailwind CSS v4 (DEC-15) |
| `@tailwindcss/vite` | 4.3.5 | MIT | development | The Vite plugin of Tailwind CSS v4 |
| `@base-ui/react` | 1.10.0 | MIT | runtime | The Base UI primitives of shadcn/ui (Input, Collapsible, `useRender`, `mergeProps`) |
| `cn` | 0.5.2 | MIT | runtime | Joins class names and resolves Tailwind conflicts. It replaces `clsx` and `tailwind-merge` |
| `lucide-react` | 1.94.0 | ISC | runtime | Icons (ARCHITECTURE.md section 9.3 names Lucide) |

`@base-ui/react` brings these runtime packages. Each one has the MIT license:
- `@base-ui/utils` 0.6.0
- `@floating-ui/core` 1.8.1, `@floating-ui/dom` 1.8.1, `@floating-ui/react-dom` 2.1.10, `@floating-ui/utils` 0.2.13
- `reselect` 5.3.0, `use-sync-external-store` 1.7.0, `@babel/runtime` 7.29.17.

`shadcn init` with Base UI also added these packages. This packet removes them:
- `shadcn` 4.24.1 (MIT): the whole CLI as a runtime dependency, only for the file `shadcn/tailwind.css`. That file holds keyframes, scroll-fade and shimmer utilities and data-state variants. No component of this packet uses them.
- `tw-animate-css` 1.5.0 (MIT): animation classes. This packet uses no animation (AC9). David approved it, but nothing uses it.
- `@fontsource-variable/geist` 5.3.1 (OFL-1.1): a web font. The mock-up uses system fonts, and David approved no font package.

This packet also does not keep `class-variance-authority` 0.7.1 (Apache-2.0). David approved it, but it depends on `clsx`, and the brief removes `clsx` from the lock file. An npm `overrides` entry can point `clsx` at `cn`, but npm 9.2 rejects it ("Invalid comparator"). Button and Badge therefore keep their variants in plain typed maps.

### Licence notices (round 3)
- The bundle holds React, Base UI, `cn` and Lucide. Lucide is ISC, and some icons carry the MIT notice of the Feather project.
- `web/vite.config.ts` sets the Vite 8 option `build.license` with `fileName: "third-party-licenses.md"`. The Vite type definitions document the option and its default path `.vite/license.md`.
- `npm run build` writes `web/dist/third-party-licenses.md`. It lists each bundled package with its version, its licence name and its licence text.
- The file lists `@base-ui/react`, `@base-ui/utils`, `@floating-ui/utils`, `cn`, `lucide-react` with the Feather notice, `react`, `react-dom` and `scheduler`.
- Round 7: the Vite report reads only the JS chunks. Three more packages ship code in the bundle, so a build plugin in `web/vite.config.ts` adds their notices:
  - `tailwindcss` 4.3.5 (MIT): Preflight and the utilities in the CSS bundle
  - `vite` 8.4.2 (MIT): the module preload polyfill in the JS bundle. The report holds the Vite core licence only, because the bundle holds no other part of Vite.
  - `rolldown` 1.4.0 (MIT): the runtime helpers in the JS bundle.
- Round 7: the plugin fails the build when a notice of one of the eleven bundled packages is missing. It also fails without the Tailwind copyright line.
- Round 7: an unminified build lists the source of each bundled module. It shows only these eleven packages and the source of the application.
- The Dockerfile copies `web/dist/` whole into the proxy image (`COPY --from=web-build /web/dist/ /srv/pm-web/`). The Dockerfile and the Nginx configuration do not change.

### Lock file metadata (round 3)
- The lock keeps every field of main for each package of main, the `libc` fields of the six `@rolldown/binding-linux-*` entries included.
- Three metadata fields change because of `@base-ui/react`. `@babel/runtime` loses `dev`, because `@base-ui/react` needs it at run time. `@types/react` and `csstype` become `devOptional`, because `@types/react` is an optional peer of `@base-ui/react`.

### Tokens (Studio, density comfortable)

| Token | Value | Mock-up source |
|---|---|---|
| `--color-background` | `#f7f5f1` | `--bg` |
| `--color-card` | `#fffdf9` | `--surface` |
| `--color-muted` | `#efebe3` | `--sunken` |
| `--color-foreground` | `#1f1d1a` | `--ink` |
| `--color-muted-foreground` | `#6b655c` | `--muted` |
| `--color-border` | `#e2dccf` | `--line` |
| `--color-border-strong` | `#cfc6b5` | `--line-strong` |
| `--color-input` | `#857d70` | New. The border of a control, for 3:1 (see below) |
| `--color-primary`, `--color-ring` | `#0f6b62` | `--accent` |
| `--color-primary-foreground` | `#ffffff` | `--accent-ink` |
| `--color-accent` | `#dcefeb` | `--accent-soft` |
| `--color-todo`, `--color-todo-soft` | `#0f6b62`, `#e5eeec` | `--accent`, `--info-soft` |
| `--color-progress`, `--color-progress-soft` | `#94600a`, `#f8ecd2` | `--warn`, `--warn-soft` |
| `--color-blocked`, `--color-blocked-soft` | `#a8321f`, `#f7e3dd` | `--bad`, `--bad-soft` |
| `--color-done`, `--color-done-soft` | `#2f7a3a`, `#e4f1e2` | `--ok`, `--ok-soft` |
| `--color-destructive` | `#a8321f` | `--bad` |
| `--radius-card` | `10px` | `--radius` |
| `--radius-control` | `6px` | `--radius-sm` |
| `--shadow-card` | `0 1px 0 rgb(60 40 10 / 5%), 0 1px 3px rgb(60 40 10 / 6%)` | `--shadow` |
| `--shadow-raised` | `0 10px 24px rgb(60 40 10 / 14%)` | `--shadow-up` |
| `--spacing-board` | `14px` | `--gap` (comfortable) |
| `--spacing-card-y`, `--spacing-card-x` | `12px`, `14px` | `--card-pad` (comfortable) |
| `--font-sans`, `--font-heading` | Segoe UI Variable, Segoe UI, system-ui, sans-serif | `--font`, `--font-head` |

The `@theme` rule clears the default Tailwind colour palette. Only the tokens above make colour classes.

The mock-up border `--line-strong` (`#cfc6b5`) has a ratio of 1.67:1 on the card colour. WCAG 2.2 criterion 1.4.11 asks for 3:1 for the boundary of a control. The new token `--color-input` (`#857d70`) gives 4.00:1 on the card colour and 3.73:1 on the page colour. Inputs, selects, text areas and outline buttons use it. Cards and panels keep `--color-border`, because they are not controls.

### Contrast ratios of the main pairs

`tests/test_design_tokens.py` computes each ratio from `theme.css`.

| Foreground | Background | Ratio | Rule |
|---|---|---|---|
| foreground `#1f1d1a` | background `#f7f5f1` | 15.44:1 | 4.5:1 |
| foreground | card `#fffdf9` | 16.55:1 | 4.5:1 |
| muted-foreground `#6b655c` | background | 5.30:1 | 4.5:1 |
| muted-foreground | card | 5.68:1 | 4.5:1 |
| muted-foreground | muted `#efebe3` | 4.85:1 | 4.5:1 |
| primary `#0f6b62` (links) | card | 6.26:1 | 4.5:1 |
| primary | background | 5.84:1 | 4.5:1 |
| primary-foreground `#ffffff` | primary | 6.36:1 | 4.5:1 |
| todo `#0f6b62` | todo-soft `#e5eeec` | 5.39:1 | 4.5:1 |
| progress `#94600a` | progress-soft `#f8ecd2` | 4.55:1 | 4.5:1 |
| blocked `#a8321f` | blocked-soft `#f7e3dd` | 5.41:1 | 4.5:1 |
| done `#2f7a3a` | done-soft `#e4f1e2` | 4.53:1 | 4.5:1 |
| done (Live indicator) | background | 4.86:1 | 4.5:1 |
| destructive `#a8321f` (alerts) | background | 6.14:1 | 4.5:1 |
| destructive | card | 6.58:1 | 4.5:1 |
| input `#857d70` (control border) | card | 4.00:1 | 3:1 |
| input | background | 3.73:1 | 3:1 |
| ring `#0f6b62` (focus outline) | muted | 5.35:1 | 3:1 |
| ring | card | 6.26:1 | 3:1 |
| primary (drag border, round 3) | muted (column) | 5.35:1 | 3:1 |

Links in running text stay underlined, because primary on foreground is 2.64:1, below 3:1 (WCAG 1.4.1). The hover colour of a primary button is primary at 90 %. White text on it has 5.18:1.

### Components
- Button: a native `<button>`. The Base UI Button adds `tabindex="0"` and its own key handlers to a native button. The board tests require plain native buttons, so the owned shadcn/ui Button does not use it. Variants: `default` (primary), `outline`, `ghost` and `destructive`. Sizes: `default`, `sm` and `xs`. `buttonVariants()` gives the same look to a link, for example Sign in.
- Disabled look (round 2): a disabled or `aria-disabled` button uses the muted text, border and fill tokens. It never changes its opacity. An `aria-disabled` button keeps the focus, so its 3 px outline keeps full strength: 6.26:1 on card and 5.35:1 on muted. Its text has 5.68:1 on card and 4.85:1 on muted. Opacity 0.55 gave the outline only 2.47:1 on card.
- The ghost card controls use the foreground colour when they act. The dimmed state uses the muted foreground colour, so the two states differ.
- Lists (round 2): Tailwind Preflight removes the markers of every list. Safari with VoiceOver then drops the list role. The lists that main showed without markers keep that look and get `role="list"`: cards, My tasks, the inbox and the search results. The activity list also gets `role="list"`. Every other list gets its markers back from a base rule.
- Text wrap (round 4, KX-09, WCAG 1.4.10): headings, paragraphs, definitions, list items, labels and legends use `overflow-wrap: anywhere`. The grid and flex children of the board, the cards and the task page use `min-width: 0`. The panels, the action rows, the top bar and the filters use it too. A 200-character unbroken name, title or description therefore wraps at 320 px. Table cells keep their width, because tables scroll in their own box.
- Tables (round 2): the project list and the three administration tables sit in a box that scrolls sideways on its own. Round 6 (PM-165 A): the box is a region with a name and `tabIndex=0` only while the table is wider than the box. Then a keyboard user can scroll it. A table that fits leaves a plain `div` with no role, no name and no Tab stop, as on main. A ResizeObserver on the box and on the table checks the width again. The name is "Projects table", "Users table", "Teams table" or "Members table". The screen section is already a region named by its heading, so the box gets its own name.
- Input: the Base UI Input. Textarea and Label: native elements, as the base-nova style generates them.
- NativeSelect: a wrapper `<div>` with the native `<select>` and a Lucide chevron. The select keeps its label, keyboard and tap behaviour.
- Badge: `useRender` and `mergeProps` of Base UI. One variant for each workflow state and one for a team.
- Card: the Studio panel.
- Collapsible: Base UI Collapsible Root, Trigger and Panel.

Each swapped control keeps its `type`, `id`, label, `disabled`, `aria-disabled` and handlers. The semantic class names of earlier packets stay, for example `card`, `card dragging`, `board board-narrow`, `actions`, `field` and `panel`. Tests and the layout use them. `index.css` gives each one its Studio look in the components layer.

### App shell
- The `<main>` element stays the root. The `<h1>` keeps the text "pm-app" for assistive technology. The visible wordmark "pm·app" comes from CSS generated content on an `aria-hidden` element, so the heading text does not change. `brand.ts` holds the name and the wordmark parts.
- The mark and wordmark are a link to the project list when the user is signed in. The signed-out shell shows them without a link and shows no other new text.
- Round 2 (DEC-29.5): while the session loads, and while a resumed tab waits for `/me`, the wordmark is no link. On main the heading was plain text, and the Projects link sat in the hidden user bar. A click cannot leave the page and its draft before the session is confirmed.
- The signed-in top bar holds, in this order: My tasks, Inbox, Projects, Administration (when shown), the search form, "Signed in as" and Sign out. The texts, names and conditions do not change.
- On a narrow viewport (`NARROW_QUERY`), a Menu button comes after the heading. It is a Base UI Collapsible trigger with `aria-expanded` and `aria-controls`. The menu starts closed. The panel stays mounted (`keepMounted`), so a draft search term stays when the menu closes. Base UI hides the closed panel with the `hidden` attribute.
- Escape on the Menu button or in the open menu closes the menu and moves focus to the Menu button. A navigation closes it.
- Round 3 (NT-03): on a narrow viewport the inbox link with its unread count stays in the top bar. It sits beside the Menu button, outside the Menu. The conditions do not change: session, role, `inboxDenied` and the resume. A wide viewport keeps the link in the main navigation. One inbox link exists at a time. Round 6: `UnreadCountReader` holds the count, the polling and the live refresh. App mounts it once, keyed by session and role (DEC-29.5). Both layouts render a plain link with that count, so a resize starts no request and keeps the count.
- Round 3 (WCAG 2.4.11): the top bar is sticky on a wide viewport only. On a narrow viewport it scrolls with the page, so a tall open Menu never covers the page. On a wide viewport `html` has `scroll-padding-top` of the measured bar height plus 8 px. A ResizeObserver writes the height to the CSS variable `--top-bar-height` through the CSSOM.
- Round 2: a navigation from a link in the open narrow menu closes the menu and hides the focused link. The focus then moves to the Menu button. On a wide screen, and for a navigation that starts on the page, the focus stays where it was.
- Round 4 (packet 037): a focus in the search form does not count as a menu navigation. A search from the open narrow menu closes the menu, and the Search results heading takes the focus once.
- Round 4: a change across the breakpoint mounts the inbox link again. App records whether the old inbox link had the focus in the render that sees the new layout. After the commit the new link gets the focus.
- Round 3: the top bar records whether the focus is inside the open menu during the render that sees the new visit. That render runs before the commit unmounts the old screen. Only then does the focus move to the Menu button. There is no fallback for focus on the page body.
- A wide viewport has no Menu button. The navigation always shows.
- The favicon is the mark. `web/index.html` links `/src/assets/favicon.svg`. Vite emits it as a file under `/assets/`, never as an inline `data:` address, because the CSP sets `img-src 'self'`.

### Card controls
- Move to and the reorder actions stay two groups of real buttons in each card, with the same names. A new `card-tools` element holds the two groups.
- On a wide viewport with hover and no coarse pointer (`(hover: hover) and (not (any-pointer: coarse)) and (width > 60rem)`), the card controls have opacity 0 until the card has `:hover` or `:focus-within`. Round 4: a touch laptop or a tablet with a mouse matches `(hover: hover)`. The coarse-pointer condition keeps the controls visible there, so a tap never hits an invisible control. Opacity changes only the look. The buttons stay in the accessibility tree and in the Tab order. A Tab to a button shows the controls of its card.
- On a narrow viewport and on a device without hover, the controls always show.
- Round 3: a dragged card keeps full opacity, so its text and focus outline keep their contrast. A 2 px dashed border in the primary colour marks it, 5.35:1 against the muted column. Main used opacity 0.5. The round 1 value of 0.45 put the title at 2.94:1 and the focus outline at 2.11:1.

### Task page
- The facts (Status, Project, Responsible team), Change project and Assignees are in the facts side panel. The description, Edit and the edit form are in the main panel. Activity is in a panel under the main panel.
- On a wide viewport the CSS grid places the facts panel on the right. The DOM order does not change, so the reading order and the Tab order stay as before.
- The status shows as a coloured chip with the same text.

### Inputs / outputs
- Inputs: none new.
- Outputs: one CSS file, one JS file and the favicon file in the build.
- Error handling: the messages do not change. Alerts keep the destructive colour.

### Bundle size (vite build, gzip in brackets)

| Build | CSS | JS |
|---|---|---|
| Before, `8eb6ac7` | 2.32 kB (0.88 kB) | 342.22 kB (102.48 kB) |
| After, this packet (round 4) | 27.28 kB (6.55 kB) | 403.58 kB (126.15 kB) |

## Acceptance criteria
- AC1: `web/package.json` holds exactly the approved packages of the dependency table, pinned exactly, and `package-lock.json` agrees. Each package of main keeps its lock fields, apart from the three changes that "Lock file metadata" names. No Radix package, `clsx`, `tailwind-merge`, `class-variance-authority`, `shadcn`, `tw-animate-css` or font package is in either file. `package.json` has no `overrides`.
- AC2: Tailwind CSS v4 builds the styles. `main.tsx` imports `./styles/index.css`, the only stylesheet import. `web/src/styles.css` does not exist. The source has no inline style and no `<style>` element.
- AC3: `web/src/styles/theme.css` defines the tokens of the token table with `@theme`. Each pair of the contrast table meets its ratio, computed from the file.
- AC4: `web/src/components/ui/` holds Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible from the shadcn/ui CLI, style `base-nova`. They use the tokens. They import no Radix package and use no `asChild`. `web/components.json` names the style `base-nova`.
- AC5: The signed-in top bar shows the mark, the wordmark link to the project list, the navigation, search, inbox, the signed-in text and Sign out. The `<h1>` text stays "pm-app". `brand.ts` is the one place of the name. `index.html` links the favicon. While the session loads and while a resumed tab waits for `/me`, the top bar has no link to the project list. Round 7: the main links sit in a neutral wrapper with no landmark role and no name. The landmarks of the signed-in shell are the landmarks of main: `main`, `search` and the screen regions.
- AC6: On a narrow viewport, a Menu button with `aria-expanded` controls the navigation. One invariant holds for the focus: no change of route, layout or Menu state hides the element that has the focus. If the Menu closes while it holds the focus, the focus goes to the Menu button. A screen that moves the focus itself on arrival, as on main, keeps that focus. The cases:
  - Enter on a link in the open Menu closes the Menu and focuses the Menu button. Back or Forward with the focus in the Menu does the same.
  - A non-empty search submitted from the open Menu closes it, also on the search screen. The Search results heading takes the focus once, as on main. A blank search closes the Menu and focuses the Menu button on every route, also on the search screen.
  - A click on the Menu button that closes the Menu moves the focus to the button when the focus was in the Menu. Safari does not focus a button on click.
  - Escape on the Menu button or in the panel closes the Menu and focuses the button. Escape anywhere else, for example on the narrow inbox link, does nothing.
  - A change to the narrow layout with the focus in the user bar opens the Menu, so the focused control stays visible. A change to the wide layout keeps the focus.
  - A change to the wide layout with the focus on the Menu button moves the focus to the first link of the main navigation. The Menu button exists on the narrow layout only.
  - Back or Forward to the search screen with a remembered term closes the Menu. The Search screen then focuses its Search results heading, as on main.
  - A navigation that starts on the page keeps the focus of main. A wide viewport has no Menu button.
- AC7: On a wide viewport with hover and no coarse pointer, the card controls show on `:hover` and `:focus-within` only. The query is `(hover: hover) and (not (any-pointer: coarse)) and (width > 60rem)`. On every other device, for example a narrow viewport, `(hover: none)` or a touch laptop with a mouse, they always show. The controls stay in the DOM and in the Tab order on every viewport.
- AC8: Every existing Vitest test passes. Two existing test files gain checks: `App.test.tsx` and `ProjectList.test.tsx`. No existing assertion is removed or relaxed.
- AC9: The focus indicator is a 3 px outline in the ring colour. It keeps 3:1 or more, also on a disabled or `aria-disabled` button. Transitions change only opacity and colour. `prefers-reduced-motion: reduce` turns them off.
- AC10: `make e2e-dev` passes with the unchanged E2E tests. After the run, only the resources that carry the run id of this run are removed, if any are left. `make e2e-clean` does not run, because it removes every e2e run on the machine.
- AC11: ARCHITECTURE.md records that packet 064 brought Tailwind CSS v4 and shadcn/ui. It names Base UI, not Radix, for the component primitives, with the reason. The old text stays in "Superseded by packet 064" notes. The file keeps CRLF line endings.
- AC12: Each `ul` and `ol` keeps its list role: it has visible markers or `role="list"`.
- AC13: No screen scrolls sideways at the page level at 320 px or 375 px. This holds with 200-character unbroken user text, for example a project name, a task title or a description. A wide table scrolls inside its own box. The box is a named region with a Tab stop only while the table overflows it. This is the one role and focus exception of the packet. The reason: a keyboard user must reach and scroll a box that scrolls (WCAG 1.4.10 and 2.1.1). A table that fits keeps the roles and the Tab order of main.
- AC14: The built app shows no CSP violation under the production policy of `security-headers.inc.template`. The built `index.html` has no inline style, and the favicon is a separate file.
- AC15: `npm run build` writes `web/dist/third-party-licenses.md` with the licence text of every bundled package. That includes Tailwind CSS, Vite and Rolldown, whose code is in the bundle. The build fails when a notice is missing. Round 8: a heading without licence text below it counts as missing.
- AC16: On a narrow viewport the inbox link with its unread count shows outside the closed Menu and takes the focus by Tab. One inbox link exists. When the viewport crosses the breakpoint, a focus on the inbox link moves to the new inbox link. A resize starts no count request and keeps the count, also while a resumed tab waits for `/me`. The count belongs to the session and role that read it. A sign-out, an expiry or an account switch never shows the old count. Round 9: every change of the user, the role or the session that `/me` confirms starts a new count generation with a fresh count request. A count of an earlier generation never shows.
- AC17: A focused control is never hidden under the top bar. The top bar is sticky on a wide viewport only, and the page keeps a focused control below it.
- AC18: A dragged card keeps full opacity. Its drag border has 3:1 or more against the column.

## Security considerations
- Auth/authz impact: none. No request, route or permission changes.
- Input handling or injection risk: none new. User text still renders as React text. The wordmark uses CSS `content: attr(...)` on constant attributes from `brand.ts`, never on user text.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the signed-out shell adds only the mark and the wordmark. The E2E leak checks (AT-108) run unchanged.
- File system access impact: none.
- Network or external service impact: no font, icon or stylesheet loads from a CDN. The favicon is a packaged file (CSP-01, `img-src 'self'`).
- Dependency or supply-chain impact: five new direct packages with exact pins, and eight transitive runtime packages. The licenses are MIT and ISC. `make security` runs `npm audit`. The `check:no-eval` check of the bundle proves that the runtime packages hold no `eval`.
- CSP-01: the Base UI documentation (CSP Provider) names the components that inject a `<style>` element: ScrollArea, Select with `alignItemWithTrigger`, and PasswordField. This packet uses none of them. The Collapsible Panel sets only CSS custom properties through the `style` property of the element. The CSP allows that, because it is not an inline style attribute in HTML.
- Security notes for reviewers/testers: check that `dist/` has one CSS file, the favicon as a file, no `data:` favicon and no inline style element.
- Round 2 CSP check: `make e2e-dev` uses `proxy-dev`, which sends no CSP. A temporary driver outside the repository served the built `web/dist` with the exact production header. It ran on a throwaway e2e stack and recorded every `securitypolicyviolation` event and CSP console error. The PR draft gives the result.

## Edge cases
- Exactly 960 px (60rem): the top bar, the board and the card controls all use the narrow rule. Each one uses `(max-width: 60rem)` or its exact complement `(width > 60rem)`.
- A resize from narrow to wide while the menu is open: the navigation shows, and the Menu button goes. The search draft stays.
- A touch screen wider than 60rem: `(hover: none)` keeps the card controls visible.
- A card with the keyboard focus on its title link: `:focus-within` shows the controls before the user tabs to them.
- A long project name, task title or search term: the text wraps (`overflow-wrap: anywhere`), as before.
- A resumed tab hides the signed-in content with the `hidden` attribute. Tailwind's base rule keeps `[hidden]` as `display: none`, also on a flex element.
- A disabled control: Button keeps the native `disabled` attribute. An `aria-disabled` control keeps the focus and looks disabled.

## Test guidance
- AC1 -> `tests/test_web_config.py::test_web_dependencies_are_exact_and_agreed`, `test_package_lock_matches_package_json`, `test_adversarial_dependency_drift_detected`, `tests/test_design_tokens.py::test_removed_packages_are_absent`
- AC2 -> `tests/test_web_config.py::test_web_source_renders_text_only`, `test_adversarial_web_source_problem_detected`, `tests/test_design_tokens.py::test_tailwind_builds_the_styles`, `test_stylesheets_load_nothing_remote`
- AC3 -> `tests/test_design_tokens.py::test_tokens_match_the_studio_values`, `test_contrast_pairs_meet_wcag_aa`, `test_adversarial_low_contrast_detected`
- AC4 -> `tests/test_design_tokens.py::test_ui_components_present_and_themed`, `test_components_json_names_base_ui`
- AC5 -> `web/src/AppShell.test.tsx`, the resume tests of `web/src/App.test.tsx`, `tests/test_design_tokens.py::test_index_links_the_favicon`, `test_brand_name_in_one_place` Round 7: `AppNarrow.test.tsx` "the signed-in shell has the landmarks of main and no navigation landmark".
- AC6 -> `web/src/AppShell.test.tsx`. It includes "a keyboard navigation from the open narrow menu moves the focus to the Menu button". It also includes "a navigation from a page link with the narrow menu open does not focus the Menu button". `web/src/AppNarrow.test.tsx` checks the search from the open narrow menu (round 4). Round 5: `web/src/AppNarrow.test.tsx` checks Back with the focus in the search box, a second search and an empty search. It also checks a resize with the focus in the user bar, Escape on the inbox link, the Menu button and a failed sign-out. Round 6: the widening, blank search and Back to the search screen tests. Round 7: the click on Menu with the focus in the search box.
- AC7 -> `tests/test_design_tokens.py::test_card_controls_show_on_hover_or_focus`, `test_breakpoints_follow_the_narrow_query`, the existing board keyboard tests in `web/src/BoardNarrow.test.tsx` and `web/src/BoardOrder.test.tsx`
- AC8 -> the full Vitest suite
- AC9 -> `tests/test_design_tokens.py::test_focus_outline_and_reduced_motion`, `test_disabled_buttons_keep_a_full_strength_focus_outline`, `test_adversarial_faded_outline_detected`
- AC10 -> `make e2e-dev`
- AC11 -> `tests/test_design_tokens.py::test_architecture_records_packet_064`
- AC12 -> the list check of `web/src/testSetup.ts` (every list that a Vitest test renders), `tests/test_design_tokens.py::test_lists_keep_markers_or_role`
- AC13 -> the reflow walk of the temporary driver, with 200-character text on six screens at 320 px and 375 px. Also `tests/test_design_tokens.py::test_long_user_text_wraps` and `web/src/ProjectList.test.tsx` ("the project table sits in a focusable scroll region named Projects table") and `tests/test_design_tokens.py::test_tables_scroll_in_their_own_box`. The CSP driver also checks the page width at 320 px and 375 px. Round 6: `web/src/ProjectList.test.tsx` checks a table that fits and one that overflows, and the Chromium driver checks both widths.
- AC14 -> the static check of `web/dist` and the CSP driver (manual, recorded in the PR draft)
- AC15 -> `tests/test_design_tokens.py::test_build_emits_the_licence_notices` and a check of `web/dist` after `npm run build` Round 7: `test_build_adds_and_requires_every_bundled_notice`, and the build itself fails without a notice. Round 8: `web/src/licenceNotices.test.ts`.
- AC16 -> `web/src/AppNarrow.test.tsx`, including the resize tests of round 4 Round 6: the count request tests with and without a resumed tab. Round 7: the account-switch and sign-out tests of the count. Round 8: the role round trip test. Round 9: the count generation tests.
- AC17 -> `tests/test_design_tokens.py::test_sticky_top_bar_never_covers_the_focus` and the Tab and Shift+Tab walk of the temporary driver in Chromium
- AC18 -> `tests/test_design_tokens.py::test_dragged_card_keeps_full_opacity` and the pair primary on muted of `test_contrast_pairs_meet_wcag_aa`

## Decision log
- 2026-12-18: David chose the Studio direction, density comfortable, card controls on hover and focus on wide screens, and logo concept 2 with the wordmark "pm·app".
- 2026-12-18: David chose shadcn/ui on Base UI, not Radix (shadcn/ui default since July 2026). The components come from `shadcn init -t vite -b base -p nova` and `shadcn add`, version 4.24.1.
- 2026-12-18: Move to stays a group of buttons, not a DropdownMenu. A Base UI menu has the roles `menu` and `menuitem` and renders its items only when open. The E2E walk-through clicks the button "Blocked" in the group "Move ... to", and the E2E tests stay unchanged.
- 2026-12-18: The narrow navigation uses Base UI Collapsible (the disclosure pattern), not a menu. The links stay links, and no `<style>` element is injected.
- 2026-12-18: Button renders a native `<button>`, not the Base UI Button. "Components" gives the reason.
- 2026-12-18: `class-variance-authority` is not kept, because of `clsx`. "Dependencies" gives the reason.
- 2026-12-18: The favicon is in `web/src/assets/`, not `web/public/`. The images and the `web-dev` Compose service copy or mount only `web/src` and `web/index.html`. A `web/public/` folder needs changes to the Dockerfile, `.dockerignore` and Compose. Vite emits the file under `/assets/`, which the proxy already serves.
- 2026-12-18: The first screenshot run showed that Escape did nothing while the focus was still on the Menu button. The Escape handler moved from the panel to the Collapsible root.
- 2026-12-18, round 2: David accepted fewer packages than approved: no `class-variance-authority`, `tw-animate-css`, `shadcn` or font package. The plain variant maps stay, with no npm override.
- 2026-12-18, round 2: the lock file keeps the resolutions of main for every package that the new dependencies do not need, for example `@babel/code-frame` 7.29.17.
- 2026-12-18, round 2: the table boxes are named "<screen> table", not by the heading. The screen section is a region named by the heading already.
- 2026-12-18, round 3: the narrow inbox link moves between the main navigation and the top bar with the breakpoint. CSS cannot move a single node out of the hidden Menu panel, and a copy in both places gives two inbox links.
- 2026-12-18, round 3: the top bar is not sticky on a narrow viewport. A tall open Menu then never covers the page, and no clearance is needed there.
- 2026-12-18, round 3: long unbroken board names, task titles and descriptions can make the page scroll sideways at 320 px. Main has the same gap.
- 2026-12-18, round 4: Codex asked to close that gap in this packet, in CSS only, because AC13 claims no sideways scroll. The wrap rule and the `min-width: 0` rule close it.
- 2026-12-18, round 5: a search submission is marked by a submit capture on the Menu panel. The round 4 rule, any focus in the search form, also skipped the refocus for Back and Forward. That left the focus on a hidden search box.
- 2026-12-18, round 5: a second search on the search screen starts no new visit, because the route does not change. The submit capture closes the Menu itself.
- 2026-12-19, round 6: the count reader moved out of the inbox link, so the layout can move the link without a new request. Main sends no count request on a resize.
- 2026-12-19, round 6 (PM-165 A): the table box is a region with a Tab stop only while it overflows. A box that always took the focus added a landmark and a Tab stop that main does not have.
- 2026-12-19, round 6: the invariant names screens that move the focus on arrival. The Search screen focuses its heading after a search and after Back with a remembered term, as on main.
- 2026-12-19, round 7: David made new focus edge cases in the narrow Menu or on resize follow-ups, not blockers. The condition: the focus stays visible, and the e2e and focus tests pass.
- 2026-12-19, round 7: the plugin reads the licence files from `node_modules` at build time. The web package has no Node type definitions, so the plugin loads `node:fs` through a dynamic import.
- 2026-12-18: The task page keeps its DOM order. Only the CSS grid places the facts panel on the right, so the reading and Tab order do not change.
