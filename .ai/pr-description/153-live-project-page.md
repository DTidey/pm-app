## Summary

- Spec: `docs/specs/153-live-project-page.md`
- Test plan: `docs/test-plans/153-live-project-page.md`
- PR draft path: `.ai/pr-description/153-live-project-page.md`
- Build packet I4-03 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. It builds on packets 150 (project edit API) and 152 (project page), both merged. The build plan marks I4-03 as risky, so it has its own PR.
- Requirements covered:
  - AC-27 rules 2, 3, 4, 6, 9, 11, 14, 17 and 18
  - AC-25 rule 10 and AC-29
  - DEC-29.3, DEC-37.10, DEC-45.15, DEC-55.4 and DEC-62.18
  - RT-01 and RT-07
  - ARCHITECTURE.md 6.1 and 6.3.
- Behaviour change:
  - New live topic `project:{project_id}`. Its subscribe check is the check of `GET /api/v1/projects/{project_id}`. A Portfolio viewer subscribes to a readable project.
  - A project edit gives `project.changed {sub, project_id, change: detail}` to every open page.
  - A task create, move, scope change or departure on a project board gives `project.changed {change: counts}` to the page of that project.
  - A Portfolio viewer gets no frame for a change of "Contributors only" fields alone.
  - `AccessWatcher` closes a project page subscription that its user can no longer read.
  - The project page reloads on `detail` and `counts`. The project board header reloads the board on `detail`. An access closure or a refetch purges the project page in every tab.

## Changes

- API (`api/src/pm/live/`):
  - `topics.py`: `TopicKind.PROJECT`.
  - `enums.py`: `Change.COUNTS`. No write uses it.
  - `checks.py`: `Check.project` and `Check.keys`, `topic_check()` for the new kind, `readable_projects()`, `hidden_keys()`, `viewer_keys()`, and the two new parts of `_passes()`.
  - `set_checks.py`: `permitted_many()` checks the project pages (`_readable_boards()` with the action `project.read`) and the viewer keys.
  - `fanout.py`: the `project.changed` branch (`_project_page()`) and the counts mapping (`_counts()`, `COUNT_CHANGES`).
  - `access.py`: `FRAME_EVENTS` adds `project.changed` for the drain. Project pages are not field refetch views.
  - `outqueue.py` (round 2): past the bound of 64 checks, and in `_collapse_refetches()`, a project page frame keeps `collapsed_check()`. `check_bytes()` counts the keys.
- Web (`web/src/`):
  - `useLiveProject.ts` (new): the subscription, the 300 ms window, the purge and the renew after a closure. Round 2: `loaded` is the data of the newest ok answer, so the board header renews after an ok board reload.
  - `projectPurge.ts` (new): the project page purge on the existing `pm-purge` channel.
  - `live.ts`: the frame type `project.changed` and its `project_id`.
  - `ProjectOverview.tsx`: the subscription, and the purge generation of each answer.
  - `Board.tsx`: the board header subscription.
- Tests:
  - New: `api/tests/test_live_project_frames.py`, `api/tests/test_live_project_page.py`, `web/src/ProjectLive.test.tsx`, `e2e/tests/live-project-page.spec.ts`.
  - Appended: `test_project_pages_same_result` at the end of `api/tests/test_live_set_checks.py`.
  - Updated: the `project:` rows of `test_live_topics.py` and `test_live_subscribe.py`, `test_project_changed_gives_no_frame` of `test_project_edit_api.py`, now `test_project_changed_gives_one_page_frame`, and the subscribe counts of `BoardLive.test.tsx` and `LiveGap.test.tsx`.
  - `e2e/playwright.config.ts`: the new project `live-project-page`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/153-live-project-page.md` and `log/153-live-project-page.md`.
- No migration and no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: `project:{project_id}` is a topic with the check of the project read. The owner, a Contributor and a Portfolio viewer with a route subscribe. A hidden, missing or unreadable project gets `not_found`.
- [x] AC2: A `project.changed` row gives one frame with the project ID and the change type only. A viewer skips a change of "Contributors only" fields alone. A bad row gives no frame and logs the error.
- [x] AC3: Create, workflow and scope changes and `task.left_board` on a project board give one counts frame with no task data. Every other change gives no counts frame.
- [x] AC4: `AccessWatcher` closes an unreadable project page subscription and keeps a readable one. `permitted_many()` agrees with `permitted()`.
- [x] AC5: The project page and the board header subscribe and reload. A closure, a denial and a refetch purge the page in every tab before the reload answers.
- [x] AC6: In two browsers, an owner edit and task changes update the open page of a Portfolio viewer with no reload.

AT cases:

- AT-62 (project page):
  - pytest `test_edit_reaches_every_page`
  - Vitest "AT-62: a detail change reloads the project page once after the window"
  - E2E "AT-62, AT-83, AT-85: an edit and task changes in one browser update the open project page of a viewer".
- AT-83 (project page): `test_subscribe_readable_page` (viewer rows), `test_unreadable_page_denied`, and the E2E test.
- AT-85 (counts part): `test_counts_reach_the_viewer`, `test_counts_mapped`, `test_counts_unmapped`, Vitest "AT-85: a counts change reloads the task counts", and the E2E test.
- AC-25 rule 10 and AC-27 rule 9: `test_viewer_skips_contributors_only` and `test_project_changed_frame`.
- AT-88 (project page): `test_access_loss_closes_the_page`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: the items for the approver below.

## Items for the approver

Access paths of the new topic:

- Subscribe: `subscribe_allowed()` runs `permitted()` with `Check(project=id)` in the actor snapshot. The check is `visible_projects(actor)` and `authorize(project.read)`, as `get_project()`. A denial is `error {sub, code: not_found}`.
- Before send (DEC-29.3): each frame keeps its own check. The hand-off runs `permitted()` again with the committed state.
- Access change: `AccessWatcher` puts `topic_check()` of each `project:` subscription in `permitted_many()`. An unreadable subscription drains its queued frames, each with its check, then gets `subscription.closed {access}`.
- A project page that stays readable gets no `view.refetch` here. The grant, visibility and owner cases come with I4-09a, I4-09b and I4-10.

Frame contents:

- `project.changed {type, sub, project_id, change}` only. `change` must parse as `Change`, else the row is dropped with the error log.
- `changed_keys` stays in the server check. A Portfolio viewer fails the check when every key is a "Contributors only" field key. The flags are read in the hand-off transaction.
- A counts frame names no task. Its check is the page read alone, because every reader of the project reads its counts (D-03.C).

Merged and collapsed checks (round 2):

- `Queued.merge()` past 64 checks and `_collapse_refetches()` over the ceiling use `collapsed_check()`.
- For a project page, it keeps the project and the union of the changed keys. A check with no keys, or of another form, gives the topic check.
- This is exact. A frame leaves when one of its checks passes. For a viewer, that is the case exactly when the union holds a readable key.
- Rejected: a fixed "viewer-readable" flag at fan-out. The flags can change before the hand-off.

Changed P statements of spec 147 (DEC-62.18 allows this in the packet spec):

- The counts mapping has no archive change yet. `Change` has no value `archive` on main. I4-12a adds it to `COUNT_CHANGES`.
- New: the counts mapping applies only to events that name the project board.
- New: project pages are not views of the packet 100 field refetch rule until I4-16a adds the `_shows()` branch.
- New: the board header has no purge channel, because it holds no project page data.

Note: spec 147 says that the hub already skips viewers with the `fields` key of `task.changed`. Main stores that key but does not read it. Task pages have no viewers, so nothing is lost. The log file records it.

## Not in this PR (Follow-ups)

- I4-12a: add the `archive` change to `COUNT_CHANGES`. I4-12b: `project.archive_changed` and its frames, the counts of the page included.
- I4-09a, I4-09b, I4-10: the `view.refetch` cases of project pages after grant, visibility and owner changes.
- I4-16a: the `TopicKind.PROJECT` branch of `_shows()`, then project pages as field refetch views.
- I4-15b: the custom field value parts of AT-85, with real "Contributors only" project fields.
- I4-15: the first write of custom field keys in `changed_keys`. Its tests must cover the queue bound with real fields. This packet keeps the keys through the bound (`collapsed_check()`). The other possible fix is a fixed "viewer-readable" flag at fan-out.
- I4-17: the AT-130.12 measurement of the project page, and the project page traffic of the counts frames.
- The docs work of spec 147: ARCHITECTURE.md 6.1 can name `Change.COUNTS` and the counts mapping as built.

## Checks

Round 2 results:

- [x] `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `make test` as one command: pytest 5,628 passed. Vitest 1,630 tests in 83 files pass. The web build and the no-eval check pass.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 145 passed and 1 failed. The `live-project-page` and `field-admin` tests passed.
  - The failure: `at108-two-tabs.spec.ts:46` ("sign-out in one tab clears the signed-in state in both tabs"). The Dex sign-in did not show "Signed in as viewer" within 20 seconds. `make test` ran on the host at the same time.
  - A rerun of the `at108` project alone on a new stack: 52 passed, that test included. Each cleanup left no container, network, volume or image tag.
- In round 1, `field-admin.spec.ts:86` failed in the full run and passed alone.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `b802d38`, head `HEAD`) passes.
