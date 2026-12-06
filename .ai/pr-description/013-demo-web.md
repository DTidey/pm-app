## Summary
- Implements DEC-36 (C): the demo slice screens before GATE-I2. GATE-I2 still applies to the rest of Increment 2.
- A user can do the whole slice of 06-delivery-and-acceptance, section 2.4, in a browser, without its live part:
  1. sign in
  2. see the projects
  3. create a project
  4. open its board
  5. create a task with a responsible team
  6. change the task status
  7. reload the page and see the change.
- Screens, all on the packet 012 API without any API change:
  - `/projects` (also `/`): the project list with the display ID, the name, the status and the four task counts (PR-01, PR-03). Create project with the PR-02 C fields. The server's 422 messages show at their fields.
  - `/projects/<project_id>`: the board with the four columns in the fixed order (KB-01, KX-01) and "50 of N shown". It has the Done window with the exact UTC cutoff and Show older Done (KX-05). It also has Refresh and Create task (KX-06).
  - Move to: one button for each other state on every card. It sends the expected workflow and scope revisions (KX-08). A 409 shows "This task changed. The board is reloaded." and reloads the board (D-05). 403, 404 and other failures also show a reason and reload.
- Every write reloads the affected data from the server. There is no optimistic local state.
- Portfolio viewers see the list without Create project, board links or Move to. A board address shows the server's 403 message (AC-02).
- SES-01 item 3: user actions send `X-PM-Interaction: user`. Reloads after a write and focus refreshes send no marker.
- A 401 on any screen request shows the sign-in link.
- CSP-01: all user text renders as text. No inline script, no inline style, one packaged stylesheet. The CSP does not change.
- `web/vite.config.ts` sets `appType: "spa"` explicitly. The production Nginx already serves `index.html` for these paths.
- README: the "Demo walk-through" section.
- No new dependency. No change to `api/`, migrations, `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Spec
- Spec: `docs/specs/013-demo-web.md`
- Test plan: `docs/test-plans/013-demo-web.md`
- PR draft path: `.ai/pr-description/013-demo-web.md`
- Requirements covered:
  - DEC-36 (C) and 06 section 2.4 (C, without the live part)
  - PR-01, PR-02 (C parts), PR-03, KB-01
  - KX-01, KX-02, KX-04, KX-06, KX-08 and KX-09 (parts), KX-05, D-05
  - AC-02, AC-05, AC-06 (screen part)
  - SES-01 item 3, DEC-29.5, CSP-01
  - 04 accessibility (C, DEC-11, part: keyboard, labels, validation messages, status change without dragging)
  - AT-01, AT-03, AT-06, AT-13, AT-28, AT-38, AT-41, AT-98 (C, screen parts), AT-09 (P, part), AT-31 (C / P, part).

## Acceptance Criteria
- [x] AC1: `/` and `/projects` show the list, and `/projects/<uuid>` shows its board, also on a fresh page load. Links use `pushState`, and Back works. An unknown path or a non-UUID ID shows "Page not found." without a board request.
- [x] AC2: The production proxy serves `index.html` with the CSP-01 header for `/projects` and `/projects/<uuid>`. `vite.config.ts` sets `appType: "spa"`.
- [x] AC3: The list shows the display ID, the name, the status and the four task counts, "N of M shown." and "No projects.". Refresh reads it again.
- [x] AC4: Create project shows labelled fields with the defaults Medium and Organisation. It sends the right body with the CSRF token and the marker, then reloads the list without the marker.
- [x] AC5: 422 messages show at their fields with `role="alert"` and `aria-describedby`, or at the top of the form. The entered values stay. A second submit is impossible while one is pending. Cancel is disabled while a create is pending.
- [x] AC6: The board shows the project, "Work you can access" and the four labelled columns in the fixed order with totals. Cards show the display ID, the title and the team. "50 of N shown" and "No tasks." show where they apply.
- [x] AC7: The Done column shows the exact UTC cutoff, with seconds and fraction, and both counts. Show older Done reads `done=all`. Refresh reads the board with the marker.
- [x] AC8: Create task lists the non-retired teams and preselects a single team. It sends the right body with the CSRF token and the marker. Then it reloads the board without the marker.
- [x] AC9: A 422 `invalid_reference` shows its message and reloads the team list. A team that is gone is no longer in the select.
- [x] AC10: Move to has one button for each other state. A click sends the card's revisions with the CSRF token and the marker. Success announces the move and reloads without the marker.
- [x] AC11: Nothing moves before the server answers. 409, 403, 404 and other failures show their reason and reload. A later move uses the revisions of the reloaded card.
- [x] AC12: A Portfolio viewer sees no create control, no Move to and no board link. A board address shows "You do not have access to this board.".
- [x] AC13: A 401 shows the sign-in link. A focus refresh reloads the open screen without the marker. The screens write nothing to browser storage.
- [x] AC14: User text with HTML shows as text. The source has no `dangerouslySetInnerHTML`, no `innerHTML` and no `style` attribute. One stylesheet. `check:no-eval` passes. The CSP text does not change.
- [x] AC15: Every field has a label. Every action is a button or a link. Errors use `role="alert"`, and success messages use `role="status"`.
- [x] AC16: README "Demo walk-through", `CHANGELOG.md` and `log/changelog-2026-12-06.md`.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition: the server authorisation of packet 012 does not change. The screens hide controls by role for convenience only. The new client code renders user text as text, keeps the CSRF token in memory and puts only IDs in the page address. No new dependency.
- Results:
  - `make test` after round 6: pytest 1578 passed, 0 skipped. The PostgreSQL 17, Dex, image and proxy Docker tests ran, including the `/projects` paths of `test_spa_index`. Vitest: 12 files, 183 tests passed. The build passed `check:no-eval`.
  - `make lint`, `make security` (no known vulnerabilities, 0 npm vulnerabilities) and `make precommit` passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - A mutation check: three deliberate faults (a marked reload, a fixed revision, an open `canWrite()`) each made tests fail.
  - Review round 1 (fresh-context reviewer): no blockers. Two race findings fixed with failing tests first. Two small fixes taken.
  - Codex review, round 2: two blockers fixed with failing tests first.
    - Cancel stays disabled while a create is pending, in both forms. A late answer can no longer close a reopened form or allow a second create.
    - The Done cutoff shows the exact server value in UTC, with seconds and fraction.
    - Related cases from the same check: the task form survives a failed board refresh, and an unmounted screen sends no reload.
    - Four commit subjects with the packet number were reworded. Their content did not change.
  - Codex review, round 3: two blockers and two smaller findings fixed with failing tests first.
    - A move waits for the newest board answer. A stalled older reload no longer keeps the move buttons disabled.
    - After a 401 or a sign-out, an older `/me` answer can no longer sign the user in again.
    - A cutoff with an invalid offset shows unchanged instead of a render error.
    - The test stub fails a test on any request without a handler. No existing test sent one.
    - Generalising check: an older `/me` OK after a newer 401, a `/me` after sign-out, a malformed 422 item and an unencodable task ID. Each has a fix and a test.
  - Round 4 (DEC-29.5): an account switch in another tab hides the screen and clears all state of the old user before the new user renders. The same user keeps the draft. A page restored from the back-forward cache shows nothing until `/me` confirms the session.
  - Round 5 (Codex review): three blockers fixed with failing tests first.
    - A 401 during the browser-state clearing now stops the account switch.
    - A screen that mounts after a background `/me` check loads without the user marker.
    - A resumed tab hides its mounted content until `/me` answers. The same user gets the open draft back.
  - Round 6 (Codex review): a resume or a restore now ignores every `/me` read sent before it. An older answer cannot show the old user again.
  - Round 7 (Codex review, fix by Hermes): each screen and each sign-out keeps the epoch of its session. A late 401 or a late sign-out failure of an older session changes nothing on the screen of the new user.
  - The tests ran in a private virtual environment and a worktree `node_modules`. The shared `.venv` did not change.
- Not checked:
  - The slice in a real browser on the development stack, with Dex sign-in.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- No browser test runs the slice end to end on the development stack. Card `t_a10d0dbf` adds the Playwright smoke test. Until then, a manual run before the demo is the check.
- CSP-01 asks to verify every interactive screen with the policy enforced. The development proxy sends no CSP, and only the production proxy does. The source checks and `check:no-eval` cover the known risks.
- The project list and the team select read one page of at most 200. Load more waits for Increment 2.
- The plain stylesheet differs from the Tailwind CSS v4 choice (C, DEC-15). A later packet replaces it.
- The screens skip C rules that wait for Increment 2: live updates, filters, assignees, task detail, Load more, reorder and the phone column selector. The spec lists each one under "Follow-ups".
- ARCHITECTURE.md 3.3, 9.1 and 12.8 do not describe the demo screens yet. The spec lists the lines under "Follow-ups".
