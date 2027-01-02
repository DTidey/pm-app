# Packet 170: "Contributors only" purge for project and risk/issue fields

## 2027-01-01: the web client needs no change

- `web/src/useLiveProject.ts:116` passes `refetch: lost` to the project subscription. `lost()` (line 95) purges the project data in every tab over the `pm-purge` channel, or reloads the page.
- The project page (`ProjectOverview.tsx:130`) and the board header (`Board.tsx:339`) both use this hook. The risk/issue register and detail are parts of the project page, with the same subscription.
- So I4-03 already acts on `view.refetch`. The client purge in every tab stays I4-16b.

## 2027-01-01: project pages join the field rule

- On main, `examine()` in `pm.live.access` sent a project page only to the project page rule of packet 165. A `continue` skipped the field rule.
- The page now joins the field rule too. The field rule uses `fields_seen`, and the project page rule uses `seen`. Both positions stay separate.
- The field rule now runs last. Its dedupe reads `result.refetches`, so a page that the project page rule selected gets no second frame. The project page rule has no dedupe of its own.
- `_field_refetches()` now receives the actor of each view. It passes `actor.is_contributor` into each case.

## 2027-01-01: only viewer pages for a mark change

- Spec 147 section f says that `views_affected()` finds the project pages that showed the field. It does not name the role.
- AC-29 rule 2 (C): "Connections without an affected view receive nothing." A Contributor and an administrator read "Contributors only" fields (`readable_fields()`, `actor.is_contributor`). Their page does not change, so it is not affected.
- `_affects()` returns False for a mark change when the user reads marked fields, or when the view is not a project page. A retirement or a restore still affects every role.
- A clear of the mark also refetches the viewer page. The payload does not say set or clear, and the restore rule of packet 100 refetches on a gain too.

## 2027-01-01: the task field mark refetched every project page on main

- The first run of `test_task_field_mark_names_no_field_and_sends_nothing` failed. The viewer page got `view.refetch`.
- Cause: `_whole_state()` in `pm.live.project_affected` (packet 165) treats a payload with `kind` only as a change of the whole access state. The task field mark payload has `kind` only (AC-25 rule 8). So every open project page got a control.
- Fix: `_whole_state()` excludes the mark kind. A field mark never changes the manager status.
- Left as is, with follow-ups in the PR draft:
  - `_whole_state()` in `pm.live.team_affected` (packet 081) has the same rule. From the code, a task field mark change refetches every open team board.
  - `field.promoted` also has `kind` only. Both rules treat it as a whole-state change.

## 2027-01-01: payload keys

- `_bump()` passes the field row for a project or risk/issue field. The payload then holds `field_id` and `show_on_cards`, as for a retirement. `show_on_cards` is always false for these record types (`_check_flags()`).
- `PAYLOAD_KEYS` already lists both keys (packet 100). Only the comment changes. No pinned payload test changes.

## 2027-01-01: record type in `_Field`

- On main, an organisation field showed on every task page and, when offered, on every board. That held for task fields only, because only task fields existed before I4-15a.
- `_shows()` now checks the record type first. A project page shows non-task fields of the organisation or of its project. A task page or a board shows task fields only.
- The `_scopes()` query loads task and board scopes only, so a project page needs no new query.

## 2027-01-01 (round 2): no frame for a field that a viewer cannot read

- The review found a new leak. A retirement or a restore of a field that was already "Contributors only" refetched a viewer's project page. Project pages were not in the field rule before this packet.
- Fix (superseded in round 3): `_Field` held `contributors_only` from the field row at the examination. `_affects()` returns False for a retirement or a restore of a marked field when the user does not read marked fields.
- The round 2 reasoning was that the row at the examination is enough. Round 3 shows that this is false. Refer to the round 3 entry.
  - A field marked and then retired: the mark change refetches, and the retirement is skipped. This case holds.
  - Correction: a field retired while unmarked and then marked while retired got no frame. The retirement was skipped, and the mark change of a retired field names no field.
- Task pages and boards: a Portfolio viewer cannot subscribe to them (AC-02). The subscribe answer is `not_found`, and `INBOX_USE` also refuses a viewer inbox. So a marked task field never reached a viewer there on main. The new skip needs `reads_marked` False, which a Contributor or an administrator never has. Their behaviour stays as on main. Packet 100 and spec 147 say nothing else about it.
- Generalising check over `FIELD_KINDS`:
  - `field.retired` and `field.restored`: covered by the new skip.
  - `field.contributors_only_changed` on a retired field: a viewer cannot read a retired field, but the mark change named it. `_bump()` now names the field only when it is active and not a task field. The row then holds `kind` only. The field rule ignores it, and `project_affected` excludes the mark kind.
  - A check on the state in `field_affected` is not safe. A field marked and then retired in one change list then gets no frame from either change. The check at the write has the state at the change.
  - Known effect: the team board rule treats a row with `kind` only as a whole-state change. This is the open follow-up for the task field mark. It now also covers the mark change of a retired project or risk/issue field.

## 2027-01-01 (round 2): one frame for two changes

- The out queue merges an identical pending `view.refetch` (`_merge()` in `pm.live.outqueue`, line 187). So two refetch requests of one page in one examination reach the client as one frame, with or without the dedupe in `_field_refetches()`.
- The first version of the new tests counted frames only. A revert of the rule order and a revert of the dedupe both left them green.
- The tests now also count the `LiveConnection.refetch()` calls. With either revert, the downgrade test and the transfer test fail. With the code of this packet, they pass.
- The spec edge case "an owner transfer and a mark change" cannot give two requests. Both owners are Contributors, so the mark change affects neither page. The tests use a downgrade with a mark change, and a transfer with a retirement. The spec edge cases now say so.
- The hold: `AccessWatcher.tick()` returns True without a read while an `asyncio.Event` is clear. The fail-closed deadline then stays confirmed. The watcher is not on `app.state`, so the test patches the class method.

## 2027-01-02 (round 3): the mark at the change, not at the examination

- The review found a purge miss. A viewer page showed an unmarked field. The field was retired, then marked while retired, in one examination. The viewer page got no `view.refetch` and kept the value.
  - The retirement was skipped, because the field row at the examination was marked.
  - The mark change named no field, because the field was retired at the change.
- The pair test found a second case of the round 2 code. A marked field was retired, then unmarked while retired. The retirement then refetched the viewer page for a field that it never showed.
- Two options:
  - (a) Name a retired field in the mark change. Rejected: a mark toggle of a field retired before the window then refetches a viewer page that never showed the field.
  - (b) Carry the mark at the change in the retirement and restore payload. Chosen.
- With (b), each change affects a viewer page exactly when that change alters what the page shows:
  - a retirement or a restore, when the field was not marked at the change
  - a mark or an unmark, when the field was active at the change.
- So a page that showed a value that it must no longer show always gets a refetch. A field that stays hidden gives nothing. The out queue and the dedupe give one frame.
- The payload key `contributors_only` joins `PAYLOAD_KEYS` of `access.changed`. No test pins that key set. A row without the key (written before this change) counts as unmarked, so the view refetches.
- `_Field` no longer holds the mark. The examination reads no mark from the field row.

### Pair table

- The test `test_every_pair_in_one_examination` runs every ordered pair of retire, restore, mark and unmark on one active field, in one held examination.
- A change to the current state (for example a restore of an active field) writes nothing.
- "Shown" starts unmarked. "Hidden" starts marked. "Refetch" means one refetch request and one frame.

| Pair | Shown | Hidden |
|---|---|---|
| retire, retire | refetch | nothing |
| retire, restore | refetch | nothing |
| retire, mark | refetch | nothing |
| retire, unmark | refetch | nothing |
| restore, retire | refetch | nothing |
| restore, restore | nothing | nothing |
| restore, mark | refetch | nothing |
| restore, unmark | nothing | refetch |
| mark, retire | refetch | nothing |
| mark, restore | refetch | nothing |
| mark, mark | refetch | nothing |
| mark, unmark | refetch | refetch |
| unmark, retire | refetch | refetch |
| unmark, restore | nothing | refetch |
| unmark, mark | refetch | refetch |
| unmark, unmark | nothing | refetch |

- Hidden rows with a refetch all unmark the active field. The viewer page then gains the field, as the spec 147 edge case states.
- A Shown row with a retirement and a restore also refetches once. The page refetches and shows the field again. The round 2 case of a mark set and cleared is the same.

## 2027-01-02 (round 3): a Contributor downgrade keeps marked values

- A non-owner Contributor downgraded to Portfolio viewer keeps an open project page with "Contributors only" values. `project_pages_affected()` reacts to manager changes only.
- Spec 147 line 834 maps the AC-29 "role downgrade" part to I4-10 (packet 165). The I4-10 row (line 788) and section d scope it to the RAG history and the grant list.
- No build packet of spec 147 names the "Contributors only" values after a role downgrade. The spec and the PR draft list it as a follow-up.

## 2027-01-02 (round 4): payload tests, positive controls and `Named`

- No test pinned the `access.changed` key set. `test_access_changed_payload_keys_pinned` now pins it exactly.
- `test_retire_restore_payload_holds_mark` reads the written row after each retirement and restore, for a marked and an unmarked field. It asserts the full payload.
- Four negative tests had no positive control. They now wait for the examination (`fields_seen`) and read the refetch calls. A new subscription alone starts no examination, so two tests first write a task field mark.
- `Named` is a `NamedTuple` with `field_id`, `on_cards`, `is_mark_change` and `marked_at_change`. The readers use the names. No behaviour changes.

### Payloads that this branch changes

- Only `access.changed` changes. `project.changed`, `column.changed`, `task.changed` and the other event types do not change.
- The kinds of `access.changed` whose payload changes, with the test that asserts the exact payload:

| Kind | Payload | Test |
|---|---|---|
| `field.contributors_only_changed`, active project or risk/issue field | `kind`, `field_id`, `show_on_cards` | `test_at107_project_field_mark_refetches_viewer_page` |
| `field.contributors_only_changed`, task field (as on main) | `kind` | `test_task_field_mark_names_no_field_and_sends_nothing` |
| `field.contributors_only_changed`, retired field | `kind` | `test_every_kind_spares_unreadable_field[field.contributors_only_changed]` |
| `field.retired` | `kind`, `field_id`, `show_on_cards`, `contributors_only` | `test_retire_restore_payload_holds_mark` |
| `field.restored` | `kind`, `field_id`, `show_on_cards`, `contributors_only` | `test_retire_restore_payload_holds_mark` |
