# Packet 120: Increment 3 Gap tests, part A (API and access)

## 2026-12-25: the denial answers of AT-71

- AT-71.6: a non-owner Contributor who reads Intranet refresh restores a retired field. The answer is 404, not the 403 of AT-71.5 for an active field.
- Spec 065, section f, says that the field list shows retired definitions only to the defining authority (P, 01 section 6.2). The field service treats a retired field of another authority as unknown.
- The test therefore compares the answer with a restore of an unknown field ID. Both are 404 with the same body. The case asks only for a denial.
- AT-71.8: the former owner, now a Portfolio viewer, also gets the unknown-field answer. AT-71.10: the suspended owner gets 401, because the session ends. The existing `test_at71_former_owner_denied` accepts the same answers.
- The approver confirms that these answers are a denial in the sense of AC-24.

## 2026-12-25: AT-106.21 to AT-106.24 with an SQL owner transfer

- Q3 answer A (David, 2026-12-25): a test-only packet adds the owner transfer scenario with SQL. No DEC records the answer yet.
- The tests reuse `_revoke`, `_revoke_first` and `_transfer_result` of `test_project_link_access.py`, and `_hold_after` and `_ordered` of `test_task_team_access.py`.
- Private budget has no grant, so the owner reads it only as its owner. The test asserts the zero grant count first.
- Transfer first: the bulk write gets `422 bulk_rejected` with `not_found` for each of the three items, as for the grant removal (AT-106.13). Only the transfer increments the revision.
- Write first: the team change commits, and the transfer commits after it. The next request runs as a preview and as a write with the current revisions. Both get the same `not_found` items.

## 2026-12-25: AT-11.5 and open item 32

- The test reads the project list for three readers. It also reads the project detail, the project board total and the team board total.
- So it proves the single count whichever total 06 means.

## 2026-12-25: AT-38.14, AT-38.15 and open item 27

- `test_viewer_team_exposure.py` said that `test_comments_api.py` proves a 404 for a viewer on the comment edit, hide and unhide routes. That file proves only the add.
- The new tests compare a known comment ID with an unknown one. The unhide case runs on a comment that an administrator hid, so a wrong unhide has a visible effect.
- The comment in `test_viewer_team_exposure.py` now names both files.

## 2026-12-25: AT-72.10, search with a field key

- Search refuses every `cf.` filter and every `cf.` sort with a 422 validation answer (packet 097). The answer echoes the parameter name, which holds the key that the client sent.
- The test replaces the sent key in each body and compares the two bodies. No label, help text or option appears.

## 2026-12-25: AT-82.3 and AT-82.4, the source project in the activity

- A probe showed that the removal entry and the project change entry give a null source project to a reader of Research pipeline only.
- The test asserts this as an adversarial check of AC-22. The catalogue case asks only for the field values and labels.

## 2026-12-25: the two Vitest timeouts in `make test`

- `make test` ran at the same time as `make e2e-dev` and other packets. The host load was 20 on 6 cores.
- `AdminFields.test.tsx` (AT-59, 101st option) timed out once and passes alone.
- `eslint-config.test.mjs` runs ESLint over the whole web source with a 5-second limit. It took between 5.1 and 6.5 seconds in each run under this load.
- This packet changes no web file, and the brief excludes changes outside its tests. The PR lists both results. A CI run on an idle runner decides them.

## 2026-12-25: review fixes, the readable path of AT-72

- The review found that AT-72.11 passed trivially. The only card with a value of the field was in Private budget, which the Contributor cannot read.
- A readable card cannot get a value of a Private budget field through the API. AC-25 rule 17 refuses the key, and CF-17 removes the values on a move.
- The shared AT-72 setup therefore writes a value of the field on a Research pipeline card with SQL. The title and the description of the card hold none of the hidden words.
- Effects:
  - AT-72.11: a search that matched a label, a help text or an option finds this card. The test also reads the card detail.
  - AT-72.9: a filter by the key that worked drops "Open card" from the page.
  - AT-72.5: the plain field list holds no project field for any user. The test now also reads the lists of Intranet refresh and Research pipeline.
- The other hidden-data assertions of the four new files already use data on a path that the actor can otherwise read. The PR report lists each one.
