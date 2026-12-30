# Test Plan: live-project-page

Path: `docs/test-plans/153-live-project-page.md`

## What changed

- New live topic `project:{project_id}` with the check of `GET /api/v1/projects/{project_id}`.
- `event_frames()` gives `project.changed {sub, project_id, change}` for a `project.changed` row, and a counts frame for the project board events that change column totals.
- The frame check holds the changed keys. A Portfolio viewer skips a change of "Contributors only" fields alone.
- `AccessWatcher` re-checks, closes and drains `project:` subscriptions.
- Web: `useLiveProject.ts`, `projectPurge.ts`, and the subscriptions of the project page and the project board header.

## Acceptance tests (06)

- AT-62 (project page part): an edit and task changes in one browser update the open project page in another browser.
- AT-83 (project page part): a Portfolio viewer subscribes to a readable project page. The board and task parts stay in packet 028.
- AT-85 (counts part): a viewer gets the updated counts, and no frame carries a task ID or title. The custom field value parts come with I4-15b.
- AT-88 (project page): a membership removal closes the page subscription (AC-27 rules 17 and 18).
- AT-130.12: setup only. The topic exists for the I4-17 measurement.

## Acceptance criteria coverage

- AC1: `api/tests/test_live_project_page.py`:
  - `test_subscribe_readable_page` (owner, Contributor, viewer, viewer with a user grant)
  - `test_unreadable_page_denied` (hidden project, viewer without a route, outsider, missing project, upper-case UUID)
  - `api/tests/test_live_topics.py`: `test_parse_topic`, the `project:` rows
  - `api/tests/test_live_subscribe.py`: `test_denial_is_not_found`, the hidden project page row
  - `api/tests/test_live_project_frames.py`: `test_topic_check_of_the_page`.
- AC2:
  - `test_live_project_frames.py`: `test_project_changed_frame`, `test_bad_project_changed_dropped` (5 rows)
  - `test_live_project_page.py`: `test_edit_reaches_every_page`, `test_viewer_skips_contributors_only`, `test_viewer_gets_standard_fields`
  - `api/tests/test_project_edit_api.py`: `test_project_changed_gives_one_page_frame`, the frame of a real edit
  - `test_live_project_frames.py`: `test_merge_past_the_bound_keeps_the_keys`, `test_merge_with_a_keyless_check_gives_the_topic_check`, `test_refetch_collapse_keeps_the_keys`, `test_collapsed_check_of_mixed_checks`
  - `test_live_project_page.py`: `test_collapsed_check_still_skips_the_viewer`.
- AC3:
  - `test_live_project_frames.py`: `test_counts_mapped` (5 rows), `test_counts_unmapped` (10 rows), `test_field_values_unmapped`, `test_link_move_counts_both_pages`
  - `test_live_project_page.py`: `test_counts_reach_the_viewer`.
- AC4:
  - `test_live_project_page.py`: `test_access_loss_closes_the_page`, `test_downgrade_keeps_readable_pages`
  - `api/tests/test_live_set_checks.py`: `test_project_pages_same_result`.
- AC5: `web/src/ProjectLive.test.tsx`:
  - "AT-62: a detail change reloads the project page once after the window"
  - "AT-85: a counts change reloads the task counts"
  - "a frame of another project or of an unknown change reloads nothing"
  - "subscription.closed purges the page in every tab before the reload answers"
  - "view.refetch purges the page and shows only what the reload returns"
  - "a purge message of another project or of another view changes nothing"
  - "an error answer of another code keeps the page"
  - "the board header reloads the board on a detail change only"
  - "the page subscribes again after %s and an ok reload" (`subscription.closed` and `error not_found`)
  - "the page subscribes again after a reconnect and reloads"
  - "the board header subscribes again after %s and an ok board reload" (`subscription.closed` and `error not_found`)
  - "the board header reloads the board on view.refetch and keeps its subscription"
  - "the board header subscribes again after a reconnect".
  - Updated: `web/src/BoardLive.test.tsx` and `web/src/LiveGap.test.tsx` count the board topic subscribes, because the board header adds a second subscribe.
- AC6: `e2e/tests/live-project-page.spec.ts`: "AT-62, AT-83, AT-85: an edit and task changes in one browser update the open project page of a viewer".

## Adversarial cases (beyond the spec edge cases)

- `project.changed` rows that give no frame and one error log line each:
  - the change `leak:Secret name`
  - `changed_keys` as a string, and a key list of objects
  - a bad project ID, and an extra `name` key.
- A viewer page and a changed key `f_0c0009` that names no field definition. The frame reaches the viewer.
- Messages on the `pm-purge` channel that change nothing. The page keeps its data and reads nothing:
  - a purge message of another project
  - a discussion purge message with the project ID
  - a message with a number ID, and a plain string.
- A queued frame with 70 checks of hidden keys. The collapsed check keeps the keys, and a viewer still gets no frame.
- An `error {code: limit}` on the project topic. The page keeps its data and posts no purge.
- A subscribe with an upper-case project UUID. It gets `not_found`.

## Edge cases

- A workflow move gives two counts frames and one reload: `test_counts_reach_the_viewer` waits for the counts frames of the move.
- A mixed change of a hidden and a readable key reaches the viewer: `test_viewer_skips_contributors_only`.
- A role downgrade keeps readable pages open: `test_downgrade_keeps_readable_pages`.
- A pre-purge answer that arrived but did not render yet never shows: "subscription.closed purges the page in every tab before the reload answers".

## Regression

- `make test`: the whole pytest and Vitest suites, the web build and the no-eval check.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: every Playwright project, the new `live-project-page` included.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_live_project_frames.py api/tests/test_live_project_page.py -q
npm --prefix web test -- src/ProjectLive.test.tsx
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
flock /dev/shm/pm-e2e.lock make e2e-dev
```
