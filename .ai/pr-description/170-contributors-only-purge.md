## Summary

Spec: `docs/specs/170-contributors-only-purge.md`

This packet is build packet I4-16a of `docs/specs/147-increment-4-design.md` (DEC-62.18). A project or risk/issue field that an open project page showed can become "Contributors only". A Portfolio viewer with that page now gets `view.refetch` (AT-107 viewer project page repeat, AC-29 rule 2). No migration, no dependency, no web change.

- `_bump()` names the field (`field_id`, `show_on_cards`) in `field.contributors_only_changed` for an active project or risk/issue field. A task field and a retired field still name none (AC-25 rule 8).
- `FIELD_KINDS` gains `field.contributors_only_changed`.
- `_shows()` gains a `TopicKind.PROJECT` branch. A project page shows its organisation project fields, the organisation risk/issue fields and the project custom fields on its risks/issues.
- `_Field` gains the record type. A task page or a board shows task fields only.
- A mark change affects only the pages of Portfolio viewers. Contributor and administrator pages get nothing.
- A retirement and a restore carry the mark at the change (`contributors_only`). So each change refetches a viewer page exactly when it alters what the page shows. A viewer never gets a frame for a field that the page did not show (AC-25 rule 6).
- The project page rule of packet 165 no longer refetches every project page on a task field mark change.

## Changes

- API:
  - `api/src/pm/modules/fields/service.py`: `edit_field()` passes the field row to `_bump()` for an active project or risk/issue field. `_bump()` adds `contributors_only` to a retirement and a restore.
  - `api/src/pm/live/field_affected.py`: `MARK_KIND`, `FIELD_KINDS`, `_Field.record_type`, the two mark flags of `Named`, `_affects()`, the project branch of `_shows()`, and the role flag in `Case`.
  - `api/src/pm/live/access.py`: project pages join the field rule. The field rule runs after the project page rule. `_field_refetches()` receives the actor. The module docstring describes the project page in the field rule.
  - `api/src/pm/live/project_affected.py`: `_whole_state()` excludes the mark kind.
  - `api/src/pm/live/outbox.py`: `PAYLOAD_KEYS` of `access.changed` gains `contributors_only`.
  - `api/src/pm/live/topics.py`: the `fields_seen` comment names project pages and mark changes.
- Tests: new `api/tests/test_contributors_only_purge.py` (22 tests) and `api/tests/test_contributors_only_examination.py` (37 tests, one examination held with an `asyncio.Event`).
- Docs: the spec, the test plan, the changelog fragment, the log and this draft.

## Tests

- [x] AC1: A mark change of a project or risk/issue field sends `view.refetch` to each open viewer project page that showed the field. This applies to organisation project fields, organisation risk/issue fields and project custom risk/issue fields. A page that never showed it, a viewer connection without a project page and a page opened after the change get nothing.
- [x] AC2: A mark change of a task field writes `access.changed` with `kind` only. It sends nothing to project pages, task pages or project boards.
- [x] AC3: Every mark change increments the disclosure revision by one. The row names the field of a project or risk/issue field. An edit that names the current mark value changes nothing. A Contributor or administrator project page gets nothing for a mark change.
- [x] AC4: A retirement of an organisation project field or an organisation risk/issue field refetches the open project page. It sends nothing to a task page, a project board or a team board.
- [x] AC5: After the refetch, the project read of the viewer holds no value of the marked field. The administrator read still holds it.
- [x] AC6: A viewer page gets no frame for a change of a field that the viewer cannot read. This applies to every kind of `FIELD_KINDS`. A retirement and a restore of a marked field still refetch a Contributor page.
- [x] AC7: Two changes in one examination that both select a page give one refetch request and one frame. This applies to a downgrade with a mark change, a transfer with a retirement, and a mark set and cleared.
- [x] AC8: Take every ordered pair of retire, restore, mark and unmark on one field in one examination. A viewer page gets one refetch exactly when a step changed what the page shows. An unmarked field retired and then marked gives one refetch. A retirement and a restore of an unmarked field each refetch the viewer page.

AT cases: AT-107.31 (`test_at107_project_field_mark_refetches_viewer_page` and the two risk/issue tests), AT-107.32 API part (`test_at107_32_refetch_holds_no_marked_value`), AT-107.34 (`test_at107_34_viewer_without_page_gets_nothing`), AT-107.35 (`test_task_field_mark_names_no_field_and_sends_nothing`). Round 2: `test_marked_field_retire_restore_spares_viewer`, `test_every_kind_spares_unreadable_field`, `test_downgrade_and_mark_in_one_examination_give_one_frame`, `test_transfer_and_retirement_in_one_examination_give_one_frame` and `test_mark_set_and_cleared_in_one_examination_give_one_frame`. Round 3: `test_retire_then_mark_in_one_examination_give_one_frame`, `test_every_pair_in_one_examination` (32 cases) and `test_unmarked_field_retire_restore_refetches_viewer`. Round 4: `test_access_changed_payload_keys_pinned` and `test_retire_restore_payload_holds_mark`. The test plan maps each test.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Data exposure: an open viewer page now refetches, and the refetch removes the "Contributors only" value. A viewer gets no frame for a change of a field that the viewer cannot read. The control frame holds `type` and `sub` only. The field ID stays in the internal outbox row.
- No new dependency. No subscribe check or read filter changes.

## Items for the approver

- Spec 147 section f says that `views_affected()` finds the project pages that showed the field. It does not name the role. This packet sends the control to Portfolio viewer pages only, under AC-29 rule 2 (C): "Connections without an affected view receive nothing."
- A clear of the mark also refetches the viewer page. The viewer then gets the field after the refetch (spec 147 edge case).
- A retirement or restore of a project or risk/issue field now refetches the open project pages for every role. It no longer refetches task pages or boards.
- The spec edge case "an owner transfer and a mark change" cannot select one page twice. Both owners are Contributors. The packet spec uses a downgrade with a mark change, and a transfer with a retirement.
- The `access.changed` payload of a retirement or a restore gains `contributors_only`, the mark at the change. A row written before this change counts as unmarked, so the view refetches.
- `pm.live.project_affected` changes outside the four I4-16a items. Without it, the named test of spec 147 ("a task field mark change sends nothing") fails on main.

## Not in this PR (Follow-ups)

- A non-owner Contributor downgraded to Portfolio viewer keeps an open project page with "Contributors only" values (AC-29). `project_pages_affected()` reacts to manager changes only. Spec 147 maps the AC-29 "role downgrade" part to I4-10 (packet 165), which covers the RAG history and the grant list only. No build packet names these values yet.

- `_whole_state()` in `pm.live.team_affected` treats the task field mark change as a whole-state change. From the code, every open team board then gets `view.refetch` (AC-29 rule 2). A later packet can apply the same exclusion.
- The mark change of a retired project or risk/issue field now has `kind` only too. So the team board rule also refetches every team board for it.
- `field.promoted` also has `kind` only. The team board rule and the project page rule treat it as a whole-state change.
- The client purge in every tab, the admin field screens and the project page and risk form field screens (I4-16b, AT-107.32 WEB part, AT-107.33).
- Round 2 review: two changes in one examination reach the client as one frame through the out queue merge as well. The tests count the refetch requests.
- Spec 147 section "Current state" says that a `contributors_only` change names no field. A later docs packet can update it.

## Review

- Round 2 (approved with nits), all fixed:
  - A retirement or restore of a marked field refetched a viewer project page. `_affects()` now skips it. A mark change of a retired field names no field.
  - The `access.py` docstring now describes project pages in the field rule.
  - Tests for the two spec edge cases, with the watcher held. A revert of the rule order or of the dedupe fails them.
  - `test_at107_34_viewer_without_page_gets_nothing` also holds a Contributor task page and board, and the denied viewer subscribes.
- Round 3 (approved with nits), all fixed:
  - A field retired and then marked while retired left the value on a viewer page. The retirement now carries the mark at the change (option b). The log has the pair table.
  - A positive viewer case for the retirement and restore of an unmarked field.
  - The Contributor downgrade gap is a follow-up.
  - The `fields_seen` comment names project pages.
  - One commit.
- Round 4 (approved with nits), all fixed:
  - Tests pin the `access.changed` key set and the full retirement and restore payload. The log lists every changed payload with its test.
  - Four negative tests wait for the examination and read the refetch calls.
  - `Named` is a `NamedTuple`. No behaviour changes.

## Checks

Round 4, after the last code change:

- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: passed. 6500 pytest tests passed and 2217 Vitest tests passed. The build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. Bandit, pip-audit and both npm audits found no problem.
- `UV_NO_SYNC=1 make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, run on its own: 162 tests passed and 1 test failed.
  - The failure: `at108-two-tabs.spec.ts:46`, at the step "B signs in in tab one". The "Sign in" link did not show within the 240-second test timeout.
  - The same test, run alone: passed.
  - Rounds 1 to 3 showed the sign-in of the second user fail in other AT-108 tests, a different test each run. This packet changes no web, sign-in or session code. We recommend a separate look at this sign-in flake.
- `.github/scripts/validate_pr.py` with a fake event (base origin/main, head HEAD): passed.
