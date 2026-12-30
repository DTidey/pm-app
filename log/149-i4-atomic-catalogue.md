# Packet 149: the Increment 4 atomic catalogue

## 2026-12-30: parents, evidence and numbering

- Parents: the 41 rows of the 06 index that name 4, AT-137, AT-141 and AT-143 by DEC, and 6 regression parents. The regression parents come from the spec 147 acceptance mapping (AT-01, AT-15, AT-28, AT-37, AT-45 sentence 3) and from DEC-61.2 (AT-92). The index gives them no Increment 4 part, so they have their own section and count (Q1).
- Evidence: a case cites its build packet label. Packet 150 (I4-01) is now on main, and its cases still cite the I4-01 label. A case cites a test on main only where that test already proves the case. 15 cases do. The cell names the packet that reruns the test. No case is "Gap", because each label names the packet that adds the test.
- I4-19 owns the AT-92 regression cases. No build packet of spec 147 names AT-92.
- Numbering: each parent continues after its highest ID in the Increment 2 and Increment 3 catalogues. AT-95.14, AT-130.12 and AT-137.12 keep their IDs. AT-137.13 exists in Increment 2, so the next AT-137 case is AT-137.14.
- AT-120: one case for each allowed LIF-03 pair, three for each denied pair (refusal, unchanged data, missing control). Each case names one state of its column. The I4-12c suite repeats it for the other states of the column (open item 9). (Superseded in round 3: each case names every state of its column.)
- AT-121: the six D-06 rows against the project board, the team board and the two archived task lists. Also My tasks and search with two scopes, and the project list and page counts. The setup is the I4-17 fixture, because FIX-01 asks for every D-06 combination.
- PUB-01 to PUB-03 have no parent. AT-12 names PUB-01 as a source, so their cases are under AT-12 (Q3).
- AT-141: the parent text excludes bulk archive, but DEC-52.5, the Increment 3 catalogue and spec 147 map it there. The cases follow spec 147 (Q5).
- The note 8 proof of spec 147, section g, gives six cases under AT-91, one for each check of step 4. I4-04 owns them.
- The catalogue was written from compact case data with a throwaway script outside the repository. The script computes the IDs and the counts of section 11. The test plan check reads the Markdown only.

## 2026-12-30: review round 2

- Single outcomes: a detector flags each expected outcome with two joined clauses, for example ", and " or " and no ". It found 98 hits in the round 1 catalogue. Each refusal-and-unchanged pair and each two-element outcome is now two cases. 13 hits stay, and each is one observation with a list of nouns, for example the contents of one history entry. The test plan check lists them as reviewed.
- Numbering: the new IDs are not on main, so the split renumbers them. The generator maps each round 1 ID to its new IDs and rewrites the IDs in the prose. AT-95.14, AT-130.12, AT-137.12 and the earlier catalogue IDs do not change.
- AT-121: "Archived only" lists archived projects only, so an unarchived project has no list row. The case now reads the counts on the project page.
- C markers: a case is C only if its parent text, or a C rule for the parent, decides it. 13 access cases test a trigger that the parent does not name. They are now P with their spec 147 source, and Q9 asks for a DEC:
  - AT-24.12 and AT-24.13 (visibility change), C to P.
  - AT-88.16 and AT-88.17 (visibility change, owner transfer), C to P.
  - AT-106.52, AT-106.53 and AT-106.57 to AT-106.60 (restore first, and the grant removal pair of a restore), C to P. Round 1 IDs: AT-106.46, AT-106.47 and AT-106.50 to AT-106.53.
  - AT-107.36 to AT-107.38 (owner downgrade purge), C to P. Round 1 IDs: AT-107.35 to AT-107.37.
- The revocation-first restore cases stay C, because DEC-62.13 ties the restore to AC-28 rule 5 and AT-106.
- The other C cases cite their parent or a C rule that names the action. A sweep of the C cases with an access trigger in the setup or the action found no other change.
- Disclosure triggers: AC-25 rule 20 names grant removal, visibility change and the withdrawal and restore of published text. DEC-62.2 adds the risk/issue text correction. Seven new cases cover them under AT-12 (I4-05, I4-07) and AT-14 (I4-09b).
- AT-92.26 and AT-92.27 run the same tests as AT-92.8 and AT-92.23. They now state that they replace these IDs for Increment 4, so that AT-92 keeps a regression case.
- Section 11.3 counted the manual case AT-93.32 under I4-17 and under Manual. A manual case now counts under Manual only, and the generator asserts the sum.

## 2026-12-30: review round 3

- AT-59: CF-11, DEC-62.9 and AT-59 count active fields only. 29 active and one retired project custom field therefore allow a new field. A new case with 30 active fields expects the rejection.
- Sampling: AT-70 and AT-71 now follow the Increment 3 form. One case names the three users of AT-70 with all actions of one record type, because each gets the same outcome. AT-71 covers create, change, retire and restore for each allowed and each denied actor.
- AT-120: AT-120 asks for each pair, and LIF-03 gives Open three states and Closed two. Each Open or Closed setup now names every state, and the case passes only in each state. The published-text row has a correct, a withdraw and a restore case.
- The rebuilt parents AT-70, AT-71 and AT-120 get new IDs. No fixed text cites their IDs, and the check now asserts that every cited ID exists.
- "New" statements: spec 147 marks many design details "New". A "New (Decision n)" statement is C through DEC-62.n. A plain "New" statement is P. These cases took their outcome from a plain "New" statement and changed from C to P:
  - AT-14.8 and AT-14.9 (refusal of a grant to a retired team).
  - AT-14.17 and AT-19.19 (`admin_audit` row).
  - AT-141.55 (reason class `invalid`).
  - AT-70.22 to AT-70.25 (refusal of "show on cards" for project and risk/issue fields).
  - AT-106.35, AT-106.36, AT-106.43 and AT-106.44 (RAG change against a grant removal).
- AT-12.26 and AT-106.45 had a "New" detail in a C outcome. They now state the C outcome only. The administrator list shows the withdrawn update. The request is rejected with a non-disclosing error (AC-28 rule 5).
- Limits: every case that cites CF-11, DEC-62.11 or section 12.1 has a setup and an outcome that agree with the limit text. Only AT-59.12 was wrong. No Increment 4 case cites DEC-52.13. AT-55 does not name the 20-person limit, so it gives no Increment 4 case.
- Cited tests: the 15 cases with a test on main match their tests after three fixes. AT-106.37 and AT-106.38 now name the team grant. AT-14.5 now names the administrator who owns the project. AT-121.45 now reads the list with the default scope.
- Sampling by hand: AT-27, AT-38, AT-55, AT-57, AT-58, AT-60, AT-74, AT-76, AT-91 and AT-103 had named combinations with no case. New cases fill them. The check asserts AT-120 by script. The other parents got no full check in this round.
- AT-92.26 and AT-92.27 count twice across the catalogues until a DEC answers Q1. Section 11.2 states it.

## 2026-12-30: review round 4

- Rebase: the branch now starts at `17d294d`, with packet 151 (authlib 1.10.0) and packet 150 (I4-01) on main. All checks ran on the rebased branch in the shared environment.
- Cited tests: the 15 cited tests are unchanged at `17d294d`, so the catalogue cites them at that commit. Packet 150 added I4-01 tests. The I4-01 cases keep their label, and the acceptance run maps them.
- AT-19 names an active Contributor/administrator as the target. AT-19.22 transfers to an administrator. AT-19.23 checks that the former owner loses owner powers on that path.
- AT-02 names dates, priority and status. AT-02.6 and AT-02.7 now send all three in one denied edit, because each gets the same outcome.
- AT-120: LIF-03 counts an unarchived operational task as Open, and an archived operational task as Archived task. Each task row now names the operational task in these two setups. A task row is a row with an Archived task cell, so Create task stays a project row. The check asserts the operational task.
- AT-14 names an administrator who views and manages without a grant. AT-14.21 reads the grant list without a grant. AT-14.22 removes a team grant.
- Variant check of the parents not fully checked in round 3:
  - AT-02: the denied edit now names dates, priority and status. Updates and risks/issues have cases.
  - AT-12, AT-25 and AT-26: each named action and outcome has a case. AT-25 and AT-26 name no operational task.
  - AT-14: AT-14.21 and AT-14.22 added.
  - AT-19: AT-19.22 and AT-19.23 added.
  - AT-24: AT-24.15 adds the team grant variant of a grant change.
  - AT-121: the D-06 rows R5 and R6 already cover the operational task.
  - AT-141: AT-141.71 adds a bulk archive of operational tasks.
- Stale text: two round 1 lines of this log now say what round 3 changed. The test plan counts agree with the catalogue.

## 2026-12-30: review round 5

- AT-02 and AT-12: PUB-01, AC-10, AC-11 and AC-20 let only the owner or an administrator correct and withdraw. Only an administrator can restore and read the revisions. New cases cover the non-owner Contributor, the responsible person, the viewer and the administrator without a grant for each of these actions.
- AT-12.44: PUB-01 says that direct record reads exclude withdrawn content. The outcome follows that text, not a status code.
- AT-12.45 and AT-12.49: AC-20 lets only administrators read the retained bodies. The owner and a non-owner Contributor are therefore denied. No question was needed.
- AT-120: a LIF-03 row that names several actions now gives cases for each action. The reopening of a Closed project, the move into a project and each project custom field definition action have their own cases.
- AT-56: CF-05 exempts archive and restore, access and ownership management, PUB-01 correction and withdrawal, and the RAG change. Each now has a case.
- AT-93.11: the no-silent-truncation paragraph of section 12.1 stays P. The rejected request leaves the history unchanged, which the C limit of DEC-62.11 decides. The case keeps C with that outcome.
- AT-37: spec 147 maps its regression row to I4-04 too. AT-93.8 to AT-93.11 hold the RAG reason limit, so the AT-37 header names them, and section 11.1 lists I4-04.
- AT-19: a former owner who is an administrator keeps administrator authority (AT-19.24).
- AT-02.55 to AT-02.60: PR-02 supports the name and the description, and DEC-04 and DEC-10 give the blank-name and date-order rules. No parent names them, so Q3 now covers AT-02 as their parent.
- AT-93.33 to AT-93.35: PR-02 makes the rating optional at creation, and a rating needs a reason.
- Style: the check now asserts 25 words or fewer for each sentence of a case cell. A scan of the six files found no other long sentence.
- Stale text: three lines now match main and the check output. They are the spec decision log, the round 1 evidence line of this log and the fragment count of the PR draft.

Sweep of the actions that one requirement lists. "Not named" means that the source names no such action for that actor or record. The columns are the actors:

- O: owner. N: non-owner Contributor. R: responsible person.
- V: viewer or ordinary reader. A: administrator without a grant. F: former owner.

| Requirement and action | Record | O | N | R | V | A | F |
|---|---|---|---|---|---|---|---|
| PUB-01 correct | update | AT-12.9 | AT-02.26 | not named | AT-38.26 | AT-02.47 | AT-19.25 |
| PUB-01 withdraw | update | AT-12.15 | AT-02.28 | not named | AT-38.28 | AT-02.48 | as N (D-02) |
| AC-20 restore | update | AT-12.23 | AT-02.38 | not named | AT-38.54 | AT-12.21 | as N (D-02) |
| AC-20 revisions | update | AT-12.25 | AT-02.42 | not named | AT-38.60 | AT-12.24 | as N (D-02) |
| PUB-01 direct read when withdrawn | update | not named | not named | not named | AT-12.18 | AT-12.26 | not named |
| PUB-01 correct | risk/issue | AT-12.36 | AT-02.30 | AT-02.43 | AT-38.52 | AT-02.49 | as N (D-02) |
| PUB-01 withdraw | risk/issue | AT-12.39 | AT-02.36 | AT-02.45 | AT-38.34 | AT-02.50 | AT-19.26 |
| AC-20 restore | risk/issue | AT-12.46 | AT-02.40 | as N (AC-11) | AT-38.58 | AT-12.41 | as N (D-02) |
| AC-20 revisions | risk/issue | AT-12.45 | AT-12.49 | as N (AC-11) | AT-12.48 | AT-12.38 | as N (D-02) |
| PUB-01 direct read when withdrawn | risk/issue | not named | not named | not named | AT-12.44 | not named | not named |
| AC-10 edit project fields | project | AT-02.1 | AT-02.6 | not named | AT-38.22 | AT-02.51 | AT-19.5 |
| AC-10 publish update | update | AT-02.4 | AT-02.8 | not named | AT-38.24 | AT-02.52 | as N (D-02) |
| AC-11 create | risk/issue | AT-02.5 | AT-02.10 | not named | AT-38.30 | AT-02.53 | as N (D-02) |
| AC-11 managed edit (status, kind) | risk/issue | AT-12.1 | AT-02.32, AT-02.34 | AT-02.12 | AT-38.32 | AT-02.54 | as N (D-02) |
| AC-25 custom field value | project | AT-74.7 | AT-74.1 | AT-74.12 | AT-38.61 | AT-74.8 | as N (D-02) |
| AC-25 custom field value | risk/issue | AT-74.9 | AT-74.3 | AT-74.5 | AT-38.63 | AT-74.10 | as N (D-02) |
| AT-14 grant add (user, team) | project | AT-14.1, AT-14.2 | AT-14.6 | not named | AT-38.42 | AT-14.3 | not named |
| AT-14 grant removal (user, team) | project | AT-14.15, AT-14.22 | AT-14.23 | not named | AT-38.56 | AT-14.4 | not named |
| AT-14 view the grant list | project | AT-14.18 | AT-14.20 | not named | not named | AT-14.21 | not named |
| AT-24 next check after a grant change | project | not named | AT-24.10, AT-24.11, AT-24.15 | not named | not named | not named | not named |
| AT-19 transfer, as the actor | project | AT-19.1 | AT-19.14 | not named | AT-38.44 | AT-19.9 | not named |
| AT-19 transfer, as the target | project | not named | AT-19.1 | not named | AT-19.10 | AT-19.22 | not named |
| AT-19 powers after the transfer | project | not named | not named | not named | not named | AT-19.24 | AT-19.4, AT-19.23 |
| PR-02 name, description, date order | project | AT-02.55 to AT-02.60 | not named | not named | not named | not named | not named |
| PR-02 RAG at creation | project | AT-93.33 to AT-93.35 | AT-93.1 | not named | not named | not named | not named |
| CF-05 exemptions | project and risk/issue | AT-56.27 to AT-56.30, AT-56.33 to AT-56.39 | not named | not named | not named | not named | not named |
| LIF-03, each action of each row | task, operational task, project, update, risk/issue, field | AT-120, checked by the script | | | | | |

- "As N (D-02)": after a transfer, the former owner has the authority of a non-owner Contributor, and AT-19.25 and AT-19.26 sample it. "As N (AC-11)": a responsible person is not thereby an editor.
- The administrator with a grant is not named by any source. The cases use the administrator without a grant, because AT-14 names that one.
- Custom field definitions are in AT-70 and AT-71 (round 3). Task and operational task actions are in AT-120.

## 2026-12-30: review round 6

- Ranges: open item 7 and Q7 named only AT-56.27 to AT-56.30. They now also name AT-56.33 to AT-56.39. A grep of every case range in the six files found no other stale range. The ranges of the round 2 entry of this log are round 1 IDs, and that entry says so.
- AT-120: an operational task has no project to leave. The move-out cases now name a project task only. New cases move an operational task into a project:
  - The target owner who is a member of the team, or an administrator, succeeds (AT-120.202).
  - The target owner who is not a member and not an administrator gets the answer for a missing task (AT-105, DEC-37.8).
  - In that case the task stays operational.
  - An archived operational task cannot move (LIF-03).
- AT-120: re-teaming operational work needs destination-team membership or administrator authority (AC-17). New cases cover the allowed actor and the refusal.
- AT-91.20 to AT-91.25, each against rule 2.2:
  - AT-91.20, the disclosure revision is unchanged: C. The trigger list of AC-25 rule 20 is complete and has no RAG change. The basis now cites it.
  - AT-91.21, AT-91.22 and AT-91.25, the visible projects, the visible tasks and the read status: C, DEC-61.1 (no access change).
  - AT-91.23, the grant rows are unchanged: C, DEC-61.1.
  - AT-91.24, no `access.changed` outbox row: P. Only spec 147 states it. Item 27 and Q9 list it.
- AT-12.18: PUB-01 says only that direct reads exclude withdrawn content. The outcome now says that, as AT-12.44 does. It stays C.
- AT-14.25 to AT-14.27: AC-25 rule 20 names team grants and both visibility directions.
- AT-37.32 to AT-37.34: DEC-62.11 makes candidate pages of 20 and no grant limit C. Spec 147 gives the responsible person candidates to I4-07 and the grant candidates and grants to I4-09b.
- AT-38.61 to AT-38.64: a Portfolio viewer cannot write a project or risk/issue custom field value. The sweep table above now has a custom field value row.
- AT-121.68: D-06 row 5 gives no archive label.
- AT-77: spec 147 also maps it to the I4-15b value requests. No Increment 4 value route takes a field key from a viewer request, so no source names an outcome. Item 6 and Q6 say so.
- C check: every other C case with a missing-record outcome reads a record the actor cannot read, which section 2.1 and DEC-37.8 decide. Only AT-91.24 changed from C to P.
- Operational check: every other operational case names no project for the operational task.
