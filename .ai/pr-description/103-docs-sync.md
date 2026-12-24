## Summary

Spec: `docs/specs/103-docs-sync.md`

This packet syncs `docs/ARCHITECTURE.md` and `CLAUDE.md` with `main` at `242af88`, after packets 069-097, 099 and 102. It records only what `main` builds. Each new ARCHITECTURE.md fact is P and names its packet, except one C (DEC-53.1) sentence. The worker and the CF-10 job stay design. It changes no application code. David's decision 2026-12-24 starts this packet.

- [x] AC1: ARCHITECTURE.md records what packets 075-102 built, with the packet of each fact. This covers actions, grants, revisions `0011`-`0013` and the built field, filter, sort and card field design. It also covers the team board topic, the `fields` change, client purges, the position store, web files, modules, routes, problem types and `PM_COMMENTS_ENABLED`.
- [x] AC2: each statement that these packets made out of date keeps its old text in a "Superseded by packet NNN" note. Existing revision marks do not change.
- [x] AC3: the worker, the CF-10 job, `field_change`, the relay tables and `field.values_changed` stay design. The DEC-52 status of the worker does not change.
- [x] AC4: section 19 has one row for this sync, with the packets that have nothing to record.
- [x] AC5: CLAUDE.md names the Increment 2 and 3 features, `docs/acceptance/` and `docs/design/`, and the changelog checks of the PR validator. Every existing CLAUDE.md and ARCHITECTURE.md test passes without a change.
- [x] AC6: `tests/test_architecture_names.py` checks the 10.2 route tables, the 4.5 action list and the Errors row against the code. It has nine adversarial cases.
- [x] AC7: no requirement, AT, DEC or OI ID disappears. The changed lines keep the line endings of each file. No added line holds a `PM-nnn` reference.

## Changes

- `docs/ARCHITECTURE.md` (CRLF):
  - 4.5: the actions of packets 077, 084 and 094 with their rules. The grants of revisions `0011` and `0012`. The built field locks (packets 084, 086) and the bulk timeouts and column locks (packet 087).
  - 5.1: `team` (C, DEC-53.1), `project`, `task`, `task_comment`, `field_definition`, `activity`, `notification` and `admin_audit` rows.
  - 5.2: the people picker request form, and a "Built in Increment 3" block for packets 084, 086, 094 and 102.
  - 5.3: the team board order and drag (packets 075, 079), and the custom field filters and sort (packet 097).
  - 6.1: the team board topic (081), the `comments` change (077), status and comment notifications (088) and the `fields` change (102). 6.2: the payload keys of packets 087 and 088.
  - 6.6: the position store (079), the sign-out order (073, 085), the field purge (086), the card paint (091) and the left-board reload (095).
  - 9.1 and 10.1: the web files and the modules. 10.2: the Errors, Filtering, Board sort and Bulk actions rows, and four new route tables. 12.3: `PM_COMMENTS_ENABLED`. 19: one row.
- `CLAUDE.md`: "What the repository holds now", the `PM_MIGRATION_DATABASE_URL` sentence and "CI enforcement".
- New: `tests/test_architecture_names.py`, the spec, the test plan, this PR draft, `docs/changelog/unreleased/103-docs-sync.md` and `log/103-docs-sync.md`.

What ARCHITECTURE.md now records for each packet:

| Packet | Recorded |
|---|---|
| 069 | Nothing. `run_notification_purge()` was never named. The API purge stays as section 5.5 says |
| 070, 071, 072, 074, 078, 080, 090 | Nothing. Tests, fixtures or requirement documents only |
| 073 | 6.6: the answer hold during the purge and the sign-out order |
| 075 | 5.3 order and cursor, 10.1 `team_board.py`, 10.2 team board routes and filters |
| 076 | 9.1 `TeamBoardList.tsx`, `/teams` and `/teams/{id}` |
| 077 | 4.5 actions and grants. 5.1 `task_comment`, `task`, `activity`, `admin_audit`. 6.1 purge channel. 10.1 module. 10.2 routes, preview token, problem types. 12.3 `PM_COMMENTS_ENABLED` |
| 079 | 5.3 team board drag, 6.6 position store, 9.1 `boardPosition.ts` |
| 081 | 6.1 team board topic, screen and access watcher |
| 082 | 9.1 discussion files |
| 083 | Nothing in ARCHITECTURE.md. CLAUDE.md "CI enforcement" |
| 084 | 4.5 actions, grants, definition locks. 5.1 `project`, `task`, `field_definition`, `activity`, `admin_audit`. 5.2 definitions and limits. 10.1 modules. 10.2 routes and problem types |
| 085 | 6.6 the 4001 close order |
| 086 | 4.5 value lock, 5.2 values and CF-17 removal, 6.6 field purge, 10.2 `field_value_not_valid` |
| 087 | 4.5 bulk timeouts and locks, 5.1 `activity` and `notification`, 6.2 `tasks` payload, 10.1, 10.2 bulk routes and problem types |
| 088 | 5.1 `notification`, 6.1 `notifications.changed`, 6.2 `from_project_id` |
| 089, 093 | 5.1 `team` (C, DEC-53.1), 10.2 outstanding-tasks route |
| 091 | 6.6 card paint, 9.1 `BoardCard.tsx` |
| 092 | Nothing. Type annotations only |
| 094 | 4.5 `field.people.read`, 5.2 people picker and person values, 10.2 `GET /api/v1/people` |
| 095 | 6.6 left-board reload |
| 096 | 9.1 bulk screens and components, 10.2 `needs_active`, `needs_active_assignee` and the inactive-owner route |
| 097 | 5.3 custom field filters and sort, 10.2 Filtering and Board sort rows |
| 099 | 9.1 field administration files and `/admin/fields` |
| 102 | 4.5 operational people search, 5.2 `card_fields` and `card_values`, 6.1 `fields` change |

Out-of-date statements fixed, each with a superseded note:
1. 5.1 `project`: "The planned columns `custom_values`, `card_field_keys` and the `rag` columns do not exist yet" (packet 084).
2. 5.1 `task`: "The planned column `custom_values` does not exist yet" (packet 084).
3. 5.2 people picker: "`GET /api/v1/people?q=` returns enabled users that match the query, 20 per page" (packets 094, 102).
4. 6.1: the list of `change` values without `fields` (packet 102).
5. 6.6: "The I3-04 packet confirms that this key fits AC-29 rule 10. Otherwise it asks for a DEC" (packet 079).
6. CLAUDE.md: "Only Alembic reads `PM_MIGRATION_DATABASE_URL`" (out of date since packet 007).

## Tests

- New `tests/test_architecture_names.py`: three source comparisons and nine adversarial cases.
- No existing test changed. The CLAUDE.md checks of `tests/test_workflow_docs.py` already compare every Make target, workflow and top-level folder with the sources.

## Items for the approver

1. Queue library marker. JOB-01 and section 7 still mark the queue library P. DEC-52 ("Not changed by DEC-52") asks a later docs packet to align them with DEC-52.1 and DEC-52.2. The worker is not built on `main`, so this packet leaves it. The I3-18 worker packet (104) or the next docs packet can apply it.
2. Advisory lock of a field set. A definition create, restore or promotion takes a transaction-level advisory lock of the field set, between the project row and the definition row (packet 084). The C lock order list (DEC-29.4) does not name it. Section 4.5 records it as P after the list. A DEC can confirm it.
3. Position store key. Packet 079 built a key of 20 random letters. Section 6.6 now says that it names no record and holds no number (AC-29 rule 10). No DEC records the check that the packet 068 text asked for.
4. Gaps from packets before 069, not fixed here:
   - 4.5 action list: `task.reorder` (packet 017), `inbox.use` (packet 031) and `task.link_project` (packet 043) are missing.
   - 4.5 boundary item: "The live hub and the job code do not exist yet". The live hub exists since packet 026.
   - 5.1 `notification` row: "No route reads notifications yet". Packet 031 added the inbox routes.
   - 10.2: the routes of packets 018, 031, 043 and others have no route table.
   - 12.3: the `PM_` settings of later packets, for example the live pool sizes, are not all listed.
5. Spec 065 numbering. Spec 065 section i still proposes `0012` for I3-09 and `0013` for I3-11. The merged revisions are the other way round. ARCHITECTURE.md names the merged numbers. Spec 065 does not change here.
6. Spec 031 and the 031 test plan still name `run_notification_purge()` (packet 069 follow-up). Out of scope here.

## Not in this PR (Follow-ups)

- The queue library marker (item 1) and the worker as built, after the I3-18 packet merges.
- The gaps of item 4.
- Packets 098, 100, 101 and 104. They are not merged.

## Checks

- `UV_NO_SYNC=1 make lint`: pass.
- `UV_NO_SYNC=1 make test`: pass. pytest 5150 passed. Vitest 65 files, 1409 passed and 4 expected failures. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue. pip-audit and both npm audits find no vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: pass (36 fragments).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
- After a last wording fix in section 6.6, the ARCHITECTURE.md and CLAUDE.md doc tests passed again.
- ID-loss script: no ID lost. Line-ending script: ARCHITECTURE.md has CRLF only, the other files LF only. No added line holds a `PM-nnn` reference.
