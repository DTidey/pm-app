# Packet 086: the field values API (I3-12)

## 2026-12-22: choices inside spec 065, sections d, f and i

- Activity scope rule: spec 065 asks to hide a project scope entry from before the last removal of its key. A move out of a project removes every key of that project that holds a value. So the latest move is at or after that removal. The reader hides project scope entries from before the latest move. This covers the spec rule in one SQL condition, with no per-key scan. It also hides an entry whose value was cleared before the move, which wrote no removal entry. Without it, a move back would show "changed from empty to X" with a pre-move value.
- One entry for each key scope: a body with organisation keys and project keys writes two entries. The scope is then a top-level detail, so the reader filters whole entries in SQL and the total and the cursor stay exact.
- Hidden entries are left out, not shown empty: spec 065 says that the page "loses the source project's values and their history".
- Removal entry: the reader shows the source project label only. The keys stay in the details for the audit trail, but a reader of the new project does not need them.
- Combined body: spec 065 round 7 places the `422 link_with_detail_change` of `project_id` with `custom_values` after the authority check. Packet 077 refuses `project_id` with the title, description or team from the body alone. I followed spec 065 for `custom_values`: the check runs after `_check()`. A denied reader therefore gets the missing-task answer.
- Lock order: ARCHITECTURE.md 4.5 (P, DEC-52.16) already places the definition rows between steps 2 and 3. The lock recorder of the tests gives a `field_definition` lock `FOR SHARE` the step 2.5. A definition write of packet 084 keeps step 5 (`FOR NO KEY UPDATE`).
- Move without a definition lock: the move holds `disclosure_revision` `FOR UPDATE`. A promotion needs it `FOR UPDATE` too, so a promotion cannot commit between the read of the source fields and the removal.
- Number value: CF-11 (C) allows 6 decimal places. The field setting `decimal_places` is display data (CF-04). A stricter check by the setting needs a decision, so the API checks the C limit only.
- Empty values: an empty string and an empty multi-select list are refused. Null is the one way to clear a key, so "absent means empty" has one form.
- Create activity: a create with values writes one `task.custom_values_changed` entry for each scope after `task.created`, with `before` null. AT-79 then shows the first values in the history.
- `log_details=False` keeps the detail keys that end in `_id` with a text or null value. The field definition audit now logs `field_id` and `project_id` and the action only (packet 084 Follow-up).
- Preview: spec 065 says that the move preview already states the removal (packet 043). Main does not. CF-17 (C) needs it, so the options get `removed_fields` and the form names the fields. `TaskProjectLink.tsx` gets four lines.
- Client purge: the `task.changed` frame carries only the change type, not the field names. Every `scope` change purges, also a team change. An extra purge only clears values until the next refetch.
- The purge does not raise the page purge generation of packet 030, so the user's own move keeps its answer and its notices. A write that started before a value purge shows no task from its answer and reloads instead.
- Playwright: the task page shows no field value before I3-15, so no browser case is possible here. I3-15 adds it.
- `custom_fields` and `removed_fields` are optional in the TypeScript types, so the fixtures of earlier packets stay valid. The server always sends them.
- Purge channel: the field purges use their own BroadcastChannel `pm-purge-fields`. On the shared `pm-purge` channel, the packet 077 tests found the field channel first. Spec 065 asks only for a channel other than `SESSION_CHANNEL`.

## 2026-12-22: round 2, the review of 0fbc64b

- Equality: `type(after) is type(before)` made `1` over a stored `1.0` a change. `same_value()` now compares numbers by value, never a boolean with a number, and multi-select lists as sets of option IDs. The option order of a multi-select has no meaning: the settings fix the display order. The stored value keeps its old form.
- Date: `date.fromisoformat()` accepts other ISO 8601 forms, for example `2027-W05-1`. An ASCII regular expression checks the exact form first.
- URL: `netloc` is not empty for `https://@`, so the check uses `hostname`. Whitespace and C0 and C1 control characters are refused anywhere in the value.
- Function length: the value plan and the CF-17 removal moved to `_final_changes()` in `edit.py`. `_update()` has 49 lines.
- Link body: a body with `project_id` now locks no definition. The request always ends in `422 link_with_detail_change`. Before, it locked the definitions after the projects but the refusal came later, which was harmless but needless. `test_combined_link_locks_no_definition` shows that no attempt takes a definition lock.
- Client write after a purge: the test drives `useTaskPage` directly, because the task page shows no field before I3-15.
