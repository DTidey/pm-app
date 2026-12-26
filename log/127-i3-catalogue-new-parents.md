# Packet 127: catalogue round for AT-140 to AT-145

## 2026-12-26: placement, derivation and evidence

- Placement: the cases go in section 8, which held the six items without a parent test. A new numbered section renumbers sections 8 to 14. DEC-55, the acceptance record and spec 115 cite those numbers.
- Section 8 keeps none of its old information table. Each item of that table is now a parent with cases, and the tests it named are evidence of the cases.
- Sources: each case uses only the parent text of 06, section 5.15, and the DEC text that the parent names. Named requirements give the setup only. For example, ON-03 gives the flag condition of AT-143 (DEC-55.2 says that AT-143 refers to ON-03).
- AT-140.2: "the current assignees" gives a case for a former assignee. It is a reading of the word "current", not a new rule. No test removes an assignee before a status change, so it is a gap.
- AT-140.5: a suspended assignee cannot read the task (AC-01), so the Increment 3 row bullet covers it. The Portfolio viewer parameter of the same test is not cited. A viewer can read some tasks, so that parameter does not prove "cannot read".
- AT-140.6: the inbox row is the screen form of "notifies". The parent states no label words, so the outcome names only the row and its link.
- AT-141: "for every role" gives a case for each closed project state and each role that can run a bulk team change. The roles are the administrator and a Contributor. Three of the six cases are gaps. The bulk tests use Completed projects only.
- AT-141 gives no screen case. Its bullets state data outcomes only. The bulk screens have tests on main, for example `web/src/BoardSelect.test.tsx`.
- AT-142: the four conditions of DEC-53.1 are a sufficient condition. The cases for a Done task and an archived task come from DEC-41.1, "a task that is not Done and not archived". DEC-53.1 condition 1, "Its responsible team is the team", gives AT-142.18: an open task of another team does not block the retirement. No test on main asserts it alone, so it is a gap.
- AT-142.9: "or finishes them" gives a retirement after a move to Done. No test does this through the move route.
- AT-143: the cases for an eligible assignee and a Done task check that the flag follows the ON-03 condition, not only that it appears. The Portfolio viewer assignee of the same test counts by the P eligibility sentence of ON-02, so it gives no C case (open item 36).
- AT-143.13: the Vitest title says "read-only". The test checks the rows and that no transfer button exists, but no other change control. It is a partial gap.
- AT-144: the Playwright test runs on the Platform team board, so its steps support the team board cases only.
- AT-145: AT-56.1 to AT-56.6 test the same DEC-52.11 form. AT-145 repeats the cases that its own bullets state and cites the same tests. A value saved from "More fields" is AT-56.6. AT-145 does not state it.
- Evidence commit: the new cases cite `9a86c0d`. The check script reads each cited test at that commit. A run with `COMMIT = "9a86c0d"` for every case also gives 0 problems, so the older citations still exist on main.
- Packets 120 to 123 closed gaps of other parents, but the catalogue still lists them as gaps. Their update is not in the scope of this packet.

## 2026-12-26: review round 2, one outcome per case and evidence grading

- The review found outcomes with two or more checks. A scan of all new outcomes flagged "and", "but", "also", a comma between clauses or a second sentence.
- Splits (old ID -> IDs): AT-140.1 -> AT-140.1, AT-140.7. AT-142.15 -> AT-142.15, AT-142.17. AT-143.6 -> AT-143.6, AT-143.14. AT-143.8 -> AT-143.8, AT-143.15. AT-143.9 -> AT-143.9, AT-143.16. AT-144.5 -> AT-144.5, AT-144.8, AT-144.9. AT-144.6 -> AT-144.6, AT-144.10, AT-144.11, AT-144.12. AT-144.7 -> AT-144.7, AT-144.13. AT-145.5 -> AT-145.5, AT-145.11. AT-145.6 -> AT-145.6, AT-145.12. AT-145.7 -> AT-145.7, AT-145.13.
- Rewordings without a split: AT-140.6 names only the link of the inbox row. AT-141.6 to AT-141.11 name only the item reason `denied`. AT-142.10 names only the absent Old pilot task. AT-143.10 and AT-143.12 name both projects as one set. AT-145.4 names only the create request with no custom value. The creation stays in AT-145.3.
- AT-140.1 was allowed by section 2.2, because both actors get the same outcome. It is split anyway, so each case has one recipient.
- AT-144.6 keeps a list: the key set of the history state. One assertion of the test checks the whole set, so it is one fact.
- AT-144.6 and AT-145.4 lose their Playwright evidence. The Playwright test checks neither the key set nor the request body.
- Evidence grading: each cited test was read again against the one outcome of its case. AT-141.1 checks the activity details and the notification of Y. AT-141.3 checks the activity action and the notification count. Neither reads the stored assignees, so both are partial gaps. Every other cited test asserts its outcome.
- AT-143.9 now names the filter value "Needs an active assignee", the label of the option `needs_active` in `web/src/boardFilters.ts`.
- AT-140.1 notes that the owner is also the actor, and that open item 33 (D1) covers the actor. The case states no outcome for the actor.
- New totals: 77 cases in section 8 (65 with a test on main, 12 gaps). The catalogue has 625 cases.

## 2026-12-26: review round 3, outcomes only from the parent and its DEC

- The review found outcomes that named an implementation detail. Each outcome of the 77 cases was read again against the parent bullet or DEC sentence that states it.
- AT-140.1 and AT-140.7: "gets one status notification" becomes "gets a status notification". DEC-42.3 says "notifies" and states no count.
- AT-140.6: "The inbox row of the status notification links to the task" becomes "The inbox lists the status notification". The Vitest test asserts the status row in the list, so the evidence stays.
- AT-141.6 to AT-141.11: "refuses the change of the task with the item reason `denied`" becomes "refuses the team change of the task". The item reason is a wire detail. DEC-53.1 says "LIF-03 refuses". Each cited test asserts the refusal.
- AT-142.17: "The stored task row does not change" becomes "The retirement does not change the task", the words of DEC-53.1.
- AT-143.6 and AT-143.14: the screen label "Needs an active assignee" moves to the setup. The outcomes name the `needs_active_assignee` flag of DEC-52.9.
- AT-143.16: removed. Its outcome, the request parameter `assignment=needs_active`, is a wire detail. AT-143.9 already states the parent outcome, the board with only the flagged card. It was the last case of AT-143, so no ID changes. The catalogue has no convention for a withdrawn ID.
- AT-144.6: "The keys of the history state are the board ID, the query and the random position key" becomes "The history state holds no name or field value" (AC-29 rule 10). The key-set assertion of the Vitest test proves it. AT-144.11 keeps the title, so the two cases do not overlap. AT-144.10 and AT-144.12 check the offset and the count. DEC-52.15 puts them in the memory store, not the history state.
- AT-145.4: "The create request holds no custom value" becomes "The system creates the task", on the screen with the KX-06 inputs only (DEC-52.11, quick creation). The Playwright test is evidence again, because it creates a task that way. AT-145.3 is the API case.
- AT-145.5 and AT-145.6: "refuses the create with `422`" becomes "refuses the create". The status code is a wire detail.
- AT-145.7: the quoted error text becomes "an error for the missing Project or Operational choice".
- AT-145.13: "The form sends no create request" becomes "The form does not create the task".
- AT-142.18: new. DEC-53.1 condition 1 gives it. `test_other_team_closed_project` keeps an open Data task, so it does not assert this outcome alone. It is a gap.
- Open item 34 and D2 now say that AT-141.6 to AT-141.11 assume the administrator and the Contributor. A DEC answer to D2 can change the set.
- Unchanged after the check: the outcomes that the parent text states in its own words, for example `409 team_has_outstanding_work` (DEC-41.1) and the `needs_active_assignee` flag (DEC-52.9). The concrete numbers of AT-144.1 and AT-144.3 come from their setup.
- New totals: 77 cases in section 8 (64 with a test on main, 13 gaps). The catalogue has 625 cases.

## 2026-12-26: review round 4, sources and P grading

- AT-140.3 to AT-140.5: "cannot read the task" is an inference from C rules that AT-140 does not name. The Source cells now name them.
- AT-140.3 adds AC-03: a restricted project grants access to selected teams, so the departure from Platform removes the access.
- AT-140.4 adds AC-17: only members of the responsible team and administrators read an operational task.
- AT-140.5 replaces AC-01 with OPS-02. AC-01 is the admission and role rule. OPS-02 and the C part of AT-24 say that a suspended user cannot use a session for protected requests. AC-17 does not apply, because the task is a project task.
- AT-143: the eligibility of a stored assignee comes from the "Eligibility means ..." sentence of ON-02. That sentence is in a P part, and `api/tests/test_needs_active_assignee.py` calls it P. TK-03.P (C) states the eligibility of a new assignee only.
- AT-143.1, AT-143.3, AT-143.5, AT-143.7, AT-143.8 and AT-143.15 depend on whether a stored assignee is eligible. They are now P, with ON-02 as a source. This keeps them in line with D4. AT-143.5 stays as a P case, not removed, because the catalogue has P cases and removal renumbers nine later cases.
- AT-143.2 and AT-143.4 do not depend on eligibility (no assignee, a Done task). The screen cases AT-143.6, AT-143.9 and AT-143.14 use stubbed flags. They stay C.
- AT-143.10 and AT-143.11 stay C. The C part of ON-02 (DEC-52.9) names projects owned by suspended or role-ineligible people. AC-04 (C) names the enabled Contributor or administrator owner.
- D4 and open item 36 now list the six P cases. The recommendation changes to A: a DEC that makes the eligibility sentence C. Then the six cases become C, and a viewer case follows.
- The other Source cells of AT-140 to AT-145 were compared with the rules that their setup and outcome use. No other source was missing.
- AT-143.9: the Vitest test mocks the filtered answer. The evidence cell says so and points to AT-143.7 for the server filter.
- Section 11: AT-142.18 now follows AT-142.9, in numeric ID order.
- Full `make test` on the round 4 tree (`2a49561`): pass. pytest 5440 passed, Vitest 1571 passed in 80 files, and the web build and the no-eval check pass. After it, only the PR draft and this log changed.

## 2026-12-26: review round 5, parent labels, AT-144 and the gaps

- Earlier entries of this log use the case IDs from before round 5.
- Parent labels: AT-143 has C and P cases, so section 8 and table 9.1 label it C / P, as AT-10 and AT-29 are. The spec uses the same label. The other five parents have C cases only and keep C.
- AT-144.10 ("The history state holds no scroll offset") and AT-144.12 ("The history state holds no loaded count") are removed. AT-144 says that the history state keeps only its C content. AC-29 rule 10 names names, titles, field values and other record content. An offset and a count are a reading through DEC-52.15. AT-144.6 covers names and field values.
- Renumbering: AT-144.11 (no task title) becomes AT-144.10. AT-144.13 (no scroll to the stored offset after a reload) becomes AT-144.11. No file outside this packet cites AT-144 cases.
- The other outcomes were checked again. Each is a statement of the parent text or of a DEC that the parent names. The setups of AT-140.3 to AT-140.5 use AC-03, AC-17 and OPS-02 to make "cannot read", but their outcomes are the parent text.
- AT-141.3: `e2e/tests/bulk-selection.spec.ts` "BK-01, BK-02, DEC-52.6, ON-03: select mode on the project board removes a person" gives two tasks `contributor` as the only assignee. It removes that person in bulk with no person to add. Each card read after the write shows "Unassigned". The card is a server read, so it proves that X is no longer an assignee. AT-141.3 cites it and leaves section 11.
- Gap recheck on HEAD in `api/tests`, `web/src` and `e2e/tests`:
  - AT-140.2: no test removes an assignee before a status change. Still a gap.
  - AT-141.1: the bulk-selection Playwright test removes only. `web/src/BoardSelect.test.tsx` stubs the replacement. Still a partial gap.
  - AT-141.2 and AT-141.4: no test has a third assignee before the batch. Still gaps.
  - AT-141.7, AT-141.9 and AT-141.10: no bulk team change of a Cancelled project task, and no Contributor bulk team change of a Completed project task. Still gaps.
  - AT-142.4: no outstanding-tasks read with a Planned project task. Still a gap.
  - AT-142.9: `api/tests/test_team_writes_api.py::test_retire_with_outstanding_work` archives the task with SQL, not a move to Done. Still a gap.
  - AT-142.18: `test_retire_team` retires Platform with no open task of another team in the setup. Still a gap.
  - AT-143.13: still a partial gap, as in round 2.
  - AT-145.8: no test names the writable fields of the create form. Still a gap.
- New totals: 75 cases in section 8 (69 C, 6 P, 63 with a test on main, 12 gaps). The catalogue has 623 cases.
- Full `make test` on the round 5 tree (`060e7bd`): pass. pytest 5440 passed, Vitest 1571 passed in 80 files, and the web build and the no-eval check pass. After it, only the PR draft and this log changed.
