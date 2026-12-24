# Test plan: sync ARCHITECTURE.md and CLAUDE.md with packets 069-102

**Spec:** `docs/specs/103-docs-sync.md`  
**Date:** 2026-12-24

## What changed

ARCHITECTURE.md and CLAUDE.md now describe what `main` builds at `242af88`. A new doc test checks that the routes, actions and problem types that ARCHITECTURE.md names exist in the code. No application code changes.

## Acceptance tests (06)

This packet runs no acceptance test. It changes documents only.

## Acceptance criteria coverage

| AC | Check | Kind |
|---|---|---|
| AC1 | Read sections 4.5, 5.1, 5.2, 5.3, 6.1, 6.2, 6.6, 9.1, 10.1, 10.2 and 12.3. Each added fact names its packet in an "(added 2026-12-24, packet NNN)" or "(revised 2026-12-24, packet NNN)" mark | Manual |
| AC1 | `tests/test_architecture_names.py::test_route_tables_name_existing_routes`, `test_action_list_names_existing_actions` and `test_errors_row_names_existing_types` | pytest |
| AC2 | `grep -o` finds five notes. "Superseded by packet 084:" is in the `project` and `task` rows. "Superseded by packet 079:" is on the position store. "Superseded by packet 102:" is on the `change` values. "Superseded by packets 094 and 102:" is on the people picker | Script |
| AC3 | Search the added lines for `field_change`, `outbox_relay_progress`, `outbox_job_effect`, `field.values_changed` and `procrastinate`. No added line states them as built | Script |
| AC4 | Read the section 19 row "Packets 073–102, DEC-53 (2026-12-24)". It lists the packets with nothing to record | Manual |
| AC5 | `tests/test_workflow_docs.py` (all CLAUDE.md checks) and a read of "What the repository holds now" and "CI enforcement" | pytest, Manual |
| AC6 | `tests/test_architecture_names.py`: three checks and nine adversarial cases | pytest |
| AC7 | ID-loss script: every `AT-nn`, `DEC-nn`, `OI-nn` and requirement ID of `origin/main` in the changed files still exists | Script |
| AC7 | Line-ending script: ARCHITECTURE.md has no bare LF. CLAUDE.md and the new files have no CR | Script |
| AC7 | `git diff origin/main -- docs CLAUDE.md log .ai tests \| grep '^+' \| grep -c 'PM-[0-9]'` gives 0 | Script |
| All | `make lint`, `make test`, `make security`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Edge cases

- A route path with another parameter name, for example `{id}` for `{task_id}`, still matches. The test compares the path shape.
- The design text of section 5.3 names `POST /api/v1/tasks/{id}/reorder` outside a route table. The test reads only the route tables of section 10.2.
- `field_change_pending` is a design name of section 5.2, not a built type. It is not in the Errors row, and an adversarial case shows that the test refuses it there.

Adversarial cases (AC6):
1. An invented route, a `DELETE` route for comments and a route path without its plural each fail the route check.
2. The invented actions `comment.delete`, `field.values.read` and `audit.write` each fail the action check.
3. The invented problem types `comment_deleted`, `field_change_pending` and `bulk_partial` each fail the type check.

## Notes

Refer to the PR draft, "Checks", for the results.
