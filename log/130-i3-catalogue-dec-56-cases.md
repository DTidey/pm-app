# Packet 130: catalogue cases for DEC-56

## 2026-12-26: derivation and evidence

- Each new case comes from a DEC-56 bullet of 06, section 5.15, and the requirement that the bullet names. The new IDs follow the last ID of each parent.
- The evidence was read at `572d242`. The check script of test plan 130 reads each cited test at that commit.
- AT-140.8: `test_nt01_status_notifies_assignees_not_actor` asserts the notification rows of `admin` and `contributor` only. It also asserts an unread count of 0 for the owner, the actor and an assignee.
- AT-141, the limit: `test_bk01_hundred_ids` asserts the answer only (status and changed count), so the outcome is "The service accepts the batch".
- AT-141, the summary: the dialog title shows the action (`TITLES` in `web/src/BulkDialog.tsx`), but no test reads it. AT-141.23 is a gap.
- AT-141, the recheck: one case for each of the five named checks. "Destination eligibility" gives two cases, the team and the person. `test_bk02_denied_items` holds several denied items. Each case names one of them, as AT-141.11 of packet 127 does.
- AT-141, non-disclosing errors: DEC-56.2 does not state the meaning. The cases check only that the answer does not name the hidden task. The "same answer as a missing ID" rule is a P sentence of 01, section 6.3. Question E1.
- AT-141, the activity rule: `test_team_change_of_three_tasks` asserts the whole list of actions, so it proves one entry. `test_replacement_notifies_new_assignee` reads the last entry only, so AT-141.38 is a partial gap.
- AT-141, the roles: the access fixture does not make `admin` a member of Platform (`access_fixture.py`, `build_world()`). `test_retirement_checklist` therefore proves the administrator authority of AC-17 for a re-teaming to Platform (AT-141.42).
- AT-141.40 cites `test_at106_bulk_team_change_grant_removal` (`bulk`) as a partial gap. The write commits before a concurrent grant removal, so the setup is not the setup of the case.
- AC-15 gives no case. BK-01 has no bulk project-link change, and neither Increment 3 action changes the link.
- AT-141.6 to AT-141.11 keep their set. DEC-56.2 names the Contributor and the administrator who can view the task. The Portfolio viewer gets the AC-02 refusal (AT-141.46) before any lifecycle check.
- AT-143: DEC-56.4 says "a Portfolio viewer case". 06 has two Portfolio viewer bullets (assignee and owner), so each gives one case. The read part of the eligibility sentence was not a case before, because the sentence was P. AT-143.19 adds it, with `test_on03_card_flag_follows_project_access`.
- AT-143: only the basis cell of the six cases changes. Their source cells keep "ON-02, ON-03, DEC-52.9", because the brief allows only the basis change.
- AT-144.12: the test uses the project board only. DEC-56.5 names no board. Question E2.
