# Packet 094: person fields and the people search (I3-13)

## 2026-12-23: choices inside spec 065, section f

- Enabled user: the `user` table has one state flag, `suspended`. ARCHITECTURE.md 4.4 turns an Okta deactivation into a suspension. So "enabled" means `suspended` false, and "inactive" means suspended.
- Role: CF-08 and AC-26 rule 1 say "enabled users", with no role. AT-80 selects an ungranted Contributor. The picker therefore lists Portfolio viewers too. A person value grants nothing, so a viewer in a value reads nothing. This is an item for the approver.
- New selection: an ID that the stored value of the same key does not hold. AC-26 rule 6 keeps a stored inactive person. So a changed value can keep that person, and a reorder is no change. A suspended person who moves from one key to another key is a new selection on the second key and is refused.
- One refusal for an unknown and a suspended user: `field_value_not_valid` with the key and the label, as packet 086 refuses every other value. The answer names no user, so an editor cannot learn the state of a user from it.
- Canonical IDs: the server stores the lower-case hyphenated form. Only that form is accepted, in any case. Braces, URNs and IDs without hyphens are refused, so `uuid.UUID()` never widens the accepted forms.
- No lock: the enabled-user check reads the `user` rows without a lock. A suspension runs as an access change, with `disclosure_revision` `FOR UPDATE`. A value write holds the row `FOR SHARE`. The two transactions never overlap, so a read in the write sees the committed state. An extra `user` lock would add a lock path for no gain.
- `people` in the task detail: CF-16 (C) says that task detail shows the current name, and CF-08 (C) says that an inactive person shows as inactive. `value` stays the stored form, so `people` carries the display data. The readers of the task read the value already. The web purge clears `people` with `value`, so a move purge keeps no name.
- The people search names the field also for a new task. AC-26 rule 8 checks "edit authority for that field on that record". Without the field, the server cannot check that the field belongs to the project.
- New operational task: spec 065 names "the project and `record_type=task`". An operational task has no project. A team parameter is not in spec 065, so this packet offers no search for it. Follow-up for I3-15.
- Policy: a new action `field.people.read` with `PickerRecord`. For a task it uses the move rule, which is the task edit rule without a team change (AC-08, AC-17, LIF-03). For a new task it needs an enabled Contributor or administrator and a project that is open for task work. The team rule of a task create waits for the create itself.
- Missing-record answer: a viewer, an unreadable task or project, a wrong field and a denied authority all get `404`. The query shape errors are `422` before any read, so they disclose nothing.
- No total: AC-26 rule 2 forbids counts that disclose hidden details. The enabled-user count is not a project detail, but the picker does not need it, so the page leaves it out.
- Retired teams: only administrators read retired teams. The result holds the teams that are not retired, so every actor gets the same answer.
- Page size: fixed at 20 (ARCHITECTURE.md 5.2, P). There is no `limit` parameter.
- Name text: at most 200 characters, as the board text filter. A blank text is no filter. The match is `icontains` with `autoescape`, as the board title filter.
- Cursor: the packet 019 candidate pattern. The context names the field and the record. The anchor must be in the same filtered set, so a cursor of another text or a suspended anchor gets `400 invalid_cursor`.
- Fixture: `api/tests/person_support.py`. The e2e smoke test has no person case before I3-15, so the e2e seed and the small profile do not change.
- Activity: the entries keep the user IDs as stored. CF-16 lists cards, task detail, filters and sorting for names, not activity. Names in activity are a follow-up for I3-15.
- Packet 086 documents: its test plan names `test_person_values_not_available`, which this packet removes. The documents of packet 086 stay unchanged, because a packet does not edit another packet.
