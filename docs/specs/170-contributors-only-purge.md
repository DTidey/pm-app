# Refetch project views on a "Contributors only" change

**Spec file:** `docs/specs/170-contributors-only-purge.md`  
**Spec slug:** contributors-only-purge  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2027-01-01

## Problem statement

- Packet 168 (I4-15b) adds custom values on projects and risks/issues. A Portfolio viewer reads them, except "Contributors only" fields (AC-25 rule 10).
- An administrator can mark a field "Contributors only" while a viewer has the project page open. The open page then holds a value that the viewer can no longer read.
- On main, the mark change names no field. `pm.live.field_affected` knows task pages and boards only. So the viewer page gets no `view.refetch` from the field rule.
- On main, the project page rule of packet 165 treats the mark change of a task field as a whole-state change. So every open project page gets `view.refetch`, also for a task field. AC-25 rule 8 and AC-29 rule 2 forbid this.
- This packet is build packet I4-16a of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-25 rule 8 | C | 03-access-control | A task field mark names no field and sends no purge control |
| AC-25 rule 10 | C | 03-access-control | The refetch after the mark change returns no value of the field to a viewer |
| AC-25 rule 20 | C | 03-access-control | Every mark change increments the disclosure revision |
| AC-29 rule 2 | C | 03-access-control | A purge control goes only to an affected open view. Other connections receive nothing |
| AC-27 rules 6 and 14 | C | 03-access-control | The control names only the view. It holds no field key and no revision |
| ADR-0009, DEC-52.14 | C | docs/adr, 07-decision-register | The outbox and examination path of the live hub |
| DEC-62.18 | C | 07-decision-register | Builds I4-16a as spec 147 designs it |
| AT-107 (viewer project page repeat) | C | 06-delivery-and-acceptance | The I4-16a child cases AT-107.31, AT-107.32 (API part), AT-107.34 and AT-107.35 |

## Scope

In scope:

- `_bump()` in `api/src/pm/modules/fields/service.py` names the field in `field.contributors_only_changed` for a project or risk/issue field.
- `FIELD_KINDS` in `api/src/pm/live/field_affected.py` gains `field.contributors_only_changed`.
- `_shows()` gains a `TopicKind.PROJECT` branch. `_Field` gains the record type.
- `pm.live.access` examines open project pages with the field rule.
- `pm.live.project_affected` stops treating the task field mark change as a whole-state change.

Out of scope:

- The admin field screens, the project page and risk form field screens, and the client purge in every tab (I4-16b, AT-107.33).
- The LIF-03 suite (I4-12c), the I4-17 measurement and the CI shards of packet 169.
- Any migration, dependency, requirement document, ARCHITECTURE.md, ADR or spec 147 edit.

## Assumptions

- The risk/issue register and the risk/issue detail are parts of the project page. They use the `project:{project_id}` subscription. No separate risk/issue topic exists.
- The web project page already acts on `view.refetch` (`web/src/useLiveProject.ts:116`). This packet changes no web code.

## Proposed behavior / API

### Public interface

- No route changes. No live frame type changes.
- The internal `access.changed` row of a mark change on an active project or risk/issue field holds `kind`, `field_id` and `show_on_cards`. `show_on_cards` is always false for these fields. `PAYLOAD_KEYS` already lists both keys (packet 100).
- The row of a retirement or a restore also holds `contributors_only`, the mark at the change. `PAYLOAD_KEYS` of `access.changed` gains this key.
- The row of a task field mark change holds `kind` only, as on main.
- The row of a mark change on a retired field holds `kind` only. No view shows a retired field.

### Rules

- New (I4-16a): a project page shows these fields:
  - the organisation project fields
  - the organisation risk/issue fields
  - the project custom fields on the risks/issues of its project.
- New (I4-16a): a task page and a board show task fields only. An organisation project or risk/issue field never affects them.
- New (I4-16a, AC-29 rule 2): a mark change of a project or risk/issue field affects an open project page that showed the field. The user of the page must be a Portfolio viewer.
- New (AC-29 rule 2, C): a Contributor or an administrator reads the field with or without the mark. Their open project page is not affected, so it receives nothing.
  - Spec 147 section f says that "`views_affected()` then finds the project pages and risk/issue views that showed the field". It does not name the role. This packet applies the C text of AC-29 rule 2: "Connections without an affected view receive nothing."
- New: a clear of the mark also refetches the viewer page. The viewer then gets the field after the refetch (spec 147 edge case).
- New (consequence of the `TopicKind.PROJECT` branch): a retirement or a restore of a project or risk/issue field refetches the open project pages with the field.
- New (AC-25 rule 6, AC-27 rule 9): a Portfolio viewer never read a "Contributors only" field. A retirement or a restore of a marked field therefore sends nothing to a viewer page. Contributor and administrator pages still get the frame.
  - The mark comes from the payload, that is the mark at the change. The mark at the examination is not used. A field retired and then marked while retired must still refetch the viewer page.
  - So each change affects a viewer page exactly when that change alters what the page shows. A retirement or a restore does when the field was not marked. A mark change does when the field was active.
  - A task page and a board are Contributor views only (AC-02). Their behaviour does not change.
- New (AC-25 rule 8, AC-29 rule 2): for the project page rule of packet 165, a task field mark does not change the manager status. The rule no longer refetches every project page.
- New: the field rule runs after the project page rule in the examination. The examination asks for one refetch of a page that both rules select.
  - The out queue also merges an identical pending refetch (`_merge()` in `pm.live.outqueue`). So the client gets one frame in any case.

## Acceptance criteria

- AC1: A mark change of a project or risk/issue field sends `view.refetch` to each open viewer project page that showed the field. This applies to organisation project fields, organisation risk/issue fields and project custom risk/issue fields. A page that never showed it, a viewer connection without a project page and a page opened after the change get nothing.
- AC2: A mark change of a task field writes `access.changed` with `kind` only. It sends nothing to project pages, task pages or project boards.
- AC3: Every mark change increments the disclosure revision by one. The row names the field of a project or risk/issue field. An edit that names the current mark value changes nothing. A Contributor or administrator project page gets nothing for a mark change.
- AC4: A retirement of an organisation project field or an organisation risk/issue field refetches the open project page. It sends nothing to a task page, a project board or a team board.
- AC5: After the refetch, the project read of the viewer holds no value of the marked field. The administrator read still holds it.
- AC6: A viewer page gets no frame for a change of a field that the viewer cannot read. This applies to every kind of `FIELD_KINDS`. A retirement and a restore of a marked field still refetch a Contributor page.
- AC7: Two changes in one examination that both select a page give one refetch request and one frame. This applies to a downgrade with a mark change, a transfer with a retirement, and a mark set and cleared.
- AC8: Take every ordered pair of retire, restore, mark and unmark on one field in one examination. A viewer page gets one refetch exactly when a step changed what the page shows. An unmarked field retired and then marked gives one refetch. A retirement and a restore of an unmarked field each refetch the viewer page.

## Security considerations

- Auth/authz impact: none. The subscribe checks and the read filters do not change.
- Input handling or injection risk: none. The examination reads the field row by ID.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The change closes a gap. An open viewer page now refetches, and the refetch removes the "Contributors only" value (AC-25 rule 10, AC-29 rule 2).
  - The control frame holds the `sub` only. It holds no field ID, key or revision (AC-27 rules 6 and 14). The field ID stays in the internal outbox row.
  - Contributor and administrator pages get no needless control, so the control discloses nothing about the mark to them.
  - A viewer page gets no frame for a retirement or a restore of a marked field.
  - It also gets no frame for a mark change of a retired field. So no frame tells a viewer that a hidden field changed (AC-25 rule 6).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that a task field mark names no field, and that the control frames hold `type` and `sub` only.

## Edge cases

- A mark set and cleared in the same examination. The viewer page gets one frame, and the refetch shows the field again.
- A downgrade of the owner to Portfolio viewer and a mark change in the same examination. The project page rule and the field rule both select the page. The page gets one frame.
- An owner transfer and a field retirement in the same examination. Both rules select the page of the former owner. The page gets one frame.
  - An owner transfer and a mark change alone never select the same page. Both owners are Contributors, so the mark change affects neither page.
- A project custom risk/issue field of another project. The viewer page of this project never showed it and gets nothing.

## Test guidance

- AC1 -> `test_at107_project_field_mark_refetches_viewer_page`, `test_at107_project_risk_field_mark_refetches_its_project_page`, `test_at107_organisation_risk_field_mark_refetches_every_page`, `test_other_project_risk_field_spares_the_page`, `test_at107_34_viewer_without_page_gets_nothing`, `test_mark_before_subscribe_sends_nothing`
- AC2 -> `test_task_field_mark_names_no_field_and_sends_nothing`, the packet 100 test `test_contributors_only_change_sends_no_control`
- AC3 -> `test_at107_project_field_mark_refetches_viewer_page`, `test_task_field_mark_names_no_field_and_sends_nothing`, `test_unchanged_mark_sends_nothing`, `test_administrator_page_gets_no_mark_control`
- AC4 -> `test_record_field_never_on_task_pages_or_boards`
- AC5 -> `test_at107_32_refetch_holds_no_marked_value`
- AC6 -> `test_marked_field_retire_restore_spares_viewer`, `test_every_kind_spares_unreadable_field`
- AC7 -> `test_downgrade_and_mark_in_one_examination_give_one_frame`, `test_transfer_and_retirement_in_one_examination_give_one_frame`, `test_mark_set_and_cleared_in_one_examination_give_one_frame`
- AC8 -> `test_retire_then_mark_in_one_examination_give_one_frame`, `test_every_pair_in_one_examination`, `test_unmarked_field_retire_restore_refetches_viewer`

## Decision log

- 2027-01-01: Contributor and administrator project pages get no control for a mark change. AC-29 rule 2 (C) decides it. Spec 147 does not name the role.
- 2027-01-01: The payload reuses `field_id` and `show_on_cards` of packet 100. Superseded in round 3: `PAYLOAD_KEYS` gains `contributors_only`.
- 2027-01-01: `project_affected` excludes the mark kind from the whole-state changes. Without it, the named test of spec 147 fails on main.
- 2027-01-01: The team board rule and the promotion kind keep their behaviour. The PR draft lists them as follow-ups.
- 2027-01-01 (round 2): a retirement or a restore of a marked field sends nothing to a viewer page. The mark change of a retired field names no field.
- 2027-01-01 (round 2): the spec edge case "an owner transfer and a mark change" changes. It is now a downgrade with a mark change, and a transfer with a retirement. A transfer and a mark change never select the same page.
- 2027-01-02 (round 3): a retirement and a restore carry the mark at the change. The mark at the examination missed a field retired and then marked while retired. Naming a retired field in the mark change was rejected: it refetches a page that never showed the field.

## Follow-ups

- A non-owner Contributor downgraded to Portfolio viewer keeps an open project page with "Contributors only" values (AC-29). `project_pages_affected()` reacts to manager changes only.
  - Spec 147 maps the AC-29 "role downgrade" part to I4-10 (packet 165). I4-10 covers the RAG history and the grant list only.
  - No build packet of spec 147 names these values. A later packet or a spec 147 revision must own it.
- The team board rule treats an `access.changed` row with `kind` only as a whole-state change. A task field mark and the mark of a retired field then refetch every open team board.
- `field.promoted` also has `kind` only. The team board rule and the project page rule treat it as a whole-state change.
