# Packet 106: DEC-54, Increment 2 close-out deferrals

## 2026-12-24: numbering, wording, follow-ups and scope

- DEC-54 is the next free number. Section 5.33 follows section 5.32 (DEC-53).
- The register gives the answer in the option words of section 8.3, as DEC-50 did for section 8.
- DEC-54.1 has its own "Deferrals (DEC-54)" table, as DEC-50 did. The DEC-50.7 row stays unchanged. DEC-54.1 applies option B of DEC-50.7 and does not change it.
- Impact field: the brief says "the FND-01 search of an `RI-` term is not shown in Increment 2". The search part passes in Increment 2 (06, AT-137 result note). The record therefore says that the search is not shown with a risk/issue record present.
- 06 and the catalogue: no note. The DEC-50.10 and DEC-50.17 deferrals added none, and DEC-50.13 keeps the catalogue unchanged.
- The 06 AT-137 result note of 2026-12-09 says that the search part of AT-137 passes. It predates the atomic catalogue. It stays unchanged, and the PR draft lists it for the approver.
- DEC-54.2 names `title`, `description` and `team_id`, as the brief and item 5 do. Spec 065, round 7, also refuses `project_id` with `custom_values`, after the authority check. That case is not part of AT-18.4.
- Code check: `update_task()` in `edit.py` and `test_text_and_link_in_one_update` on `main` give `422 link_with_detail_change` and commit nothing. Spec 065, round 3, and spec 077 state the same rule. No contradiction.
- Acceptance record: an answer line under items 4 and 5, as the item format of section 8.2 suggests. Section 10.2 gets one note after the table. The states in the table stay the states of the run on `66f6ed9`.
- Tests: the two doc tests pin the DEC-53 ranges and fail when the ranges move. They change to DEC-54, as packet 093 did for DEC-53. So this packet has a test plan.
