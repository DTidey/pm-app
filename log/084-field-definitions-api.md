# Packet 084: the field definitions API (I3-11)

## 2026-12-22: choices inside spec 065, sections d, f, i and j

- Migration number: spec 065 lists `0013` for I3-11. Main ends at `0011` on base `bcb5feb`, so the `0005` rule gives `0012`. The content is exactly the `0013` row. David approved the migration inside this packet (PM-263 A). It was applied to test databases only.
- Activity actions: the check allows `task.custom_values_changed` and `task.custom_values_removed`, as the `0013` row says. `ActivityAction` does not get them yet, because the activity reader and its tests treat every member as a readable action. I3-12 adds them with their writers. The model check lists them as `RESERVED_ACTIONS`, so the metadata matches the database.
- Card field event: spec 065 says that a "show on cards" or card field change writes `column.changed` on the affected boards. The hub fans out `column.changed` only with a `task_id` (`api/src/pm/live/fanout.py`), and packet 081 changes `api/src/pm/live/` now. No board shows custom fields before I3-15. The statement is New, so P under DEC-52.16, and the spec moves it to I3-15. Follow-up for I3-15.
- `access.changed` payload: the `kind` only (`field.contributors_only_changed`, `field.retired`, `field.restored`, `field.promoted`). The access examination undoes only the scope, role, membership and team keys. Any other payload only closes unreadable subscriptions, which is the right effect of a field change.
- Tier from the body: a create with `project_id` is a project custom field, without it an organisation field. A separate `tier` key adds a contradictory case and no information.
- Reorder: a `PATCH` of `display_order`, as spec 065 section f lists. No separate reorder route. A new field goes to the end of its set, retired members included, so a restore keeps its place.
- Viewer list: a Portfolio viewer gets an empty list for a readable project, and `404` for an unreadable one. An empty list discloses nothing (AC-25 rule 10). A `403` gives the same information with a less useful client path.
- Retired reads: only the defining authority reads a retired definition, in the list and by ID. Another Contributor gets `404`, so a retirement never widens access (AC-25 rule 9, 01 section 6.2 P).
- Promotion on an archived project: blocked. A promotion changes the definition of a project custom field, and AC-24 rule 9 blocks definition changes on an archived project. Promotion of a retired field: `409 field_not_promotable`, because a retired organisation field cannot appear by promotion without a restore that checks the limit.
- Promotion race: an owner edit that reads the field before a promotion and locks it after gets `409 revision_conflict` with the organisation field. The project of the field changed between the first read and the row lock.
- Key alphabet: the examples of ARCHITECTURE.md 5.2 (`f_7k2m9q`, `f_x81bc4`, `f_c0ffe1`) hold the digits 0, 1, 8 and 9. RFC 4648 base 32 has none of them. So the alphabet is Crockford base 32, without i, l, o and u.
- Key retry: the insert runs in a savepoint. A violation of `uq_field_definition_key` rolls back to it and retries with a new key, at most 5 times. Any other integrity error goes up.
- Lock recorder: the foreign key lock of the insert belongs to the savepoint subtransaction. `pgrowlocks` does not map it to the backend, so the create lock tests do not list the creator row. The lock is the last one of the create, at step 5.
- Audit details: definition attributes only (label, type, settings, flags, card keys). No value. `write_audit()` logs the same entry. The `log_details` keyword of spec 065 section d is for the CF-17 removal of I3-12.
- New values: the palette names, the unit label limit of 20, and display orders from 0 to 1,000,000. The PR lists them for the approver.

## 2026-12-22: review round 2 (Claude review of `6b97b16`)

- Findings: two audit rows had no test, and the audit task filter had no behaviour test. The reorder, the archived project refusals and the edit of a retired field had no test. The settings edit replaced the whole object. The full check run was incomplete. Seven sentences were over 25 words.
- Settings edit: two choices. Merge the named keys, or document a whole-object replacement. The merge is the smaller change and keeps the rule "only the named attributes change". The `options` list stays one key, because an omitted option means a removal (CF-10).
- Defect found by the new archived test: the read rule of a retired field used the change rule, which includes the archive check. On an archived project, even an administrator then got `404` for a retired field. The defining authority is a rule of the person. `_field_authority()` now serves the read rule, and `_field_manage()` adds the archive check.
- Retired field edit: CF-09 says that labels can change at any time. The edit stays allowed for the defining authority. The spec now says so.
- The tests ran on the branch only. The branch does not merge `origin/main`.
